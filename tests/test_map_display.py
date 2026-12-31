"""Density-map fields: commands generated, old templates still load, built-ins are added to an old file."""
import dataclasses
import importlib.util
import json
import pathlib

spec = importlib.util.spec_from_file_location(
    "style_model", pathlib.Path(__file__).parent.parent / "src" / "style_model.py")
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)


def test_off_by_default():
    assert not any(c.startswith(("volume", "surface dust")) for c in sm.FigureStyleTemplate(name="t").to_cxc())


def test_surface_with_dust_and_zone():
    t = sm.FigureStyleTemplate(name="t", map_show=True, map_target="#3", map_level=2.5, map_dust_size=6,
                               map_zone_model="#1", map_zone_range=2.0, map_brightness=1.2)
    cmds = t.to_cxc()
    assert "volume #3 show style surface sdLevel 2.5 color #b0c4de transparency 0.0 brightness 1.2" in cmds
    assert not any("brightness" in c for c in sm.FigureStyleTemplate(name="t", map_show=True).to_cxc())
    assert "surface dust #3 size 6" in cmds
    assert "volume zone #3 nearAtoms #1 range 2.0" in cmds


def test_mesh_image_and_second_map():
    t = sm.FigureStyleTemplate(name="t", map_show=True, map_style="mesh", map_level_mode="level", map_level=0.1,
                               map2_target="#2", map2_level_mode="rms", map2_level=2)
    c = t.to_cxc()
    assert any(x.startswith("volume #1 show style mesh level 0.1") and "squareMesh true" in x for x in c)
    assert any(x.startswith("volume #2 show style mesh rmsLevel 2") and "brightness" not in x for x in c)
    img = sm.FigureStyleTemplate(name="t", map_show=True, map_style="image")
    cmd = next(x for x in img.to_cxc() if x.startswith("volume"))
    assert "Level" not in cmd and " level " not in cmd


def test_old_json_loads_and_gets_new_builtins(tmp_path, monkeypatch):
    old = dataclasses.asdict(sm.FigureStyleTemplate(name="mine"))
    for k in [k for k in old if k.startswith(("map_show", "map2_", "map_style", "map_level", "map_color", "map_transp",
                                               "map_bright", "map_square", "map_dust", "map_zone"))]:
        del old[k]
    p = tmp_path / "t.json"
    p.write_text(json.dumps([old]))
    monkeypatch.setattr(sm, "_template_path", lambda: p)
    names = [t.name for t in sm.load_templates()]
    assert names[0] == "mine" and "Mask overlay" in names and "Tomogram slice" in names
    assert [t.name for t in sm.load_templates()] == names           # second load adds nothing


def test_all_builtin_commands_are_wellformed():
    for t in sm.MAP_TEMPLATES:
        for c in t.to_cxc():
            assert "None" not in c and "{" not in c
