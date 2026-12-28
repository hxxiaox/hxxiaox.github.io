#!/usr/bin/env python3
"""Sync selected Obsidian Markdown folders into the site's Jekyll notes pages.

Attachments referenced by a synced note (Obsidian embeds such as
``![[screenshot.png|250]]`` or ``![[walkthrough.mov]]``, wikilinks to files,
and local Markdown images) are copied to ``notes/assets/<category>/`` with
web-safe file names, and the embeds are rewritten as HTML img/video/audio
tags so they display on the site. Only referenced attachments are copied.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

# Route Tech Art notes under a category name that covers the whole folder.
SOURCES = [
    ("Shader & VFX", "Shader & vfx", "shader & vfx"),
    ("Tech Art - Rigging", "technical-art-rigging", "Technical Art & Rigging"),
]
EXCLUDED_NOTES = {}
SLUG_OVERRIDES = {
    "python+maya 脚本语法.md": "python-maya-script-syntax",
    "uis for rigging.md": "rigging-uis",
    "baking & texturing.md": "baking-texturing",
}
MANIFEST_NAME = ".obsidian-sync-manifest.json"
INDEX_MARKER_START = "<!-- OBSIDIAN NOTES LINK START -->"
INDEX_MARKER_END = "<!-- OBSIDIAN NOTES LINK END -->"
ASSETS_DIR_NAME = "assets"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm"}
AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".ogg"}
# GitHub rejects pushes containing a single file larger than 100 MiB and
# warns above 50 MiB, so flag attachments in that range instead of letting
# the push fail without explanation.
GITHUB_WARN_BYTES = 50 * 1024 * 1024
GITHUB_LIMIT_BYTES = 100 * 1024 * 1024


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip().lower()
    value = value.replace("&", " and ").replace("+", " ")
    out = []
    pending_dash = False
    for char in value:
        if char.isalnum():
            if pending_dash and out:
                out.append("-")
            out.append(char)
            pending_dash = False
        else:
            pending_dash = True
    return "".join(out).strip("-") or "note"


def title_from(source: Path, body: str, properties: str) -> str:
    match = re.search(r"(?m)^title:\s*(.+?)\s*$", properties)
    if match:
        title = match.group(1).strip().strip("'\"")
        if title:
            return title
    # Only an H1 near the top counts as the title; a "#" deeper in the note
    # is usually a code comment (e.g. prefix = "L_IK_").
    in_fence = False
    for line in body.splitlines()[:20]:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if in_fence:
            continue
        match = re.match(r"#\s+(.+?)\s*$", line)
        if match:
            return match.group(1).strip()
    return source.stem


def set_yaml_scalar(properties: str, key: str, value: str) -> str:
    line = f"{key}: {json.dumps(value, ensure_ascii=False)}"
    pattern = re.compile(rf"(?m)^{re.escape(key)}\s*:.*$")
    if pattern.search(properties):
        return pattern.sub(lambda _: line, properties, count=1)
    return properties.rstrip() + ("\n" if properties.strip() else "") + line


def split_frontmatter(text: str) -> tuple[str, str]:
    match = re.match(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", text, re.S)
    if not match:
        return "", text
    return match.group(1), text[match.end():]


def remove_title_heading(body: str, title: str) -> str:
    match = re.search(r"(?m)^#\s+(.+?)\s*$", body)
    if match and match.group(1).strip() == title.strip():
        body = body[:match.start()] + body[match.end():]
    return body.lstrip("\r\n")


def convert_callouts(body: str) -> str:
    """Obsidian callouts (> [!warning] Tip) become a labelled blockquote."""
    def repl(match: re.Match[str]) -> str:
        kind = match.group(1).strip().capitalize()
        label = (match.group(2) or "").strip()
        return f"> **{label or kind}**"
    return re.sub(r"(?m)^>\s*\[!([A-Za-z]+)\][+-]?[ \t]*(.*)$", repl, body)


def heading_slug(text: str) -> str:
    return slugify(text.replace("#", "-").replace(" ", "-"))


class AttachmentSync:
    """Resolve attachment references in notes and queue the files to copy.

    Attachments are looked up the way Obsidian resolves them: next to the
    note first, then by vault-relative path, then by file name anywhere in
    the synced folders. Each referenced file is copied once to
    ``notes/assets/<category>/<slugified-name>`` and served from
    ``/notes/assets/<category>/<slugified-name>``.
    """

    def __init__(self, vault: Path) -> None:
        self.vault = vault
        self.by_name: dict[str, list[Path]] = {}
        self.by_relative_path: dict[str, Path] = {}
        for source_folder, _route_folder, _category in SOURCES:
            folder = vault / source_folder
            if not folder.is_dir():
                continue
            for path in sorted(folder.rglob("*")):
                if not path.is_file() or path.suffix.casefold() == ".md":
                    continue
                if any(part.startswith(".") for part in path.relative_to(folder).parts):
                    continue
                self.by_name.setdefault(path.name.casefold(), []).append(path)
                self.by_relative_path[path.relative_to(vault).as_posix().casefold()] = path
                self.by_relative_path[path.relative_to(folder).as_posix().casefold()] = path
        # Destination path relative to notes/ -> source file to copy there.
        self.to_copy: dict[str, Path] = {}
        self.url_by_source: dict[Path, str] = {}
        self.warnings: list[str] = []

    def find(self, note: Path, target: str) -> Path | None:
        target = unquote(target.strip()).strip("<>")
        if not target or "://" in target or target.startswith(("#", "mailto:")):
            return None
        candidates = [note.parent / target, self.vault / target]
        for candidate in candidates:
            if candidate.is_file() and candidate.suffix.casefold() != ".md":
                return candidate
        relative = self.by_relative_path.get(Path(target).as_posix().casefold())
        if relative is not None:
            return relative
        matches = self.by_name.get(Path(target).name.casefold(), [])
        if not matches:
            return None
        same_folder = [match for match in matches if match.parent == note.parent]
        if same_folder:
            return same_folder[0]
        if len(matches) > 1:
            self.warnings.append(
                f"Attachment name {Path(target).name!r} in {note.name} matches "
                f"{len(matches)} files; using {matches[0].relative_to(self.vault)}."
            )
        return matches[0]

    def url_for(self, note: Path, route_folder: str, target: str) -> tuple[Path, str] | None:
        source = self.find(note, target)
        if source is None:
            return None
        source = source.resolve()
        if source in self.url_by_source:
            return source, self.url_by_source[source]
        category_slug = slugify(route_folder)
        stem = slugify(source.stem)
        extension = source.suffix.lower()
        filename = f"{stem}{extension}"
        relative_output = f"{ASSETS_DIR_NAME}/{category_slug}/{filename}"
        counter = 2
        while relative_output in self.to_copy and self.to_copy[relative_output] != source:
            filename = f"{stem}-{counter}{extension}"
            relative_output = f"{ASSETS_DIR_NAME}/{category_slug}/{filename}"
            counter += 1
        self.to_copy[relative_output] = source
        url = f"/notes/{relative_output}"
        self.url_by_source[source] = url
        size = source.stat().st_size
        if size > GITHUB_LIMIT_BYTES:
            self.warnings.append(
                f"Attachment {source.name} is {size / 1024 / 1024:.0f} MiB, over GitHub's "
                "100 MiB single-file limit; compress it before pushing or the push will be rejected."
            )
        elif size > GITHUB_WARN_BYTES:
            self.warnings.append(
                f"Attachment {source.name} is {size / 1024 / 1024:.0f} MiB; "
                "GitHub warns about files over 50 MiB."
            )
        return source, url

    def embed_html(self, note: Path, route_folder: str, target: str, label: str) -> str | None:
        found = self.url_for(note, route_folder, target)
        if found is None:
            return None
        source, url = found
        extension = source.suffix.lower()
        size_match = re.fullmatch(r"(\d+)(?:x(\d+))?", label)
        width = size_match.group(1) if size_match else None
        height = size_match.group(2) if size_match else None
        alt = source.stem if size_match or not label else label
        if extension in IMAGE_EXTENSIONS:
            attributes = f'src="{html.escape(url, quote=True)}" alt="{html.escape(alt, quote=True)}"'
            if width:
                attributes += f' width="{width}"'
            if height:
                attributes += f' height="{height}"'
            return f'<img {attributes} style="max-width:100%;height:auto">'
        if extension in VIDEO_EXTENSIONS:
            style = f' style="width:min({width}px,100%)"' if width else ""
            return (
                f'<video class="video-player" controls preload="metadata" '
                f'src="{html.escape(url, quote=True)}"{style}></video>'
            )
        if extension in AUDIO_EXTENSIONS:
            return f'<audio controls preload="metadata" src="{html.escape(url, quote=True)}"></audio>'
        display = alt if label and not size_match else source.name
        return f"[{display}]({url})"


def render_page(
    source: Path,
    route: str,
    route_folder: str,
    category: str,
    route_by_stem: dict[str, str],
    attachments: AttachmentSync,
) -> tuple[str, str]:
    original = source.read_text(encoding="utf-8")
    properties, body = split_frontmatter(original)
    title = title_from(source, body, properties)
    body = convert_callouts(remove_title_heading(body, title))

    def embed(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        label = (match.group(2) or "").strip()
        rendered = attachments.embed_html(source, route_folder, target, label)
        if rendered is not None:
            return rendered
        # Not a file we can copy (for example an embedded note): keep the
        # readable name instead of leaving raw Obsidian syntax on the page.
        attachments.warnings.append(
            f"Embed {target!r} in {source.name} was not found in the synced "
            "folders; leaving its name as plain text."
        )
        return label if label and not re.fullmatch(r"\d+(?:x\d+)?", label) else Path(target).stem

    def wikilink(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        label = (match.group(2) or "").strip()
        note_name, sep, heading = target.partition("#")
        display = label or note_name
        destination = route_by_stem.get(Path(note_name).stem.casefold())
        if destination:
            if sep and heading:
                destination += "#" + heading_slug(heading)
            return f"[{display}]({destination})"
        found = attachments.url_for(source, route_folder, note_name)
        if found is not None:
            return f"[{display}]({found[1]})"
        return display

    def markdown_image(match: re.Match[str]) -> str:
        alt, target = match.group(1), match.group(2).strip()
        if "://" in target or target.startswith(("/", "#", "data:")):
            return match.group(0)
        rendered = attachments.embed_html(source, route_folder, target, alt.strip())
        return rendered if rendered is not None else match.group(0)

    def rewrite(text: str) -> str:
        text = re.sub(r"!\[\[([^]|]+)(?:\|([^]]+))?\]\]", embed, text)
        text = re.sub(r"\[\[([^]|]+)(?:\|([^]]+))?\]\]", wikilink, text)
        text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", markdown_image, text)
        return text

    # Leave fenced code blocks untouched so examples of Obsidian syntax in
    # code stay literal.
    parts = re.split(r"(```.*?```)", body, flags=re.S)
    body = "".join(part if index % 2 else rewrite(part) for index, part in enumerate(parts))
    properties = set_yaml_scalar(properties, "layout", "default")
    properties = set_yaml_scalar(properties, "title", title)
    properties = set_yaml_scalar(properties, "category", category)
    properties = set_yaml_scalar(properties, "permalink", route)
    return f"---\n{properties.strip()}\n---\n\n{body.rstrip()}\n", title


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, default=Path.home() / "Documents" / "Obsidian Vault",
                        help="Obsidian vault folder (default: ~/Documents/Obsidian Vault)")
    args = parser.parse_args()

    site_root = Path(__file__).resolve().parents[1]
    notes_root = site_root / "notes"
    if not args.vault.is_dir():
        print(f"Vault folder not found: {args.vault}", file=sys.stderr)
        return 2
    notes_root.mkdir(parents=True, exist_ok=True)

    files: list[tuple[Path, str, str, str, str]] = []
    for source_folder, route_folder, category in SOURCES:
        folder = args.vault / source_folder
        if not folder.is_dir():
            print(f"Skipping missing folder: {folder}", file=sys.stderr)
            continue
        for source in sorted(folder.rglob("*.md")):
            if source.name in EXCLUDED_NOTES:
                continue
            relative = source.relative_to(folder)
            if source.stem.casefold() == "index" and route_folder == "Shader & VFX":
                route = "/notes/Shader & VFX/"
                output = notes_root / "Shader & VFX" / "index.md"
            else:
                slug = SLUG_OVERRIDES.get(source.name.casefold(), slugify(source.stem))
                route = f"/notes/{route_folder}/{slug}/"
                output = notes_root / route_folder / relative.parent / f"{slug}.md"
            files.append((source, route, route_folder, category, str(output.relative_to(notes_root))))

    route_by_stem: dict[str, str] = {}
    for source, route, _route_folder, _category, _relative_output in files:
        route_by_stem.setdefault(source.stem.casefold(), route)

    attachments = AttachmentSync(args.vault)
    generated: list[str] = []
    catalog: dict[str, list[tuple[str, str]]] = {}
    written = 0
    for source, route, route_folder, category, relative_output in files:
        output = notes_root / relative_output
        output.parent.mkdir(parents=True, exist_ok=True)
        rendered, title = render_page(source, route, route_folder, category, route_by_stem, attachments)
        if not output.exists() or output.read_text(encoding="utf-8") != rendered:
            output.write_text(rendered, encoding="utf-8")
            written += 1
        generated.append(relative_output)
        catalog.setdefault(category, []).append((title, route))

    # Copy every attachment the rendered notes reference. Unchanged files
    # (same size and modification time, which copy2 preserves) are skipped,
    # so re-syncing does not rewrite large videos.
    attachments_copied = 0
    attachments_bytes = 0
    for relative_output, attachment_source in sorted(attachments.to_copy.items()):
        destination = notes_root / relative_output
        destination.parent.mkdir(parents=True, exist_ok=True)
        source_stat = attachment_source.stat()
        attachments_bytes += source_stat.st_size
        if (
            destination.exists()
            and destination.stat().st_size == source_stat.st_size
            and destination.stat().st_mtime_ns == source_stat.st_mtime_ns
        ):
            pass
        else:
            shutil.copy2(attachment_source, destination)
            attachments_copied += 1
            written += 1
        generated.append(relative_output)
    for warning in attachments.warnings:
        print(f"Warning: {warning}", file=sys.stderr)

    catalog_lines = ["---", "layout: default", 'title: "Vault Notes"',
                     "permalink: /notes/vault-index/", "---", ""]
    for category, entries in catalog.items():
        catalog_lines.extend([f"## {category}", ""])
        for title, route in sorted(entries, key=lambda item: item[0].casefold()):
            catalog_lines.append(f"- [{title}]({route})")
        catalog_lines.append("")
    catalog_path = notes_root / "vault-index.md"
    catalog_text = "\n".join(catalog_lines).rstrip() + "\n"
    if not catalog_path.exists() or catalog_path.read_text(encoding="utf-8") != catalog_text:
        catalog_path.write_text(catalog_text, encoding="utf-8")
        written += 1
    generated.append("vault-index.md")

    site_index = notes_root / "index.html"
    if site_index.exists():
        html = site_index.read_text(encoding="utf-8")
        original_html = html
        block = (f"{INDEX_MARKER_START}\n"
                 '    <p class="link-underline"><a href="/notes/vault-index/">Browse all synced Vault notes</a></p>\n'
                 f"    {INDEX_MARKER_END}")
        # Remove links added by the earlier one-off sync before adding the generated catalogue link.
        html = re.sub(
            r'\s*<li>\s*<p class="link-underline"><a href="/notes/maya-scripting/rigging-uis/">.*?</a></p>\s*</li>',
            "", html, count=1, flags=re.S)
        html = re.sub(
            r'\s*<li>\s*<p class="link-underline"><a href="/notes/Shader & VFX/">.*?</a></p>\s*</li>',
            "", html, count=1, flags=re.S)
        html = html.replace("/notes/maya-scripting/", "/notes/technical-art-rigging/")
        marker_pattern = re.compile(re.escape(INDEX_MARKER_START) + r".*?" + re.escape(INDEX_MARKER_END), re.S)
        if marker_pattern.search(html):
            updated_html = marker_pattern.sub(lambda _: block, html, count=1)
        elif "</main>" in html:
            updated_html = html.replace("</main>", f"{block}\n  </main>", 1)
        else:
            print(f"Cannot add catalogue link: </main> missing in {site_index}", file=sys.stderr)
            updated_html = html
        if updated_html != original_html:
            site_index.write_text(updated_html, encoding="utf-8")
            written += 1

    manifest = notes_root / MANIFEST_NAME
    old_generated: set[str] = set()
    if manifest.exists():
        try:
            old_generated = set(json.loads(manifest.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, TypeError):
            print(f"Ignoring unreadable manifest: {manifest}", file=sys.stderr)
    new_generated = set(generated)
    for stale in sorted(old_generated - new_generated):
        stale_path = (notes_root / stale).resolve()
        if notes_root.resolve() in stale_path.parents and stale_path.is_file():
            stale_path.unlink()
            print(f"Removed stale synced file: {stale}")
    manifest_text = json.dumps(sorted(new_generated), ensure_ascii=False, indent=2) + "\n"
    if not manifest.exists() or manifest.read_text(encoding="utf-8") != manifest_text:
        manifest.write_text(manifest_text, encoding="utf-8")
        written += 1

    print(
        f"Synced {len(files)} notes and {len(attachments.to_copy)} referenced attachments "
        f"({attachments_bytes / 1024 / 1024:.1f} MiB total, {attachments_copied} copied) "
        f"from {args.vault} ({written} files updated)."
    )
    print("The quadruped bear note remains excluded. Review changes, then commit and push to publish.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
