"""symmetry.py on synthetic oligomers of known symmetry: axes are found, bad symmetry is flagged, alignment is exact."""
import importlib.util
import math
import pathlib

import numpy as np
import pytest

pytest.importorskip("scipy")

spec = importlib.util.spec_from_file_location(
    "symmetry", pathlib.Path(__file__).parent.parent / "src" / "symmetry.py")
sy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sy)

RNG = np.random.default_rng(7)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def angle_between_axes(a, b):
    """Angle in degrees between two axes (sign-free)."""
    return math.degrees(math.acos(min(1.0, abs(float(np.dot(unit(a), unit(b)))))))


def asymmetric_unit(n=40, size=12.0):
    return RNG.normal(size=(n, 3)) * np.array([size, size * 0.6, size * 0.35]) + np.array([20.0, 3.0, 2.0])


def cn_cloud(n, axis, center, unit_pts=None):
    base = asymmetric_unit() if unit_pts is None else unit_pts
    copies = [(rotation @ (base - 0).T).T for rotation in
              (sy.rotation_matrix([0, 0, 1], 2 * math.pi * k / n) for k in range(n))]
    pts = np.vstack(copies)
    r = sy._minimal_rotation(np.array([0, 0, 1.0]), unit(axis))          # z axis -> requested axis
    return pts @ r.T + np.asarray(center, float)


def dn_cloud(n, axis, center):
    base = cn_cloud(n, [0, 0, 1], [0, 0, 0])
    flipped = base * np.array([1, -1, -1])                              # half turn about x gives the D_n partner
    pts = np.vstack([base, flipped])
    r = sy._minimal_rotation(np.array([0, 0, 1.0]), unit(axis))
    return pts @ r.T + np.asarray(center, float)


def nn_error(a, b):
    from scipy.spatial import cKDTree
    return float(cKDTree(b).query(a)[0].mean())


@pytest.mark.parametrize("n", [2, 3, 5, 7])
def test_cn_axis_and_centre_are_recovered(n):
    axis, center = unit([0.3, -0.5, 0.8]), np.array([10.0, -4.0, 25.0])
    res = sy.find_axes(cn_cloud(n, axis, center), "C%d" % n)
    (found,) = res["axes"]
    assert angle_between_axes(found["direction"], axis) < 0.1
    off_axis = np.cross(res["center"] - center, axis)                       # the centre is a point ON the axis line
    assert np.linalg.norm(off_axis) < 1e-6 and res["error"] < 1e-3
    assert sy.is_symmetric(res) and found["order"] == n and res["score"] < 0.05


def test_d2_gives_three_perpendicular_axes():
    center = np.array([1.0, 2.0, 3.0])
    res = sy.find_axes(dn_cloud(2, [0, 0, 1], center), "D2")
    assert len(res["axes"]) == 3 and res["error"] < 1e-3
    dirs = [a["direction"] for a in res["axes"]]
    for i in range(3):
        for j in range(i + 1, 3):
            assert abs(float(np.dot(dirs[i], dirs[j]))) < 0.01
    expected = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for e in expected:                                                    # every coordinate axis is one of them
        assert min(angle_between_axes(d, e) for d in dirs) < 0.5


def test_d3_principal_and_a_perpendicular_two_fold():
    axis = unit([1, 1, 0.2])
    res = sy.find_axes(dn_cloud(3, axis, [0, 0, 0]), "D3")
    principal, c2 = res["axes"]
    assert angle_between_axes(principal["direction"], axis) < 0.1 and principal["order"] == 3
    assert abs(float(np.dot(c2["direction"], principal["direction"]))) < 0.02 and c2["order"] == 2
    assert res["error"] < 0.05


def test_noise_is_tolerated():
    axis = unit([0.2, 0.9, -0.3])
    pts = cn_cloud(4, axis, [5, 5, 5]) + RNG.normal(scale=0.3, size=(160, 3))
    res = sy.find_axes(pts, "C4")
    assert angle_between_axes(res["axes"][0]["direction"], axis) < 2.0


