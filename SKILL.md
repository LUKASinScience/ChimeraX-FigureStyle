---
name: figurestyle
description: Apply publication figure styles to ChimeraX scenes with FigureStyle - list/apply/edit named style templates (JSON), and align or view symmetry axes of oligomers and maps, and record films from saved views. Use when someone asks for a "publication-ready figure style", a dark or white background template, local-resolution colouring, or to look down the C3/D2 axis of a complex.
---

# FigureStyle for AI assistants

Commands: `figurestyle list | info <name> | apply <name> | set <name> <field> <value> | duplicate | delete | saveImage <name> <path>`,
and `figurestyle symaxes | symview | symalign` (symmetry axes; C_n and D_n), `figurestyle movie` (film from steps, see Movie).
Templates are JSON (`style_model.py`, `example.json`), so a template can be created or tweaked without the GUI.

## Density maps (1.3)

Templates can display maps: `map_show`, `map_style` (surface/mesh/image), `map_level_mode` (sd/rms/level) + `map_level`,
`map_color`, `map_transparency`, `map_brightness`, `map_square_mesh`, `map_dust_size`, `map_zone_model` + `map_zone_range`,
and a second map (`map2_*`: mask, half map). Built-ins: Cryo-EM Publication Surface, Mesh over Model, Half-map comparison,
Tomogram slice, Mask overlay (older template files get them added on first load).
`figurestyle apply <name> [map #1] [map2 #2] [sample #3] [model #4]` puts a template on given models (reliontree uses this).
The default thresholds (e.g. 3 sd) are starting points, not rules: set the level per map and state it in the figure legend.

## Movie (1.3)

`figurestyle movie "Tmpl | view | frames | pause; ..." output f.mp4 [frames 60] [pause 0] [blend dissolve|cut] [fade 15] [fps 25] [supersample 1] [size W,H] [dryRun true]`.
The GUI Movie tab keeps a Poses list (= named views); there are no separate pose commands.
Views come from `view name X`; '-' keeps the style. Check a plan without rendering: `dryRun true jsonFile plan.json`. Rendering needs a GUI ChimeraX.

## JSON (`jsonFile <path>`)

`figurestyle list` -> {"templates": [...]}; `figurestyle info <name>` -> {"template": {...all fields}}. Envelope:
{"schema": "figurestyle/1", "version", "command", "ok", ...} or {"ok": false, "error"}.

Headless: `list`, `info`, `set`, `duplicate`, `delete` work with `ChimeraX --nogui` (checked). Anything that renders does NOT:
under `--nogui` there is no OpenGL, `apply` logs "'camera ortho' failed" and `saveImage` writes no file (checked on macOS).
Render figures in a normal ChimeraX window, or with a ChimeraX that has `--offscreen` support (Linux, untested here).
Symmetry scoring is validated on synthetic and PDB oligomers, not yet on noisy maps.
