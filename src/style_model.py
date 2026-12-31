import json
import math
import pathlib
import shutil
from dataclasses import asdict, dataclass, fields, replace

# Perceptually uniform, colorblind-friendly palettes. ChimeraX (1.11) doesn't ship these by
# name, so they are written out as 9 evenly spaced hex stops that `palette` accepts directly
# (sampled from matplotlib's CC0 viridis family).
NAMED_PALETTES = {
    "viridis": "#440154:#472d7b:#3b528b:#2c728e:#21918c:#28ae80:#5ec962:#addc30:#fde725",
    "cividis": "#00224e:#1a386f:#434e6c:#61656f:#7d7c78:#9b9476:#bcae6c:#dec958:#fee838",
    "magma": "#000004:#1d1147:#51127c:#832681:#b73779:#e75263:#fc8961:#fec488:#fcfdbf",
    "plasma": "#0d0887:#4c02a1:#7e03a8:#aa2395:#cc4778:#e66c5c:#f89540:#fdc527:#f0f921",
    "inferno": "#000004:#210c4a:#57106e:#8a226a:#bc3754:#e45a31:#f98e09:#f9cb35:#fcffa4",
}


# Atom specs stay one word: with a space, a second keyword could ride along (`volume #1 save <file>`).
_SPEC_FIELDS = {"map_target", "map_sample", "map2_target", "map_zone_model", "color_single_target"}


def check_output_path(path: str):
    """ChimeraX splits a command line at ';' even inside quotes, so such a file name cannot be passed on."""
    if ";" in path or "\n" in path:
        raise ValueError("File names with ';' cannot be saved by ChimeraX: " + path)


def run_commands(session, commands) -> list:
    """Run a template's ChimeraX commands one by one. A command that fails (for example `color sample` when the second
    map is not open) is logged as a warning and the rest still run, so the style is applied as far as possible.
    Returns the list of commands that failed."""
    from chimerax.core.commands import run
    failed = []
    for cmd in commands:
        try:
            run(session, cmd)
        except Exception as exc:
            session.logger.warning("FigureStyle: '%s' failed: %s" % (cmd, exc))
            failed.append(cmd)
    return failed


def resolve_palette(name: str) -> str:
    """Expand one of our palette names to hex stops; anything else is a ChimeraX palette as-is."""
    return NAMED_PALETTES.get(name, name)


