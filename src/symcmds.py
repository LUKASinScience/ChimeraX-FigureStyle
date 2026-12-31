"""`figurestyle symaxes | symview | symalign`: draw the symmetry axes of an oligomer or map, look along one for a figure, or
superpose two oligomers on their axes. The maths is in symmetry.py (tested without ChimeraX); this file only gathers
points from models and applies the result."""
import numpy as np

from chimerax.core.commands import BoolArg, CmdDesc, FloatArg, IntArg, ModelsArg, StringArg, register
from chimerax.core.errors import UserError

from . import symmetry as sy

_MAX_POINTS = 60000


def _label(model):
    return "#%s %s" % (model.id_string, model.name)
_AXIS_COLORS = [(255, 40, 40, 255), (255, 170, 0, 255), (40, 190, 60, 255), (60, 110, 255, 255)]


def _volume_points(vol, level):
    if level is None:
        surfaces = getattr(vol, "surfaces", None)
        if not surfaces:
            raise UserError("%s has no surface level yet: show it as a surface or give 'level'" % _label(vol))
        level = surfaces[0].level
    matrix = vol.full_matrix()
    ijk = np.argwhere(matrix >= level)[:, ::-1].astype(float)        # array order is k, j, i
    if len(ijk) < 4:
        raise UserError("no voxels at or above level %g in %s" % (level, _label(vol)))
    if len(ijk) > _MAX_POINTS:
        ijk = ijk[np.random.default_rng(0).choice(len(ijk), _MAX_POINTS, replace=False)]
    xyz = vol.data.ijk_to_xyz_transform.transform_points(ijk)
    return vol.scene_position.transform_points(xyz)


def _points(models, level=None):
    """Scene coordinates of every atom (heavy atoms) / every voxel above `level` of the given models."""
    from chimerax.atomic import Structure
    from chimerax.map import Volume
    chunks = []
    for m in models:
        if isinstance(m, Structure):
            atoms = m.atoms
            chunks.append(atoms.filter(atoms.element_numbers > 1).scene_coords)
        elif isinstance(m, Volume):
            chunks.append(_volume_points(m, level))
    if not chunks:
        raise UserError("give atomic structures or density maps")
    pts = np.vstack(chunks)
    if len(pts) > _MAX_POINTS:
        pts = pts[np.random.default_rng(0).choice(len(pts), _MAX_POINTS, replace=False)]
    return pts


def _axes(session, models, symmetry, level):
    try:
        res = sy.find_axes(_points(models, level), symmetry)
    except ValueError as exc:
        raise UserError(str(exc))
    verdict = "symmetric" if sy.is_symmetric(res) else "NOT clearly %s-symmetric" % res["symmetry"]
    session.logger.info("%s: %s (axis error %.2f A, %.0f%% of what a random axis gives; point spacing %.2f A)" % (
        ", ".join(_label(m) for m in models), verdict, res["error"], 100 * res["score"], res["spacing"]))
    for i, a in enumerate(res["axes"], start=1):
        d = a["direction"]
        session.logger.info("  axis %d (%s, order %d): direction (%.3f, %.3f, %.3f), error %.2f A" % (
            i, a["kind"], a["order"], d[0], d[1], d[2], a["error"]))
    if not sy.is_symmetric(res):
        session.logger.warning("figurestyle: the points do not fit %s well; check the symmetry or the selection" % res["symmetry"])
    return res


def figurestyle_symaxes(session, models, symmetry, level=None, length=None, radius=None):
    res = _axes(session, models, symmetry, level)
    from chimerax.markers import MarkerSet, create_link
    ms = MarkerSet(session, "%s axes of %s" % (res["symmetry"], ", ".join(_label(m) for m in models)))
    half = (length / 2.0) if length else 1.15 * res["extent"]
    r = radius if radius else max(0.6, 0.012 * res["extent"])
    for i, a in enumerate(res["axes"]):
        color = _AXIS_COLORS[i % len(_AXIS_COLORS)]
        p1 = ms.create_marker(res["center"] - half * a["direction"], color, r)
        p2 = ms.create_marker(res["center"] + half * a["direction"], color, r)
        create_link(p1, p2, color, r)
    session.models.add([ms])
    return ms


def figurestyle_symview(session, models, symmetry, axis=1, level=None):
    res = _axes(session, models, symmetry, level)
    if not 1 <= axis <= len(res["axes"]):
        raise UserError("axis must be between 1 and %d for %s" % (len(res["axes"]), res["symmetry"]))
    direction = res["axes"][axis - 1]["direction"]
    from chimerax.geometry import Place
    from chimerax.core.commands import run
    x, y, z = sy.view_basis(direction)
    origin = res["center"] - direction * 3 * res["extent"]
    session.main_view.camera.position = Place(matrix=np.column_stack([x, y, z, origin]))
    run(session, "view " + " ".join(m.atomspec for m in models))
    session.logger.info("looking along axis %d (%s)" % (axis, res["axes"][axis - 1]["kind"]))


def figurestyle_symalign(session, models, to, symmetry, axis=None, to_axis=None, flip=False, level=None):
    mine = _axes(session, models, symmetry, level)
    theirs = _axes(session, to, symmetry, level)
    na, nb = len(mine["axes"]), len(theirs["axes"])
    from_pts, to_pts = _points(models, level), _points(to, level)
    if axis is not None or to_axis is not None:
        i, j = (axis or 1) - 1, (to_axis or 1) - 1
        if not (0 <= i < na and 0 <= j < nb):
            raise UserError("axis numbers must be between 1 and %d" % na)
        fa, ta = [mine["axes"][i]["direction"]], [theirs["axes"][j]["direction"]]
        full = False
    else:
        k = min(2, na, nb)
        fa, ta = [a["direction"] for a in mine["axes"][:k]], [a["direction"] for a in theirs["axes"][:k]]
        full = k == 2
    r, t, angle = sy.align_axes(fa, ta, mine["center"], theirs["center"], flip=flip,
                                from_points=from_pts if full else None, to_points=to_pts if full else None)
    from chimerax.geometry import Place
    move = Place(matrix=np.column_stack([r, t]))
    for m in models:
        m.scene_position = move * m.scene_position
    moved = (from_pts - mine["center"]) @ r.T + theirs["center"]
    from scipy.spatial import cKDTree
    gap = float(cKDTree(to_pts).query(moved)[0].mean())
    session.logger.info("moved %s onto %s: rotation %.1f degrees; mean distance of the moved points to the other set %.2f A%s" % (
        ", ".join(_label(m) for m in models), ", ".join(_label(m) for m in to), angle, gap,
        "" if full else " (one axis only: the turn about it is not fitted)"))


_common = [("level", FloatArg)]
register("figurestyle symaxes", CmdDesc(
    required=[("models", ModelsArg), ("symmetry", StringArg)], keyword=_common + [("length", FloatArg), ("radius", FloatArg)],
    synopsis="Draw the symmetry axes (C3, D2, ...) of an oligomer or density map"), figurestyle_symaxes)
register("figurestyle symview", CmdDesc(
    required=[("models", ModelsArg), ("symmetry", StringArg)], keyword=_common + [("axis", IntArg)],
    synopsis="Turn the view to look along a symmetry axis"), figurestyle_symview)
register("figurestyle symalign", CmdDesc(
    required=[("models", ModelsArg)],
    keyword=[("to", ModelsArg), ("symmetry", StringArg), ("axis", IntArg), ("to_axis", IntArg), ("flip", BoolArg)] + _common,
    required_arguments=["to", "symmetry"],
    synopsis="Move one oligomer or map onto another so their symmetry axes coincide"), figurestyle_symalign)
