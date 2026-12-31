# ChimeraX-FigureStyle

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![ChimeraX](https://img.shields.io/badge/ChimeraX-plugin-orange)

You rewrite the same lighting, background, cartoon-style, and export commands for every figure?
FigureStyle turns that into a one-click template: define lighting, per-secondary-structure cartoon
style, coloring (including AlphaFold pLDDT), and export settings once, save it under a name, and
apply it to any structure — from the GUI or the command line.

**Full walkthrough with screenshots: [GUIDE.md](GUIDE.md) or [live Guide](https://lukasinscience.github.io/ChimeraX-FigureStyle/)  .**

## Installation

In ChimeraX: **Tools → More Tools...**, search for **FigureStyle** and click **Install** (or, from the command line:
`toolshed install FigureStyle`). Restart ChimeraX, then see "Opening the tool" below.
From a local checkout: `devel install /path/to/ChimeraX-FigureStyle user true`.

## Opening the tool

- **Tools menu** → General → FigureStyle, or
- **Toolbar**: Graphics tab → Figure Style section → FigureStyle button, or
- **Command line**: `ui tool show "FigureStyle"`

The tool docks as a panel with a template list on the left and four tabs on the right: **Style**,
**Coloring**, **Image Export**, **Templates I/O**.

## Creating and editing a template

1. Click **+** in the template list to create a new blank template (or **Copy** to duplicate the
   selected one under a new name).
2. Edit its settings across the **Style** (lighting, background, cartoon, atoms), **Coloring**, and
   **Image Export** tabs.
3. Click **Save** (bottom of the panel, always visible) to write your changes back to the selected
   template. Save does *not* touch your current ChimeraX session.
4. Click **Apply to Session** to actually run the template's style on whatever is open right now.

Renaming: change the **Name** field on the Style tab, then **Save** — if the new name collides with
an existing template you'll be asked whether to overwrite it.

## Colorblind-friendly palettes and density maps

Besides ChimeraX's own palettes, the chain and B-factor palette lists offer **viridis**, **cividis**, **magma**,
**plasma** and **inferno** (written out as hex stops when the template is applied, so they work in any ChimeraX version).
A template can also color a density map by the values of a second map, e.g. a local-resolution map
(`color sample`); the built-in **Cryo-EM Local Resolution** template does this with cividis. The **Coloring** tab has a
"Density map coloring" box for these fields (which map to color, which map to sample, palette, range, key); they are
saved with the template and used by Apply and `.cxc` export.

## Where templates are stored

Templates save themselves **automatically** — there's no separate "save to disk" step. Every time
you click **Save**, **+**, **Copy**, or delete a template, the full list is written to a JSON file
inside ChimeraX's own per-version data folder (via `chimerax.app_dirs.user_data_dir`):

- macOS: `~/Library/Application Support/ChimeraX/<version>/figure_style_templates.json`
- Windows/Linux: the equivalent per-user ChimeraX data folder for your platform/version

This means your templates **persist automatically across restarts** — close and reopen ChimeraX and
they're still there, no action needed. The six built-ins (Publication White, Dark EMDB, Minimal
Stick, Cryo-EM Local Resolution, Minimal Ribbon, Minimal Surface) are seeded automatically the first time the tool runs if
that file doesn't exist yet. If you updated from an earlier version, your file already exists and the
new **Cryo-EM Local Resolution** template is not added automatically: import
[`community-templates/cryo-em-local-resolution.json`](community-templates/cryo-em-local-resolution.json)
(Templates I/O → Import…).

## Deleting a template

Select it in the list and click **–**. The six built-in templates can't be deleted this way (to
avoid accidentally losing the starting points) — but they *can* be copied and the copy edited or
deleted freely. There's no undo for deletion, so use **Export...** first (below) if you want a
backup.

## Backing up / sharing templates (Templates I/O tab)

- **Export...** — save your entire template list to a JSON file you choose, anywhere on disk. Use
  this to back up your templates or move them to another computer.