@dataclass
class FigureStyleTemplate:
    name: str

    # Lighting: one mode, or comma-separated for multiple ("flat, soft")
    lighting: str = "soft"
    lighting_shadows: bool = True
    lighting_intensity: float = 1.0

    # Background
    bg_color: str = "#ffffff"         # hex color
    transparent_bg: bool = True

    # Silhouettes
    silhouettes: bool = True
    silhouette_width: float = 3.0

    # Camera
    camera_mode: str = "ortho"        # "ortho" | "perspective"

    # Cartoon — protein
    show_cartoon: bool = True
    cartoon_custom_style: bool = True     # False = keep ChimeraX's own default helix/strand look
    cartoon_helix_mode: str = "default"   # "default" | "tube" | "wrap"
    # xsection values: "oval" | "rectangle" | "barbell" | "piping" | "round" | "square"
    cartoon_helix_xsection: str = "oval"
    cartoon_helix_width: float = 2.0
    cartoon_helix_thickness: float = 2.0
    cartoon_strand_xsection: str = "rectangle"
    cartoon_strand_width: float = 2.0
    cartoon_strand_thickness: float = 2.0
    cartoon_coil_xsection: str = "oval"
    cartoon_coil_thickness: float = 2.0   # width doesn't apply to coil
    cartoon_sides: int = 12               # even integer, 4-24: segments for tube/oval cross-sections
    cartoon_arrows: bool = False
    cartoon_arrows_helix: bool = False
    cartoon_arrow_scale: float = 2.0      # 1.0-5.0
    cartoon_divisions: int = 20           # 2-40
    cartoon_bar_scale: float = 0.5
    cartoon_bar_sides: int = 18           # even integer, 4-24
    cartoon_radius: str = "auto"          # "auto" or a number > 0
    cartoon_worm: bool = False            # smooth worm/tube through the backbone

    # Atoms
    show_atoms: bool = False
    atom_style: str = "stick"         # "ball" | "sphere" | "stick"

    # Surface
    show_surface: bool = False

    # Coloring
    color_mode: str = "none"          # "none" | "single" | "chain" | "bfactor" | "heteroatom" | "alphafold"
    color_single: str = "#ffff00"
    color_single_target: str = ""     # e.g. "#1/A"; empty = whole structure
    color_palette: str = "pastel2-4"          # for "chain" mode (rainbow palette)
    bfactor_palette: str = "blue:white:red"   # for "bfactor" mode
    bfactor_min: float = 0.0
    bfactor_max: float = 40.0
    bfactor_key: bool = True

    # Density map coloring (e.g. a map surface colored by a local-resolution map)
    map_color_mode: str = "none"      # "none" | "sample"
    map_target: str = "#1"            # map whose surface gets colored
    map_sample: str = "#2"            # map whose values are sampled (e.g. a local-resolution map)
    map_palette: str = "cividis"      # a NAMED_PALETTES name or any ChimeraX palette
    map_range: str = ""               # "min,max" in the sampled map's units; empty = ChimeraX default
    map_key: bool = True

    # Density map display (all off by default, so older templates load unchanged)
    map_show: bool = False            # apply the map display below to map_target
    map_style: str = "surface"        # "surface" | "mesh" | "image"
    map_level_mode: str = "sd"        # "sd" (sdLevel) | "rms" (rmsLevel) | "level" (absolute); ignored for "image"
    map_level: float = 3.0            # a starting point, not a rule: choose per map (volume/molecular weight, legend)
    map_color: str = "#b0c4de"
    map_transparency: float = 0.0     # 0 opaque .. 1 invisible
    map_brightness: float = 1.0
    map_square_mesh: bool = True
    map_dust_size: float = 0.0        # surface dust size in A; 0 = off
    map_zone_model: str = ""          # model spec; show the map only within map_zone_range of it ("" = off)
    map_zone_range: float = 3.0
    map2_target: str = ""             # optional second map (mask, half map); "" = off
    map2_style: str = "mesh"
    map2_level_mode: str = "sd"
    map2_level: float = 3.0
    map2_color: str = "#ff8c00"
    map2_transparency: float = 0.7

    # Export
    image_width: int = 2400
    image_height: int = 2400
    supersample: int = 4              # 1 | 2 | 4 | 8
    image_format: str = "png"         # "png" | "jpeg" | "tiff"

    def __post_init__(self):
        """Values end up inside ChimeraX command lines, and templates come from shared JSON files:
        ';' or a line break would start a second command."""
        for f in fields(self):
            v = getattr(self, f.name)
            if f.type is str:
                if isinstance(v, (int, float)) and f.name == "cartoon_radius":
                    v = str(v)
                    setattr(self, f.name, v)
                ok = isinstance(v, str) and (f.name == "name" or not any(c == ";" or ord(c) < 32 for c in v))
                if ok and f.name in _SPEC_FIELDS:
                    ok = not any(c.isspace() for c in v.strip())
            elif f.type is bool:
                ok = v in (True, False)
            else:
                ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                if ok and f.type is int:
                    ok = v == int(v)
                    if ok:
                        setattr(self, f.name, int(v))
            if not ok:
                raise ValueError(f"invalid value for {f.name}: {v!r}")

    def to_cxc(self) -> list[str]:
        """Return list of ChimeraX commands that apply this template."""
        sil = "true" if self.silhouettes else "false"
        arrows = "true" if self.cartoon_arrows else "false"
        arrows_helix = "true" if self.cartoon_arrows_helix else "false"
        worm = "true" if self.cartoon_worm else "false"

        cmds = [
            f"set bgColor {self.bg_color}",
            f"graphics silhouettes {sil} width {self.silhouette_width}",
            f"camera {'ortho' if self.camera_mode == 'ortho' else 'mono'}",
        ]

        # Cartoon / Ribbon
        if self.show_cartoon:
            cmds.append("cartoon")
            if self.cartoon_custom_style:
                cmds.append(
                    f"cartoon style helix xsection {self.cartoon_helix_xsection} "
                    f"width {self.cartoon_helix_width} thickness {self.cartoon_helix_thickness}"
                )
                cmds.append(
                    f"cartoon style strand xsection {self.cartoon_strand_xsection} "
                    f"width {self.cartoon_strand_width} thickness {self.cartoon_strand_thickness}"
                )
                cmds.append(
                    f"cartoon style coil xsection {self.cartoon_coil_xsection} "
                    f"thickness {self.cartoon_coil_thickness}"
                )
                cmds.append(
                    f"cartoon style protein modeHelix {self.cartoon_helix_mode} "
                    f"sides {self.cartoon_sides} worm {worm} "
                    f"divisions {self.cartoon_divisions} radius {self.cartoon_radius} "
                    f"barScale {self.cartoon_bar_scale} barSides {self.cartoon_bar_sides}"
                )
                cmds.append(
                    f"cartoon style protein arrows {arrows} arrowsHelix {arrows_helix} "
                    f"arrowScale {self.cartoon_arrow_scale}"
                )
            else:
                cmds.append(
                    "cartoon style helix modeHelix default xsection oval width 2.0 thickness 0.4"
                )
                cmds.append("cartoon style strand xsection rectangle width 2.0 thickness 0.4")
                cmds.append("cartoon style coil xsection oval thickness 0.4")
                cmds.append("cartoon style nucleic xsection rectangle width 2.0 thickness 0.4")
                cmds.append(
                    "cartoon style protein sides 12 arrows true arrowsHelix false "
                    "arrowScale 2.0 barScale 0.5 barSides 18 radius auto worm false"
                )
        else:
            cmds.append("hide cartoons")

        # Atoms
        if self.show_atoms:
            cmds.append("show atoms")
            cmds.append(f"style {self.atom_style}")
        else:
            cmds.append("hide atoms")

        # Surface
        if self.show_surface:
            cmds.append("surface")
        else:
            cmds.append("hide surfaces")

        # Lighting
        shadows = "true" if self.lighting_shadows else "false"
        for mode in self.lighting.split(","):
            mode = mode.strip()
            if mode:
                cmds.append(f"lighting {mode} shadows {shadows} intensity {self.lighting_intensity}")

        # Coloring
        if self.color_mode == "single":
            if self.color_single_target:
                cmds.append(f"color {self.color_single_target} {self.color_single}")
            else:
                cmds.append(f"color {self.color_single}")
        elif self.color_mode == "chain":
            cmds.append(f"rainbow palette {resolve_palette(self.color_palette)}")
        elif self.color_mode == "bfactor":
            key = "true" if self.bfactor_key else "false"
            cmds.append(
                f"color bfactor palette {resolve_palette(self.bfactor_palette)} "
                f"range {self.bfactor_min},{self.bfactor_max} key {key}"
            )
        elif self.color_mode == "heteroatom":
            cmds.append("color byhetero")
        elif self.color_mode == "alphafold":
            cmds.append("color bfactor palette alphafold range 0,100 key true")

        if self.map_color_mode == "sample":
            rng = f" range {self.map_range.strip()}" if self.map_range.strip() else ""
            cmds.append(
                f"color sample {self.map_target} map {self.map_sample} "
                f"palette {resolve_palette(self.map_palette)}{rng} key {'true' if self.map_key else 'false'}"
            )

        cmds += self._map_cmds()
        return cmds

    def _map_cmds(self) -> list[str]:
        """Density display of map_target (and map2_target). Nothing unless map_show / map2_target is set."""
        cmds = []
        for on, spec, style, mode, level, color, transp in (
            (self.map_show, self.map_target, self.map_style, self.map_level_mode, self.map_level, self.map_color,
             self.map_transparency),
            (bool(self.map2_target.strip()), self.map2_target, self.map2_style, self.map2_level_mode, self.map2_level,
             self.map2_color, self.map2_transparency),
        ):
            if not on:
                continue
            lv = ""
            if style != "image":
                lv = {"sd": " sdLevel ", "rms": " rmsLevel ", "level": " level "}.get(mode, " sdLevel ") + f"{level}"
            cmd = f"volume {spec} show style {style}{lv} color {color} transparency {transp}"
            if spec == self.map_target:
                if self.map_brightness != 1.0:       # 1.0 is ChimeraX's default; sending it lightened the color (checked)
                    cmd += f" brightness {self.map_brightness}"
                if style == "mesh":
                    cmd += f" squareMesh {'true' if self.map_square_mesh else 'false'}"
            cmds.append(cmd)
            if style != "image" and spec == self.map_target and self.map_dust_size > 0:
                cmds.append(f"surface dust {spec} size {self.map_dust_size}")
            if spec == self.map_target and self.map_zone_model.strip():
                cmds.append(f"volume zone {spec} nearAtoms {self.map_zone_model.strip()} range {self.map_zone_range}")
        return cmds

    def export_cmd(self, path: str) -> str:
        check_output_path(path)
        transparent = "true" if (self.transparent_bg and self.image_format != "jpeg") else "false"
        return (f"save {path} width {self.image_width} height {self.image_height} "
                f"supersample {self.supersample} transparentBackground {transparent}")

    def resolve_for_session(self, session) -> "FigureStyleTemplate":
        """Return self, or a copy with an invalid color_single_target cleared."""
        if self.color_mode != "single" or not self.color_single_target:
            return self
        try:
            from chimerax.atomic import Structure
        except ImportError:
            return self
        for s in session.models.list(type=Structure):
            for c in s.chains:
                if f"#{s.id_string}{c.atomspec}" == self.color_single_target:
                    return self
        return replace(self, color_single_target="")


