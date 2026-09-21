import dataclasses
import json

from chimerax.core.commands import BoolArg, CmdDesc, FloatArg, IntArg, StringArg, register


def figurestyle_apply(session, name):
    from .style_model import load_templates
    templates = {t.name: t for t in load_templates()}
    if name not in templates:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    from chimerax.core.commands import run
    t = templates[name].resolve_for_session(session)
    for cmd in t.to_cxc():
        run(session, cmd)


apply_desc = CmdDesc(required=[("name", StringArg)], synopsis="Apply a FigureStyle template")
register("figurestyle apply", apply_desc, figurestyle_apply)


def figurestyle_list(session):
    from .style_model import load_templates
    names = [t.name for t in load_templates()]
    session.logger.info("FigureStyle templates: " + ", ".join(names))


list_desc = CmdDesc(synopsis="List FigureStyle template names")
register("figurestyle list", list_desc, figurestyle_list)


def figurestyle_info(session, name):
    from .style_model import load_templates
    templates = {t.name: t for t in load_templates()}
    if name not in templates:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    session.logger.info(json.dumps(dataclasses.asdict(templates[name]), indent=2))


info_desc = CmdDesc(required=[("name", StringArg)], synopsis="Show a FigureStyle template's settings as JSON")
register("figurestyle info", info_desc, figurestyle_info)


def figurestyle_duplicate(session, name, new_name):
    from .style_model import load_templates, save_templates
    templates = load_templates()
    src = next((t for t in templates if t.name == name), None)
    if src is None:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    if any(t.name == new_name for t in templates):
        session.logger.error(f"FigureStyle: a template named '{new_name}' already exists")
        return
    templates.append(dataclasses.replace(src, name=new_name))
    save_templates(templates)
    session.logger.info(f"FigureStyle: duplicated '{name}' as '{new_name}'")


duplicate_desc = CmdDesc(
    required=[("name", StringArg), ("new_name", StringArg)],
    synopsis="Duplicate a FigureStyle template (built-ins may be duplicated, GUI templates edited freely)")
register("figurestyle duplicate", duplicate_desc, figurestyle_duplicate)


def figurestyle_delete(session, name):
    from .style_model import DEFAULT_TEMPLATES, load_templates, save_templates
    if name in {t.name for t in DEFAULT_TEMPLATES}:
        session.logger.error("FigureStyle: built-in templates cannot be deleted.")
        return
    templates = load_templates()
    remaining = [t for t in templates if t.name != name]
    if len(remaining) == len(templates):
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    save_templates(remaining)
    session.logger.info(f"FigureStyle: deleted '{name}'")


delete_desc = CmdDesc(required=[("name", StringArg)], synopsis="Delete a FigureStyle template")
register("figurestyle delete", delete_desc, figurestyle_delete)


def figurestyle_save_image(session, name, path):
    from .style_model import load_templates
    from chimerax.core.commands import run
    templates = {t.name: t for t in load_templates()}
    if name not in templates:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    t = templates[name].resolve_for_session(session)
    for cmd in t.to_cxc():
        run(session, cmd)
    run(session, t.export_cmd(path))


save_image_desc = CmdDesc(
    required=[("name", StringArg), ("path", StringArg)],
    synopsis="Apply a FigureStyle template to the current session and save an image")
register("figurestyle saveImage", save_image_desc, figurestyle_save_image)


# Practical subset of FigureStyleTemplate fields exposed for headless/LLM editing —
# the full ~40-field surface stays GUI-only; build templates there, tweak the basics here.
_SET_KEYWORDS = [
    ("lighting", StringArg),
    ("bg_color", StringArg),
    ("transparent_bg", BoolArg),
    ("silhouettes", BoolArg),
    ("silhouette_width", FloatArg),
    ("camera_mode", StringArg),
    ("show_cartoon", BoolArg),
    ("cartoon_helix_mode", StringArg),
    ("show_atoms", BoolArg),
    ("atom_style", StringArg),
    ("show_surface", BoolArg),
    ("color_mode", StringArg),
    ("color_single", StringArg),
    ("color_palette", StringArg),
    ("image_width", IntArg),
    ("image_height", IntArg),
    ("supersample", IntArg),
    ("image_format", StringArg),
]


def figurestyle_set(session, name, **kw):
    from .style_model import load_templates, save_templates
    templates = load_templates()
    idx = next((i for i, t in enumerate(templates) if t.name == name), None)
    if idx is None:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    updates = {k: v for k, v in kw.items() if v is not None}
    if not updates:
        session.logger.warning("FigureStyle: no fields given to 'figurestyle set'")
        return
    templates[idx] = dataclasses.replace(templates[idx], **updates)
    save_templates(templates)
    session.logger.info(f"FigureStyle: updated '{name}' ({', '.join(updates)})")


set_desc = CmdDesc(
    required=[("name", StringArg)], keyword=_SET_KEYWORDS,
    synopsis="Change fields of an existing FigureStyle template")
register("figurestyle set", set_desc, figurestyle_set)