- **Import...** — load templates from a JSON file. Templates with the same name as one you already
  have are overwritten; new names are added alongside your existing ones.
- **Save as .cxc...** — write the selected template's commands out as a standalone ChimeraX script,
  runnable outside this plugin entirely (`open mytemplate.cxc` in any ChimeraX).
- **Run .cxc...** — run any existing `.cxc` script file in the current session.
- **ChimeraX Built-in Presets** — apply one of ChimeraX's own built-in presets (e.g. "Publication 1
  (silhouettes)") directly, independent of your saved templates.

## CLI

Templates are created and tuned in the GUI; once saved, every one is fully usable from the command
line — in a `.cxc` script, ChimeraX run headlessly (`--nogui`), or driven by another tool.

```
figurestyle list
figurestyle info "Template Name"
figurestyle apply "Template Name"
figurestyle saveImage "Template Name" path/to/output.png
figurestyle set "Template Name" bgColor #eeeeee showAtoms true atomStyle sphere
figurestyle duplicate "Template Name" "New Name"
figurestyle delete "Template Name"
figurestyle apply "Mesh over Model" map #2 model #1     # density-map templates; map2 #3 for a second map
figurestyle movie "Publication White | front | 40 | 10; Dark EMDB | side | 40 | 10" output film.mp4
```
`list` and `info` also take `jsonFile <path>` (machine-readable output). `movie` films steps of template, saved view
(`view name X`), frames and pause; style changes are cross-faded (`blend dissolve`) or cut (`blend cut`), `dryRun true`
only plans. Rendering needs a normal ChimeraX window (not `--nogui`). The Movie tab has a Poses list for this.
`set` covers a practical subset of fields (`lighting`, `bgColor`, `transparentBg`, `silhouettes`,
`silhouetteWidth`, `cameraMode`, `showCartoon`, `cartoonHelixMode`, `showAtoms`, `atomStyle`,
`showSurface`, `colorMode`, `colorSingle`, `colorPalette`, `imageWidth`, `imageHeight`,
`supersample`, `imageFormat`) — for anything more fine-grained, edit the template in the GUI. See
[GUIDE.md](GUIDE.md#command-line) for details on each command.

### Symmetry axes for figures

Three commands for oligomers and density maps (all work with several models at once, e.g. `#1-3`):

```
figurestyle symaxes #1-3 C3                      # draw the axes as a marker model (D2: all three 2-fold axes)
figurestyle symview #1-3 C3 axis 1               # turn the view to look along an axis (then apply a template, save an image)
figurestyle symalign #4-6 to #1-3 symmetry D3    # move one assembly onto another so their axes coincide
```
For a density map give the contour with `level`, for example `figurestyle symaxes #7 C3 level 0.02`.
The axes are found from the points themselves: the candidate axes are the principal axes of the atoms (or of the
voxels above `level`), and an axis is accepted only if turning the points by 360/n degrees about it maps them onto
themselves. The log reports how well that holds (axis error in Å and as a fraction of what a random axis gives), and
warns when the assumed symmetry does not fit. `symalign` aligns one axis (the turn about it is then left as it is) or,
for D2/Dn, two axes, which fixes the placement completely; of the possible sign choices it keeps the one that lays the
points best onto each other. The idea of axis drawing and `symfit` comes from the
[SymTools](https://github.com/lukasaerik/SymTools) script (MIT); the code here is a new implementation.

## Notes

- "Custom cartoon style" (Style tab) controls whether the plugin applies its own uniform ribbon
  shape to helices/strands/coils, or leaves ChimeraX's own default look (which distinguishes
  helices from strands) untouched — turn it off if secondary structure looks flattened after
  applying a template.
- Coloring's "Single color" mode can target a specific open chain (e.g. `#1/A`) instead of the whole
  structure; if that chain no longer exists when the template is applied later, it falls back to
  coloring the whole structure instead of erroring.
