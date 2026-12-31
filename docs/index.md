---
icon: lucide/palette
---

<p align="center">
  <img src="assets/logo.png" width="72" height="72" alt="FigureStyle icon">
</p>

# FigureStyle

**Set up a figure style once, apply it to any structure. Lighting, cartoon, coloring, density maps, movies and export, as named templates for UCSF ChimeraX.**

[Install from the Toolshed](https://cxtoolshed.rbvi.ucsf.edu/apps/chimeraxfigurestyle){ .md-button .md-button--primary }
[Read the guide](guide.md){ .md-button }

![FigureStyle teaser: hemoglobin 4hhb in Publication White, Dark EMDB and Minimal Surface, then a density map in Cryo-EM Publication Surface, Mesh over Model and Mask overlay](screenshots/teaser.gif)

*Teaser: PDB [4hhb](https://www.rcsb.org/structure/4hhb) (human deoxyhemoglobin). The density maps are simulated from the model with `molmap #1 8` (8 Å), and the mask is a simple threshold of that map; they are illustrations, not experimental maps. Made with `examples/teaser.cxc`.*

## Why FigureStyle

- **One click instead of ten commands.** Lighting, background, silhouettes, camera, per-type cartoon shapes, atoms and surfaces are saved under a name.
- **Made for cryo-EM.** Five density-map templates (Cryo-EM Publication Surface, Mesh over Model, Half-map comparison, Tomogram slice, Mask overlay), colored by a second map such as local resolution.
- **Movies from templates.** Pick camera poses, give each a template, and FigureStyle films them with the style cross-faded.
- **Symmetry that checks itself.** Draw and align the axes of C*n* and D*n* assemblies; a wrong symmetry is reported instead of drawn.
- **Reproducible.** Templates export as JSON, as a standalone `.cxc` script, and run from the command line or a script.

## See it

<div class="grid cards" markdown>

-   ![Style tab](screenshots/tool-panel-style.png)

    **Templates**: ten built-in styles, your own copies, **Apply to Session** and **Save**. [The tool panel](guide.md#the-tool-panel)

-   ![Movie tab](screenshots/movie-tab-poses.png)

    **Movie tab**: save poses, add them as steps, record. [Movies from poses](guide.md#movies-from-poses)

-   ![Density surface](screenshots/density-surface.png)

    **Density maps**: surface, mesh or image with a threshold, a zone around a model and a second map. [Density maps](guide.md#density-maps)

-   ![Mask overlay](screenshots/density-mask-overlay.png)

    **Mask overlay**: a transparent mask or half map over the map. [Density maps](guide.md#density-maps)

</div>

## Start here

<div class="grid cards" markdown>

-   **Install**

    **Tools → More Tools...**, search for **FigureStyle**, **Install**. Or `toolshed install FigureStyle`.

-   **Open**

    **Graphics** tab → **Figure Style** → **FigureStyle**, or `ui tool show "FigureStyle"`.

-   **Try the teaser**

    `open examples/teaser.cxc` in ChimeraX records the film above from PDB 4hhb. [examples/teaser.cxc](https://github.com/LUKASinScience/ChimeraX-FigureStyle/blob/main/examples/teaser.cxc)

</div>

## New in 1.3.0

Movies (command and **Movie** tab), symmetry commands, density-map display and five new templates, safer handling of templates (values are checked, unsaved edits are kept, file names with `;` are refused). See the [changelog](https://github.com/LUKASinScience/ChimeraX-FigureStyle/blob/main/CHANGELOG.md).

## Authors and license

Lukas W. Bauer, with AI-assisted development by Claude (Anthropic). MIT license.
