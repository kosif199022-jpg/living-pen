---
name: living-pen
description: Install and use the local Living Pen drawing engine and Studio with an execution-capable AI agent. Use for native frame rendering, editable SVG export, JSON scenes, or the Living Pen MCP tools.
---

# Living Pen

When requested to install, run `python scripts/install-living-pen.py` from the
extracted kit root (Python 3.12+). The installer creates a repository-local
virtual environment and verifies a real PNG through the MCP interface. It does
not register clients globally. Do not report success unless the smoke check
passes. If installs are blocked, report what is missing; never bypass approval.

- Read [INSTALL_LIVING_PEN.md](../../../INSTALL_LIVING_PEN.md) for Codex/Claude Code
  registration, offline installation and limits.
- Use `living_pen_status`, `living_pen_sample`, and `living_pen_render_frame`
  after the MCP connection is established. Use the sample to start with valid,
  bounded v1 JSON. Edit this data, not executable code.
- For drawing with brushes and layers use the Pro tools: `living_pen_pro_sample` for a
  valid document, `living_pen_pro_brushes` for brush names and operations,
  `living_pen_pro_draw` to render (PNG or SVG), `living_pen_pro_recognize` to clean a
  rough shape, and `living_pen_pro_advise` to look up what the book lessons say before
  drawing. See [docs/LIVING_PEN_PRO.md](../../../docs/LIVING_PEN_PRO.md).
- Use `python scripts/start-studio.py` for a local browser editor, PNG, editable
  SVG, geometry JSON and optional MP4; its `/draw` page is a live drawing board with PNG, ORA and SVG export. MP4 needs FFmpeg and ffprobe separately.
- Use original drawing geometry. Do not publish private references, book images,
  files or fonts. SVG/JSON approximates stroke geometry and omits raster effects.
