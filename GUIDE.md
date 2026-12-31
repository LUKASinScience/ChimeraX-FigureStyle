<p align="center">
  <img src="src/icons/figure_style.png" width="72" height="72" alt="FigureStyle icon">
</p>

# FigureStyle — User Guide

You rewrite the same lighting, background, cartoon-style, and export commands for every figure?
FigureStyle turns that into a one-click template: define lighting, per-secondary-structure cartoon
style, coloring (including AlphaFold pLDDT), and export settings once, save it under a name, and
apply it to any structure — from the GUI or the command line.

## Installation

Install FigureStyle from the ChimeraX Toolshed:
[cxtoolshed.rbvi.ucsf.edu/apps/chimeraxfigurestyle](https://cxtoolshed.rbvi.ucsf.edu/apps/chimeraxfigurestyle)
— or via **Tools → More Tools...** inside ChimeraX itself.

## Before you start: preparing your structure

FigureStyle styles whatever's already open — it doesn't edit the structure itself. If you need to
crop, mutate, fetch from AlphaFold/PDB, or otherwise prepare a model first, a sibling ChimeraX
plugin covers that step:

<a href="https://lukasinscience.github.io/ChopChopMF/usage/">
  <img src="docs/chopchopmf-icon.png" width="40" height="40" alt="ChopChopMF">
  <b>ChopChopMF</b>
</a> — use it to get the structure into shape, then FigureStyle to style and export the figure.

If you're working with AlphaFold models specifically — fetching, interpreting pLDDT, choosing
between monomer/multimer — see the
[AlphaFold Guide](https://github.com/LUKASinScience/AlphaFold-Guide); FigureStyle's AlphaFold pLDDT
coloring mode (see [Coloring](#coloring) below) picks up where it leaves off.

## Finding it in ChimeraX

Once installed, FigureStyle adds a button under the **Graphics** tab of ChimeraX's toolbar:

![Graphics tab toolbar with the FigureStyle button](docs/screenshots/toolbar-button.png)

You can also open it via **Tools → General → FigureStyle**, or from the command line:
```
ui tool show "FigureStyle"
```

## The tool panel

The tool docks as a panel: a template list on the left, five tabs on the right (**Style**,
**Coloring**, **Image Export**, **Templates I/O**, **Movie**), and **Apply to Session** / **Save** always
visible at the bottom.

![FigureStyle panel open on the Style tab](docs/screenshots/tool-panel-style.png)

The Style tab's Cartoon section controls per-type helix/strand/coil shape:

![Style tab, Cartoon section](docs/screenshots/tool-panel-cartoon.png)

## Creating and editing a template

1. Click **+** in the template list for a blank template, or select one and click **Copy** to
   duplicate it under a new name.
2. Edit settings across **Style** (lighting, background, cartoon, atoms), **Coloring**, and
   **Image Export**.
3. Click **Save** to write your changes back to the selected template — this does not touch your
   current ChimeraX session.
4. Click **Apply to Session** to actually run the template's style on whatever is open right now.

Renaming: change the **Name** field, then **Save** — a name collision asks whether to overwrite.

The ten built-in templates (Publication White, Dark EMDB, Minimal Stick, Minimal Ribbon, Minimal Surface and the five
density-map templates) can't be overwritten or
deleted directly — copy one first if you want to build on it.

## Coloring

![Coloring tab, Single color mode](docs/screenshots/tool-panel-coloring.png)

Pick a **Color mode**: None, Single color (optionally restricted to one open chain), By chain
(rainbow palette), By B-factor (with a color key), By heteroatom, or AlphaFold pLDDT — colors
ligands/waters and the whole structure by AlphaFold's own confidence scale automatically.

## Density maps

A template can also display a density map: surface, mesh or image style, a threshold in standard deviations (`sd`),
RMS or an absolute value, color, transparency, hiding small dust pieces, a zone around a model, and a second map
(a mask or a half map). The built-in templates *Cryo-EM Publication Surface*, *Mesh over Model*, *Half-map comparison*,
*Tomogram slice* and *Mask overlay* are starting points. Put a template on given models with
`figurestyle apply "Mesh over Model" map #2 model #1` (`map2 #3` for a second map).

![Cryo-EM Publication Surface](screenshots/density-surface.png)
![Mesh over Model](screenshots/density-mesh-over-model.png)
![Mask overlay](screenshots/density-mask-overlay.png)

*Illustration only: a map simulated from PDB 4hhb at 6 Å (`molmap`), and a soft mask made with InstantMap's
`instantmap mask`. The thresholds in the templates are starting points: choose the level per map and state it in
the figure legend.*

## Movies from poses

The **Movie** tab turns a few camera positions and templates into a film. A *pose* is a plain ChimeraX named view
(camera and model positions): turn the scene, type a name, press **Save current pose**. Select several poses in the
list and press **Add as steps**: each becomes one step `template | view | frames | pause`. Steps can be dragged,
double-clicked to edit, and `-` as the template keeps the current style. **Record movie** then films the steps.

![Movie tab with four poses and four steps](screenshots/movie-tab-poses.png)

!!! tip "The Movie tab is long: scroll down"
    The Movie tab is taller than a small panel. After the **Poses** list and the **steps** list, scroll down
    inside the panel to reach **Move frames**, **Pause frames**, **Style change**, **Dissolve frames**,
    **Frame rate**, **Output**, and the buttons **Browse...**, **Show command** and **Record movie**. Drag the
    panel's edge to make it taller, or float it (title-bar button) and enlarge the window, to see everything at once.


The same from the command line (poses are made with `view name front`):

```
figurestyle movie "Publication White | front | 40 | 10; Minimal Surface | side | 40 | 10" output film.mp4
figurestyle movie "..." dryRun true jsonFile plan.json    # only plan: steps, frame count
```
Options: `frames` and `pause` (defaults for steps), `blend dissolve|cut`, `fade`, `fps`, `supersample`, `size W,H` (sets the graphics window before recording and restores it afterwards; the film is that size times the display scale). With
`blend dissolve` (default) a change of style is cross-faded (`movie crossfade`) while the camera stands still; `cut`
switches halfway through the move. Rendering needs a normal ChimeraX window (not `--nogui`); do not move or resize the
graphics window while recording. The mp4 is finished shortly after the command returns (ffmpeg runs in the background).

![Example film, PDB 4hhb](screenshots/movie-demo-4hhb.gif)

*Illustration only: PDB 4hhb, four poses and four templates.*

## Image export

Set width/height/supersample/format (PNG, JPEG, TIFF) and whether the background should be
transparent (only meaningful for PNG/TIFF — JPEG has no alpha channel and always exports opaque),
then click **Save Image...** to render the current ChimeraX view with those settings.

## Backing up and sharing templates

![Templates I/O tab](docs/screenshots/tool-panel-templates-io.png)

In **Templates I/O**:
- **Export...** / **Import...** — save your whole template list to a JSON file, or load one back
  in. Same-named templates are overwritten, new names are added alongside your existing ones.
- **Save as .cxc...** / **Run .cxc...** — turn a template into a standalone ChimeraX script (or run
  one), no plugin required to use the script afterward.
- **ChimeraX Built-in Presets** — apply one of ChimeraX's own presets directly, independent of your
  saved templates.

### Sharing a template you made with others

1. **Templates I/O → Export...** for a `.json` file, or **Save as .cxc...** for a standalone
   script.
2. Send that file directly to whoever you want to share it with — they use **Import...** (or
   **Run .cxc...**) to load it in.
3. To contribute it back for other users to discover, open a
   [GitHub Issue or pull request](https://github.com/LUKASinScience/ChimeraX-FigureStyle/issues)
   with the `.json` or `.cxc` file attached.

   Include a short description of what it's for. Accepted submissions get added to the
   [`community-templates/`](community-templates/) folder in the repo.

### Community templates

Browse and download templates other users have submitted:
[`community-templates/`](community-templates/) — download the file, then **Import...** (`.json`)
or **Run .cxc...** (`.cxc`) as above. Nothing's been submitted yet — be the first.

## Command line

Templates are created and tuned in the GUI; once saved, every one of them is fully usable from the
command line — in a `.cxc` script, ChimeraX run headlessly (`--nogui`), or driven by another tool
(including an LLM agent controlling ChimeraX).

```
figurestyle list
```
Lists all saved template names.

```
figurestyle info "Template Name"
```
Prints every field of a template as JSON — useful for inspecting what a template does before
applying it.

```
figurestyle apply "Template Name"
```
Applies a saved template's style to the current session — useful in scripts or for styling many
figures without opening the GUI each time.

```
figurestyle saveImage "Template Name" path/to/output.png
```
Applies the template and saves an image in one step.

```
figurestyle set "Template Name" bgColor #eeeeee showAtoms true atomStyle sphere
```
Changes one or more fields of an existing template and saves it. Covers the fields you'd tweak most
often from a script: `lighting`, `bgColor`, `transparentBg`, `silhouettes`, `silhouetteWidth`,
`cameraMode`, `showCartoon`, `cartoonHelixMode`, `showAtoms`, `atomStyle`, `showSurface`,
`colorMode`, `colorSingle`, `colorPalette`, `imageWidth`, `imageHeight`, `supersample`,
`imageFormat`. For anything beyond this set (fine-grained cartoon xsection/width/thickness per
secondary-structure type, B-factor ranges, etc.), edit the template in the GUI.

```
figurestyle duplicate "Template Name" "New Name"
```
Copies a template under a new name — handy before `set` if you don't want to change the original.

```
figurestyle delete "Template Name"
```
Deletes a template (built-in templates are protected and can't be deleted this way — copy one with
`duplicate` first).

```
figurestyle movie "Template | view | frames | pause; ..." output film.mp4
```
Records a film from steps (see [Movies from poses](#movies-from-poses)).

## Citation

If FigureStyle helped produce a figure in a paper or presentation, a mention of
"ChimeraX-FigureStyle (Lukas W. Bauer)" is appreciated but not required. Machine-readable citation
metadata is in [`CITATION.cff`](CITATION.cff).

## License

MIT — see [`LICENSE.txt`](LICENSE.txt).

## Authors

Lukas W. Bauer, with AI-assisted development by Claude (Anthropic).
