# report-kit

Generate **self-contained HTML reports** that anyone can open in a browser to
**view, edit, save, and export to PNG — with nothing to install**.

It's a Claude Code *skill*: the report author uses an AI agent to produce the
report; the finished `.html` is then shareable to anyone with a browser.

## Two audiences, two requirements

| Who | What they do | What they install |
|-----|--------------|-------------------|
| **Author** (writes reports) | Has Claude Code + this skill; asks the agent to make a report | the skill + **Python 3** (for the bundler) |
| **Recipient** (reads/edits) | Opens the `.html` in Edge/Chrome | **nothing** |

## Install (author side)
Copy the `report-kit/` folder into your personal skills directory:

- Windows: `C:\Users\<you>\.claude\skills\report-kit\`
- macOS/Linux: `~/.claude/skills/report-kit/`

The folder is self-contained — it already bundles `assets/html2canvas.min.js`,
so no internet is needed at build time. Then just ask your agent, e.g.
*"用 report-kit 幫我做一份 X 的報告"*.

## What the finished report can do
Open it in **Edge or Chrome** (ideally served from localhost). Bottom-right:

- **✏️ Edit** — click into the page and change text.
- **💾 Save** (Ctrl+S) — write changes back to the same `.html` (File System Access API).
- **📷 Save as Image** — export the page to PNG, pick where to save.

All browser-native + bundled; works offline; no extensions, no tools.

## How it works (no dependencies for recipients)
- Edit/Save use the browser's **File System Access API** (Edge/Chrome).
- Save-as-Image uses **html2canvas, embedded inline** in every report (no CDN).
- Result: one portable file. Email it, drop it in Teams/SharePoint — it just works.

## Notes
- Save-as-Image fidelity is ~95% (great for cards/tables/badges). For pixel-perfect
  exports, an author can use the companion `html-to-image` skill (Playwright) — not
  needed by recipients.
- `file://` double-click works, but for reliable Save use a local server
  (e.g. VS Code Live Server) so the page runs on `http://localhost`.
- Firefox lacks the File System Access API → Save/Image fall back to downloads.

## License
MIT — see [LICENSE](LICENSE). Bundles [html2canvas](https://github.com/niklasvh/html2canvas) (MIT) for in-browser PNG export.
