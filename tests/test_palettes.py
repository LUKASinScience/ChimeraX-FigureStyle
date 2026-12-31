"""Named palettes expand to hex stops; unknown names pass through to ChimeraX unchanged."""
import importlib.util
import pathlib

spec = importlib.util.spec_from_file_location(
    "style_model", pathlib.Path(__file__).parent.parent / "src" / "style_model.py")
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)


def test_named_palette_expands_in_commands():
    t = sm.FigureStyleTemplate(name="t", color_mode="bfactor", bfactor_palette="viridis")
    cmd = next(c for c in t.to_cxc() if c.startswith("color bfactor"))
    assert "palette #440154:" in cmd and cmd.count("#") == 9
    t = sm.FigureStyleTemplate(name="t", color_mode="chain", color_palette="cividis")
    assert f"rainbow palette {sm.NAMED_PALETTES['cividis']}" in t.to_cxc()


def test_other_palettes_untouched():
    t = sm.FigureStyleTemplate(name="t", color_mode="bfactor", bfactor_palette="blue:white:red")
    assert any("palette blue:white:red " in c for c in t.to_cxc())
    assert sm.resolve_palette("pastel2-4") == "pastel2-4"


def test_map_sample_command():
    t = sm.FigureStyleTemplate(name="t", map_color_mode="sample", map_target="#1", map_sample="#2",
                               map_palette="cividis", map_range="2,8", map_key=False)
    cmd = next(c for c in t.to_cxc() if c.startswith("color sample"))
    assert cmd == f"color sample #1 map #2 palette {sm.NAMED_PALETTES['cividis']} range 2,8 key false"
    assert not any(c.startswith("color sample") for c in sm.FigureStyleTemplate(name="x").to_cxc())
    assert any(t.name == "Cryo-EM Local Resolution" for t in sm.DEFAULT_TEMPLATES)


def test_run_commands_continues_after_a_failing_command(monkeypatch):
    import sys, types
    ran, warned = [], []
    def fake_run(session, cmd):
        ran.append(cmd)
        if cmd == "bad":
            raise RuntimeError("no such model")
    mod = types.ModuleType("chimerax.core.commands"); mod.run = fake_run
    monkeypatch.setitem(sys.modules, "chimerax", types.ModuleType("chimerax"))
    monkeypatch.setitem(sys.modules, "chimerax.core", types.ModuleType("chimerax.core"))
    monkeypatch.setitem(sys.modules, "chimerax.core.commands", mod)
    session = types.SimpleNamespace(logger=types.SimpleNamespace(warning=warned.append))
    assert sm.run_commands(session, ["a", "bad", "c"]) == ["bad"]
    assert ran == ["a", "bad", "c"] and len(warned) == 1 and "no such model" in warned[0]