DEFAULT_TEMPLATES = [
    FigureStyleTemplate(
        name="Publication White",
        lighting="soft", bg_color="#ffffff", transparent_bg=True,
        silhouettes=True, silhouette_width=3.0,
        camera_mode="ortho",
        show_cartoon=True,
        cartoon_helix_mode="tube",
        cartoon_arrows=True,
        show_atoms=False,
        show_surface=False,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Dark EMDB",
        lighting="full", bg_color="#1a1a1a", transparent_bg=False,
        silhouettes=False, silhouette_width=3.0,
        camera_mode="perspective",
        show_cartoon=True,
        cartoon_helix_mode="tube",
        cartoon_helix_width=2.5, cartoon_helix_thickness=2.5,
        cartoon_strand_width=2.5, cartoon_strand_thickness=2.5,
        cartoon_coil_thickness=2.5,
        cartoon_arrows=False,
        show_atoms=False,
        show_surface=False,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Minimal Stick",
        lighting="flat, soft", bg_color="#ffffff", transparent_bg=True,
        silhouettes=False,
        camera_mode="perspective",
        show_cartoon=False,
        show_atoms=True, atom_style="stick",
        show_surface=False,
        image_width=1800, image_height=1800, supersample=2,
    ),
    FigureStyleTemplate(
        name="Cryo-EM Local Resolution",
        lighting="soft", lighting_shadows=False, bg_color="#ffffff", transparent_bg=True,
        silhouettes=True, silhouette_width=2.0,
        camera_mode="ortho",
        show_cartoon=False, show_atoms=False, show_surface=False,
        map_color_mode="sample", map_target="#1", map_sample="#2", map_palette="cividis", map_key=True,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Minimal Ribbon",
        lighting="soft", lighting_shadows=False, bg_color="#ffffff", transparent_bg=False,
        silhouettes=False, silhouette_width=1.0,
        camera_mode="ortho",
        show_cartoon=True,
        cartoon_helix_thickness=0.4, cartoon_strand_thickness=0.4, cartoon_coil_thickness=0.4,
        cartoon_arrows=True,
        show_atoms=False,
        show_surface=False,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Minimal Surface",
        lighting="soft", lighting_shadows=False, bg_color="#ffffff", transparent_bg=False,
        silhouettes=False, silhouette_width=1.0,
        camera_mode="ortho",
        show_cartoon=False,
        cartoon_helix_thickness=0.4, cartoon_strand_thickness=0.4, cartoon_coil_thickness=0.4,
        cartoon_arrows=True,
        show_atoms=False,
        show_surface=True,
        image_width=2400, image_height=2400, supersample=4,
    ),
]


