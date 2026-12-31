"""Symmetry axes of a point set: find them, check how well the set really is symmetric, align two sets on their axes.

The points are the atoms of an oligomer or the voxels above a threshold of a density map. Pure NumPy/SciPy (no
ChimeraX), so it is tested on its own (tests/test_symmetry.py).

Method (written for FigureStyle, the idea of drawing/aligning symmetry axes comes from the SymTools ChimeraX script by
lukasaerik, MIT -- no code taken): the centre is the centre of mass; the candidate axes are the principal axes of the
point cloud; a candidate is accepted for a C_n axis only if rotating the points by 360/n degrees about it maps them onto
themselves, measured as the mean distance from every rotated point to its nearest original point (0 for a perfect
oligomer). The best candidate is refined with a small local search. That test also settles the cases the inertia
tensor alone cannot (C2, D2: three different moments) and tells the user when the assumed symmetry does not hold.
"""
import math
import re

import numpy as np

MAX_SAMPLE = 2500          # points rotated and tested per evaluation (the nearest-neighbour tree holds all points)
_SYM = re.compile(r"^([CD])(\d+)$", re.IGNORECASE)


def parse_symmetry(text):
    """'C3' -> ('C', 3), 'd2' -> ('D', 2). Order must be at least 2."""
    m = _SYM.match(str(text).strip())
    if not m or int(m.group(2)) < 2:
        raise ValueError("symmetry must look like C3 or D2 (order 2 or more), got %r" % (text,))
    return m.group(1).upper(), int(m.group(2))


def _unit(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    if n < 1e-12:
        raise ValueError("zero-length vector")
    return v / n


def canonical(direction):
    """Axes have no sign; pick one deterministically (largest component positive)."""
    d = _unit(direction)
    return d if d[np.argmax(np.abs(d))] > 0 else -d


def rotation_matrix(axis, angle):
    """Rodrigues: rotation by `angle` radians about the unit `axis` through the origin."""
    a = _unit(axis)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * (k @ k)


def rotation_angle(r):
    return math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2)))


def _perpendicular_basis(axis):
    a = _unit(axis)
    helper = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = _unit(np.cross(a, helper))
    return e1, np.cross(a, e1)


class _Cloud:
    """Points plus what the symmetry test needs: centre, nearest-neighbour tree, a sample to rotate."""

    def __init__(self, points, seed=0):
        from scipy.spatial import cKDTree
        pts = np.asarray(points, dtype=float)
        if pts.ndim != 2 or pts.shape[1] != 3 or len(pts) < 4:
            raise ValueError("need at least 4 points (x, y, z)")
        self.points = pts
        self.center = pts.mean(axis=0)
        self.tree = cKDTree(pts)
        rng = np.random.default_rng(seed)
        self.sample = pts if len(pts) <= MAX_SAMPLE else pts[rng.choice(len(pts), MAX_SAMPLE, replace=False)]
        dist, _ = self.tree.query(self.sample, k=2)
        self.spacing = float(np.median(dist[:, 1]))                       # typical distance between neighbouring points
        cov = (pts - self.center).T @ (pts - self.center) / len(pts)
        self.principal = np.linalg.eigh(cov)[1].T                         # rows: unit directions, ascending variance
        self.extent = float(np.max(np.linalg.norm(pts - self.center, axis=1)))

    def baseline(self, n, trials=12):
        """What 'not symmetric' looks like for this very set: the same test about random axes. A real C_n axis scores
        far below it; a wrong assumption scores near it (so the verdict adapts to point density and shape)."""
        rng = np.random.default_rng(1)
        return float(np.mean([self.error(_unit(rng.normal(size=3)), n) for _ in range(trials)]))

    def error(self, axis, n):
        """Mean distance (same unit as the points) from each point, rotated by 360/n about `axis` through the
        centre, to the nearest original point. 0 for a perfect C_n set."""
        r = rotation_matrix(axis, 2 * math.pi / n)
        rotated = (self.sample - self.center) @ r.T + self.center
        return float(self.tree.query(rotated)[0].mean())

    def refine(self, axis, n, step=0.05):
        """Local search around `axis` (a small tilt in the two perpendicular directions)."""
        from scipy.optimize import minimize
        e1, e2 = _perpendicular_basis(axis)
        base = _unit(axis)

        def cost(uv):
            return self.error(base + uv[0] * e1 + uv[1] * e2, n)

        res = minimize(cost, [0.0, 0.0], method="Nelder-Mead",
                       options={"initial_simplex": [[0, 0], [step, 0], [0, step]], "xatol": 1e-5, "fatol": 1e-9, "maxiter": 200})
        best = _unit(base + res.x[0] * e1 + res.x[1] * e2)
        return (best, float(res.fun)) if res.fun < cost([0.0, 0.0]) else (base, cost([0.0, 0.0]))


def _best_principal(cloud, n):
    scored = [(cloud.error(a, n), a) for a in cloud.principal]
    err, axis = min(scored, key=lambda t: t[0])
    return cloud.refine(axis, n)


