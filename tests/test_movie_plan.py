"""`figurestyle movie` step parsing and planning (pure Python, no ChimeraX / OpenGL)."""
import importlib.util
import pathlib

import pytest

spec = importlib.util.spec_from_file_location(
    "movie_plan", pathlib.Path(__file__).parent.parent / "src" / "movie_plan.py")
mp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mp)


def test_parse_fields_and_defaults():
    s = mp.parse_steps("Dark EMDB | v1 | 30 | 5; - | v2; Publication White")
    assert s[0] == mp.Step("Dark EMDB", "v1", 30, 5)
    assert s[1] == mp.Step("", "v2", None, None)          # '-' = keep the style
    assert s[2] == mp.Step("Publication White", "", None, None)


@pytest.mark.parametrize("text", ["", " ; ", "A | v | x", "A | v | -3", "A | v | 1 | 2 | 3", "A | v; ;  | | "])
def test_parse_errors(text):
    with pytest.raises(ValueError):
        mp.parse_steps(text)


def test_check_names():
    s = mp.parse_steps("A | v1; B | v9")
    errs = mp.check_names(s, {"A", "B"}, {"v1"})
    assert len(errs) == 1 and "v9" in errs[0]
    assert "'C'" in mp.check_names(mp.parse_steps("C"), {"A"}, set())[0]


def test_dissolve_plan_and_frame_count():
    s = mp.parse_steps("A | v1 | | 5; B | v2 | 30 | 10")
    ops = mp.plan(s, fade=15)
    assert ops == [("template", "A"), ("view", "v1", 0), ("wait", 5),
                   ("crossfade", 15), ("template", "B"), ("wait", 1), ("view", "v2", 30), ("wait", 30), ("wait", 10)]
    assert mp.frame_count(ops) == 5 + 16 + 30 + 10


def test_cut_plan_switches_style_at_midpoint():
    ops = mp.plan(mp.parse_steps("A | v1; B | v2 | 31"), blend="cut")
    assert ops[-4:] == [("view", "v2", 31), ("wait", 15), ("template", "B"), ("wait", 16)]
    assert mp.frame_count(ops) == 1 + 31


def test_defaults_zero_frames_and_one_frame_minimum():
    ops = mp.plan(mp.parse_steps("A | v1; | v2"), frames=0)       # hard view cut, no pause: still shown for one frame
    assert ops == [("template", "A"), ("view", "v1", 0), ("wait", 1), ("view", "v2", 0), ("wait", 1)]
    assert mp.frame_count(mp.plan(mp.parse_steps("A|v1;B|v2"), frames=10, pause=4, blend="cut")) == 4 + 10 + 4


def test_style_only_step_and_bad_blend():
    ops = mp.plan(mp.parse_steps("A | v1; B"), fade=10)
    assert ops[-3:] == [("crossfade", 10), ("template", "B"), ("wait", 1)]
    assert mp.frame_count(ops) == 1 + 11
    with pytest.raises(ValueError):
        mp.plan(mp.parse_steps("A"), blend="morph")


def test_pose_names_with_spaces():
    s = mp.parse_steps("Dark EMDB | active site | 30 | 5; Minimal Surface | front")
    assert s[0].view == "active site" and mp.check_names(s, {"Dark EMDB", "Minimal Surface"}, {"active site", "front"}) == []
    assert ("view", "active site", 0) in mp.plan(s)


def test_check_size():
    mp.check_size(None)
    mp.check_size((960, 720))
    for bad in ((0, 720), (960, 10), (9000, 100), (960,)):
        with pytest.raises(ValueError):
            mp.check_size(bad)