# Added in 1.2 for density maps. load_templates() appends them to an older template file once.
# (ponytail: a built-in you delete comes back on the next load; add a seen-marker if that annoys.)
MAP_TEMPLATES = [
    FigureStyleTemplate(
        name="Cryo-EM Publication Surface",
        lighting="soft", bg_color="#ffffff", transparent_bg=True, silhouettes=True, silhouette_width=1.0,
        show_cartoon=False, show_atoms=False, show_surface=False,
        map_show=True, map_style="surface", map_level_mode="sd", map_level=3.0, map_color="#b0c4de", map_dust_size=5.0,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Mesh over Model",
        lighting="simple", bg_color="#ffffff", silhouettes=False,
        show_cartoon=True, show_atoms=True, atom_style="stick",
        map_show=True, map_style="mesh", map_level_mode="sd", map_level=3.0, map_color="#5b8def",
        map_zone_model="#2", map_zone_range=2.5,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Half-map comparison",
        lighting="soft", bg_color="#ffffff", silhouettes=True, silhouette_width=1.0,
        show_cartoon=False, show_atoms=False, show_surface=False,
        map_show=True, map_target="#1", map_style="surface", map_level_mode="sd", map_level=3.0, map_color="#b0c4de",
        map2_target="#2", map2_style="surface", map2_level_mode="sd", map2_level=3.0, map2_color="#e8a0a0",
        map2_transparency=0.0,
        image_width=2400, image_height=2400, supersample=4,
    ),
    FigureStyleTemplate(
        name="Tomogram slice",
        lighting="flat", bg_color="#000000", silhouettes=False, camera_mode="ortho",
        show_cartoon=False, show_atoms=False, show_surface=False,
        map_show=True, map_style="image", map_color="#ffffff", map_transparency=0.5,
        image_width=2400, image_height=2400, supersample=2,
    ),
    FigureStyleTemplate(
        name="Mask overlay",
        lighting="soft", bg_color="#ffffff", silhouettes=False,
        show_cartoon=False, show_atoms=False, show_surface=False,
        map_show=True, map_style="surface", map_level_mode="sd", map_level=3.0, map_color="#b0c4de",
        map2_target="#2", map2_style="surface", map2_level_mode="level", map2_level=0.5, map2_color="#ff8c00",
        map2_transparency=0.75,   # a mesh of a soft mask is a dense grid; a faint surface reads better (checked on a real mask)
        image_width=2400, image_height=2400, supersample=4,
    ),
]
DEFAULT_TEMPLATES += MAP_TEMPLATES