def find_axes(points, symmetry):
    """Axes of `symmetry` ('C3', 'D2', ...) for the point set.

    Returns {"symmetry", "center", "axes": [{"direction", "order", "kind", "error"}], "error", "spacing",
    "baseline", "score"}: `error` is the largest per-axis error (same unit as the points), `score` that divided by the
    error of random axes on the same points: near 0 the set is symmetric, near 1 the assumed symmetry does not hold. For Cn the one
    n-fold axis is returned, for D2 its three 2-fold axes, for Dn (n >= 3) the n-fold axis and one perpendicular 2-fold."""
    kind, n = parse_symmetry(symmetry)
    cloud = _Cloud(points)
    axes = []
    if kind == "C":
        d, e = _best_principal(cloud, n)
        axes.append({"direction": canonical(d), "order": n, "kind": "principal", "error": e})
    elif n == 2:
        for i, a in enumerate(cloud.principal):
            d, e = cloud.refine(a, 2)
            axes.append({"direction": canonical(d), "order": 2, "kind": "C2 #%d" % (i + 1), "error": e})
    else:
        d, e = _best_principal(cloud, n)
        axes.append({"direction": canonical(d), "order": n, "kind": "principal", "error": e})
        e1, e2 = _perpendicular_basis(d)
        angles = np.deg2rad(np.arange(0, 180, 2.0))
        cands = [math.cos(t) * e1 + math.sin(t) * e2 for t in angles]
        errs = [cloud.error(c, 2) for c in cands]
        i = int(np.argmin(errs))
        d2, e_2 = cloud.refine(cands[i], 2, step=0.02)
        axes.append({"direction": canonical(d2), "order": 2, "kind": "C2 (perpendicular)", "error": e_2})
    err = max(a["error"] for a in axes)
    base = cloud.baseline(n)
    return {"symmetry": "%s%d" % (kind, n), "center": cloud.center, "axes": axes, "error": err,
            "spacing": cloud.spacing, "baseline": base, "score": err / base if base > 0 else float("inf"),
            "extent": cloud.extent}


def is_symmetric(result, tolerance=0.35):
    """True when the worst axis error is below `tolerance` times what random axes give for the same points
    (0 = perfect, 1 = no better than a random axis)."""
    return result["score"] <= tolerance


def _minimal_rotation(a, b):
    """Smallest rotation taking unit vector a onto unit vector b."""
    v = np.cross(a, b)
    s, c = np.linalg.norm(v), float(np.dot(a, b))
    if s < 1e-12:
        if c > 0:
            return np.eye(3)
        e1, _ = _perpendicular_basis(a)
        return rotation_matrix(e1, math.pi)            # antiparallel: any half turn about a perpendicular axis
    return rotation_matrix(v / s, math.atan2(s, c))


def align_axes(from_axes, to_axes, from_center, to_center, flip=False, from_points=None, to_points=None):
    """Rotation R and translation t (x' = R x + t) that put the centre of the first set on the centre of the second and
    make from_axes[i] parallel to to_axes[i] for one axis, or for two axes (then the alignment is complete).

    An axis has no sign, so several rotations qualify (2 for one axis, 4 for two). With `from_points` and `to_points`
    the one that makes the points land best on each other is chosen (needed for D_n: only some of the four are
    symmetry operations of the set); without them, or for one axis (the turn about the axis stays free), the one with
    the smallest angle. `flip=True` returns the next best. Returns (R, t, angle_degrees)."""
    fa = [_unit(a) for a in from_axes]
    ta = [_unit(a) for a in to_axes]
    if len(fa) != len(ta) or len(fa) not in (1, 2):
        raise ValueError("give one or two axes on each side, the same number")
    fc, tc = np.asarray(from_center, dtype=float), np.asarray(to_center, dtype=float)
    options = []
    if len(fa) == 1:
        for s in (1, -1):
            options.append(_minimal_rotation(s * fa[0], ta[0]))
    else:
        b2 = ta[1] - np.dot(ta[1], ta[0]) * ta[0]
        b = np.column_stack([ta[0], _unit(b2), np.cross(ta[0], _unit(b2))])
        for s1 in (1, -1):
            for s2 in (1, -1):
                a1 = s1 * fa[0]
                a2 = s2 * fa[1] - np.dot(s2 * fa[1], a1) * a1
                a = np.column_stack([a1, _unit(a2), np.cross(a1, _unit(a2))])
                options.append(b @ a.T)
    if from_points is not None and to_points is not None and len(fa) == 2:
        from scipy.spatial import cKDTree
        tree = cKDTree(np.asarray(to_points, dtype=float))
        sample = np.asarray(from_points, dtype=float)
        if len(sample) > MAX_SAMPLE:
            sample = sample[np.random.default_rng(0).choice(len(sample), MAX_SAMPLE, replace=False)]

        def score(r):
            return float(tree.query((sample - fc) @ r.T + tc)[0].mean())

        options.sort(key=lambda r: (round(score(r), 6), rotation_angle(r)))
    else:
        options.sort(key=rotation_angle)
    r = options[1] if flip and len(options) > 1 else options[0]
    t = tc - r @ fc
    return r, t, math.degrees(rotation_angle(r))


def view_basis(axis, up=(0.0, 1.0, 0.0)):
    """Camera axes (x, y, z) for looking ALONG `axis`: a ChimeraX camera looks down its own -z, so z = -axis."""
    z = -_unit(axis)
    up = _unit(up)
    if abs(np.dot(up, z)) > 0.99:
        up = np.array([1.0, 0, 0])
    x = _unit(np.cross(up, z))
    return x, np.cross(z, x), z
