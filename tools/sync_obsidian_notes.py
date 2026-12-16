#!/usr/bin/env python3
"""Sync selected Obsidian Markdown folders into the site's Jekyll notes pages."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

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
    match = re.search(r"(?m)^#\s+(.+?)\s*$", body)
    return match.group(1).strip() if match else source.stem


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


def heading_slug(text: str) -> str:
    return slugify(text.replace("#", "-").replace(" ", "-"))


def render_page(source: Path, route: str, category: str, route_by_stem: dict[str, str]) -> tuple[str, str]:
    original = source.read_text(encoding="utf-8")
    properties, body = split_frontmatter(original)
    title = title_from(source, body, properties)
    body = remove_title_heading(body, title)

    def wikilink(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        label = (match.group(2) or "").strip()
        note_name, sep, heading = target.partition("#")
        display = label or note_name
        destination = route_by_stem.get(Path(note_name).stem.casefold())
        if not destination:
            return display
        if sep and heading:
            destination += "#" + heading_slug(heading)
        return f"[{display}]({destination})"

    body = re.sub(r"\[\[([^]|]+)(?:\|([^]]+))?\]\]", wikilink, body)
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

    files: list[tuple[Path, str, str, str]] = []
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
            files.append((source, route, category, str(output.relative_to(notes_root))))

    route_by_stem: dict[str, str] = {}
    for source, route, _, _ in files:
        route_by_stem.setdefault(source.stem.casefold(), route)

    generated: list[str] = []
    catalog: dict[str, list[tuple[str, str]]] = {}
    written = 0
    for source, route, category, relative_output in files:
        output = notes_root / relative_output
        output.parent.mkdir(parents=True, exist_ok=True)
        rendered, title = render_page(source, route, category, route_by_stem)
        if not output.exists() or output.read_text(encoding="utf-8") != rendered:
            output.write_text(rendered, encoding="utf-8")
            written += 1
        generated.append(relative_output)
        catalog.setdefault(category, []).append((title, route))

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
            print(f"Removed stale synced page: {stale}")
    manifest_text = json.dumps(sorted(new_generated), ensure_ascii=False, indent=2) + "\n"
    if not manifest.exists() or manifest.read_text(encoding="utf-8") != manifest_text:
        manifest.write_text(manifest_text, encoding="utf-8")
        written += 1

    print(f"Synced {len(files)} notes from {args.vault} ({written} files updated).")
    print("The quadruped bear note remains excluded. Review changes, then commit and push to publish.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
