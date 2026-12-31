import dataclasses
import json

from chimerax.core.commands import BoolArg, CmdDesc, EnumOf, FloatArg, Int2Arg, IntArg, SaveFileNameArg, StringArg, register


def _replace(template, updates):
    from chimerax.core.errors import UserError
    try:
        return dataclasses.replace(template, **updates)
    except ValueError as exc:
        raise UserError(f"FigureStyle: {exc}")


def figurestyle_apply(session, name, map=None, map2=None, sample=None, model=None):
    """map/map2/sample/model override the template's map_target / map2_target / map_sample / map_zone_model
    (so reliontree can apply a map template to whatever model ids it just opened)."""
    from .style_model import load_templates
    templates = {t.name: t for t in load_templates()}
    if name not in templates:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    from chimerax.core.commands import run
    t = templates[name].resolve_for_session(session)
    over = {k: v for k, v in (("map_target", map), ("map2_target", map2), ("map_sample", sample),
                              ("map_zone_model", model)) if v}
    if over:
        t = _replace(t, over)
    from .style_model import run_commands
    run_commands(session, t.to_cxc())


apply_desc = CmdDesc(required=[("name", StringArg)],
                     keyword=[("map", StringArg), ("map2", StringArg), ("sample", StringArg), ("model", StringArg)],
                     synopsis="Apply a FigureStyle template (optionally on given map/model specs)")
register("figurestyle apply", apply_desc, figurestyle_apply)


def figurestyle_list(session, json_file=None):
    from .style_model import load_templates
    from . import jsonout
    names = [t.name for t in load_templates()]
    jsonout.write(json_file, "figurestyle list", {"templates": names})
    session.logger.info("FigureStyle templates: " + ", ".join(names))


list_desc = CmdDesc(keyword=[("json_file", SaveFileNameArg)], synopsis="List FigureStyle template names")
register("figurestyle list", list_desc, figurestyle_list)


def figurestyle_info(session, name, json_file=None):
    from .style_model import load_templates
    from . import jsonout
    templates = {t.name: t for t in load_templates()}
    if name not in templates:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        jsonout.write(json_file, "figurestyle info", error=f"no template named '{name}'")
        return
    jsonout.write(json_file, "figurestyle info", {"template": dataclasses.asdict(templates[name])})
    session.logger.info(json.dumps(dataclasses.asdict(templates[name]), indent=2))


info_desc = CmdDesc(required=[("name", StringArg)], keyword=[("json_file", SaveFileNameArg)], synopsis="Show a FigureStyle template's settings as JSON")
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
    from chimerax.core.commands import run, quote_if_necessary
    templates = {t.name: t for t in load_templates()}
    if name not in templates:
        session.logger.error(f"FigureStyle: no template named '{name}'")
        return
    t = templates[name].resolve_for_session(session)
    from .style_model import run_commands
    try:
        save = t.export_cmd(quote_if_necessary(path))   # before the style is applied
    except ValueError as exc:
        from chimerax.core.errors import UserError
        raise UserError(f"FigureStyle: {exc}")
    run_commands(session, t.to_cxc())
    run(session, save)


save_image_desc = CmdDesc(
    required=[("name", StringArg), ("path", StringArg)],
    synopsis="Apply a FigureStyle template to the current session and save an image")
register("figurestyle saveImage", save_image_desc, figurestyle_save_image)