def _template_path() -> pathlib.Path:
    try:
        import chimerax
        data_dir = pathlib.Path(chimerax.app_dirs.user_data_dir)
        return data_dir / "figure_style_templates.json"
    except (ImportError, AttributeError):
        return pathlib.Path.home() / ".figure_style_templates.json"


def export_templates(templates: list[FigureStyleTemplate], path) -> None:
    with open(path, "w") as f:
        json.dump([asdict(t) for t in templates], f, indent=2)


_FIELD_NAMES = {f.name for f in fields(FigureStyleTemplate)}


def import_templates(path, rejected: list = None) -> list[FigureStyleTemplate]:
    """Templates from a JSON file. Invalid entries are left out and described in `rejected`."""
    with open(path) as f:
        data = json.load(f)
    templates = []
    for entry in data:
        try:
            filtered = {k: v for k, v in entry.items() if k in _FIELD_NAMES}
            templates.append(FigureStyleTemplate(**filtered))
        except (AttributeError, TypeError, ValueError) as exc:
            if rejected is not None:
                name = entry.get("name", "?") if isinstance(entry, dict) else "?"
                rejected.append(f"'{name}': {exc}")
    return templates


def load_templates() -> list[FigureStyleTemplate]:
    path = _template_path()
    if not path.exists():
        save_templates(DEFAULT_TEMPLATES)
        return list(DEFAULT_TEMPLATES)
    rejected = []
    templates = import_templates(path, rejected)
    if rejected:   # keep the original: the next save writes only the valid entries
        shutil.copyfile(path, path.with_suffix(".rejected.json"))
    have = {t.name for t in templates}
    missing = [t for t in MAP_TEMPLATES if t.name not in have]
    if missing:
        templates += missing
        save_templates(templates)
    return templates


def save_templates(templates: list[FigureStyleTemplate]) -> None:
    export_templates(templates, _template_path())
