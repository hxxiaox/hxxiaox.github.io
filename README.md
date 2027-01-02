# hxxiaozi.github.io — file map

- `index.html` home · `about.html` · `projects.html` all projects · `tech-art.html` Art & Tech · `games.html` · `physical-games.html` · `moving-images.html` · `visual-archive.html` · `stressed.html` interactive sketch · `p5.html`
- `projects/` one detail page per project (kebab-case)
- `data/projects.json` project data (cards + detail pages read this)
- `includes/nav.html` left nav · `includes/header.html` top bar (fetched by pages)
- `css/style.css` site styles · `js/projects.js` card renderer · `js/video-format.js` webm/mp4 picker · `js/video-list.js`
- `img/` images by topic · `vid/` videos (webm+mp4 pairs, kebab-case) · `cv/` current resume/portfolio PDFs
- `games/sheep-city/`, `games/petey-and-the-police/` Unity WebGL builds
- `notes/` Obsidian notes synced by `tools/sync_obsidian_notes.py` (assets in `notes/assets/`)
- `archive/` old pages kept for reference, not linked from nav
- `_layouts/` Jekyll layout for notes · `tools/` scripts

Sync notes: `python3 tools/sync_obsidian_notes.py`