def figurestyle_movie(session, steps, output=None, frames=60, pause=0, blend="dissolve", fade=15, fps=25,
                      supersample=1, size=None, dry_run=False, json_file=None):
    """Film from steps `template | view | frames | pause; ...` (see movie_plan.py). Views are saved with `view name X`."""
    from . import jsonout, movie_plan as mp
    from .style_model import load_templates, run_commands, check_output_path
    from chimerax.core.commands import run, quote_if_necessary
    from chimerax.core.errors import UserError
    try:
        parsed = mp.parse_steps(steps)
        templates = {t.name: t for t in load_templates()}
        views = getattr(getattr(session, "_named_views", None), "views", {})
        errors = mp.check_names(parsed, templates, views)
        if errors:
            raise ValueError("; ".join(errors))
        ops = mp.plan(parsed, frames, pause, blend, fade)
        mp.check_size(size)
        check_output_path(output or "")
    except ValueError as exc:
        jsonout.write(json_file, "figurestyle movie", error=str(exc))
        raise UserError("FigureStyle movie: %s" % exc)
    n = mp.frame_count(ops)
    info = {"steps": [dataclasses.asdict(s) for s in parsed], "frames": n, "fps": fps, "seconds": round(n / fps, 2),
            "output": output, "dry_run": dry_run}
    session.logger.info("FigureStyle movie: %d steps, %d frames, %.1f s at %d fps" % (len(parsed), n, n / fps, fps))
    if dry_run:
        jsonout.write(json_file, "figurestyle movie", info)
        return
    if not output:
        raise UserError("FigureStyle movie: give 'output <file.mp4>' (or use 'dryRun true')")
    old_size = tuple(session.main_view.window_size)
    if size and tuple(size) != old_size:
        run(session, "windowsize %d %d" % tuple(size))   # restored in the finally below
        got = tuple(session.main_view.window_size)
        if got != tuple(size):
            session.logger.warning("FigureStyle movie: the window could not be set to %d x %d (screen limit?), recording at %d x %d"
                                   % (tuple(size) + got))
    run(session, "movie record supersample %d" % supersample)
    try:
        for op in ops:
            if op[0] == "template":
                run_commands(session, templates[op[1]].resolve_for_session(session).to_cxc())
            elif op[0] == "view":
                run(session, "view %s %d" % (quote_if_necessary(op[1]), op[2]) if op[2] else "view %s" % quote_if_necessary(op[1]))
            elif op[0] == "wait":
                run(session, "wait %d" % op[1])
            else:
                run(session, "movie crossfade %d" % op[1])
        run(session, "movie encode %s framerate %d" % (quote_if_necessary(output), fps))
    except Exception as exc:
        # A recorder left behind blocks every later recording. `movie abort` only stops a running
        # encoder (and raises otherwise), `movie reset` discards the recorder. Keep the first error.
        movie = getattr(session, "movie", None)
        if movie is not None:
            try:
                run(session, "movie abort" if movie.encoder else "movie reset")
            except Exception as cleanup:
                session.logger.warning("FigureStyle movie: could not clean up the recording: %s" % cleanup)
        jsonout.write(json_file, "figurestyle movie", error=str(exc))
        raise
    finally:
        if size and tuple(session.main_view.window_size) != old_size:
            run(session, "windowsize %d %d" % old_size)
    jsonout.write(json_file, "figurestyle movie", info)
    session.logger.info("FigureStyle movie: encoding %s (ffmpeg runs in the background)" % output)


movie_desc = CmdDesc(
    required=[("steps", StringArg)],
    keyword=[("output", SaveFileNameArg), ("frames", IntArg), ("pause", IntArg), ("blend", EnumOf(("dissolve", "cut"))),
             ("fade", IntArg), ("fps", IntArg), ("supersample", IntArg), ("size", Int2Arg), ("dry_run", BoolArg), ("json_file", SaveFileNameArg)],
    synopsis="Record a film from steps of FigureStyle template, saved view, frames and pause")
register("figurestyle movie", movie_desc, figurestyle_movie)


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
    ("map_show", BoolArg), ("map_style", StringArg), ("map_level_mode", StringArg), ("map_level", FloatArg),
    ("map_color", StringArg), ("map_transparency", FloatArg), ("map_dust_size", FloatArg),
    ("map2_target", StringArg), ("map2_level", FloatArg), ("map2_transparency", FloatArg),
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
    templates[idx] = _replace(templates[idx], updates)
    save_templates(templates)
    session.logger.info(f"FigureStyle: updated '{name}' ({', '.join(updates)})")


set_desc = CmdDesc(
    required=[("name", StringArg)], keyword=_SET_KEYWORDS,
    synopsis="Change fields of an existing FigureStyle template")
register("figurestyle set", set_desc, figurestyle_set)

from . import symcmds  # noqa: E402,F401  (registers figurestyle symaxes / symview / symalign)