def test_wrong_symmetry_is_flagged():
    pts = asymmetric_unit(200)                                            # no symmetry at all
    res = sy.find_axes(pts, "C3")
    assert not sy.is_symmetric(res) and res["score"] > 0.4
    wrong = sy.find_axes(cn_cloud(3, [0, 0, 1], [0, 0, 0]), "C2")        # a C3 set is not C2
    assert not sy.is_symmetric(wrong)


def test_parse_and_input_errors():
    assert sy.parse_symmetry("c3") == ("C", 3) and sy.parse_symmetry(" D12 ") == ("D", 12)
    for bad in ("C1", "T", "C", "3", "C0", "E3"):
        with pytest.raises(ValueError):
            sy.parse_symmetry(bad)
    with pytest.raises(ValueError):
        sy.find_axes(np.zeros((3, 3)), "C3")


def test_single_axis_alignment_moves_axis_onto_axis_and_centre_onto_centre():
    a, b = unit([1, 2, 3]), unit([-3, 1, 0.5])
    r, t, angle = sy.align_axes([a], [b], [4, 5, 6], [-7, 8, 9])
    assert np.allclose(r @ a, b) or np.allclose(r @ a, -b)
    assert np.allclose(r @ [4, 5, 6] + t, [-7, 8, 9])
    assert angle <= 90.0 + 1e-6                                           # the sign with the smaller turn was chosen
    r_flip, _, angle_flip = sy.align_axes([a], [b], [0, 0, 0], [0, 0, 0], flip=True)
    assert angle_flip >= angle - 1e-9 and np.allclose(r_flip @ a, -(r @ a)) or angle_flip >= angle


def test_antiparallel_axes_do_not_break():
    r, t, angle = sy.align_axes([[0, 0, 1]], [[0, 0, -1]], [0, 0, 0], [0, 0, 0])
    assert np.allclose(r @ np.array([0, 0, 1.0]), [0, 0, 1.0]) or angle == pytest.approx(0.0, abs=1e-6)
    assert abs(np.linalg.det(r) - 1) < 1e-9


def test_two_axis_alignment_recovers_a_known_rotation():
    pts = dn_cloud(3, [0, 0, 1], [0, 0, 0])
    res = sy.find_axes(pts, "D3")
    rot = sy.rotation_matrix(unit([1, 2, -1]), math.radians(70))
    moved = pts @ rot.T + np.array([30.0, -10.0, 5.0])
    res2 = sy.find_axes(moved, "D3")
    r, t, angle = sy.align_axes([a["direction"] for a in res2["axes"]], [a["direction"] for a in res["axes"]],
                                res2["center"], res["center"], from_points=moved, to_points=pts)
    back = moved @ r.T + t
    assert nn_error(back, pts) < 0.05                                      # lands on the original (up to a D3 symmetry op)
    assert abs(np.linalg.det(r) - 1) < 1e-9


@pytest.mark.parametrize("seed", range(12))
def test_d3_alignment_picks_a_real_symmetry_operation_every_time(seed):
    """Of the four sign choices only identity and the half turn about the C2 axis superpose a D3 set; the point
    score must find them regardless of how the random asymmetric unit looks."""
    global RNG
    RNG = np.random.default_rng(seed)
    pts = dn_cloud(3, [0, 0, 1], [0, 0, 0])
    moved = pts @ sy.rotation_matrix(unit(RNG.normal(size=3)), math.radians(70)).T + np.array([30.0, -10.0, 5.0])
    a, b = sy.find_axes(moved, "D3"), sy.find_axes(pts, "D3")
    r, t, _ = sy.align_axes([x["direction"] for x in a["axes"]], [x["direction"] for x in b["axes"]],
                            a["center"], b["center"], from_points=moved, to_points=pts)
    assert nn_error(moved @ r.T + t, pts) < 0.05


def test_view_basis_looks_along_the_axis():
    for axis in ([0, 0, 1], [0, 1, 0], [1, 2, 3]):
        x, y, z = sy.view_basis(axis)
        assert np.allclose(z, -unit(axis)) and abs(float(np.dot(x, y))) < 1e-9 and np.allclose(np.cross(x, y), z)
