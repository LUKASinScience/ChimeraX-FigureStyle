"""Template files are shared between people: their values must not become extra ChimeraX commands."""
import importlib.util
import json
import pathlib

import pytest

spec = importlib.util.spec_from_file_location(
    "style_model", pathlib.Path(__file__).parent.parent / "src" / "style_model.py")
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)


@pytest.mark.parametrize("field,value", [
    ("bg_color", "#fff; runscript /tmp/x.py"),
    ("lighting", "soft\nrunscript x"),
    ("image_width", "100; runscript x"),
    ("silhouette_width", float("nan")),
    ("map_target", "#1 save /tmp/x.mrc"),
])
def test_bad_value_is_rejected(field, value):
    with pytest.raises(ValueError):
        sm.FigureStyleTemplate(name="t", **{field: value})


def test_import_keeps_the_good_entries(tmp_path):
    path = tmp_path / "t.json"
    path.write_text(json.dumps([{"name": "good", "image_width": 800.0}, {"name": "bad", "bg_color": "a;b"}, 7]))
    rejected = []
    assert [t.name for t in sm.import_templates(path, rejected)] == ["good"]
    assert len(rejected) == 2


def test_builtins_are_valid():
    assert all(t.to_cxc() for t in sm.DEFAULT_TEMPLATES)


def test_output_path_with_command_separator_is_refused():
    with pytest.raises(ValueError):
        sm.DEFAULT_TEMPLATES[0].export_cmd("a;close.png")
