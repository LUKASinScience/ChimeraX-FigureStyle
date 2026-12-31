"""`figurestyle movie`: parse the step list and turn it into a flat list of recording operations.
Pure Python (no ChimeraX, no OpenGL), so it is unit-tested; commands.py only executes the operations.

A step is `template | view | frames | pause`, steps are separated by ';'. Empty template = keep the style, empty view = keep the
camera, empty frames/pause = the command's defaults. `frames` is the length of the camera move *to* this step, `pause` the
frames held once it is reached; for the first step `frames` is ignored (it is the starting point).

Operations (executed in order, "wait" is what records frames):
  ("template", name)   apply the FigureStyle template
  ("view", name, n)    start the named view; n = 0 jumps, n > 0 interpolates over n frames
  ("wait", n)          let n frames be drawn (and recorded)
  ("crossfade", n)     `movie crossfade n`: the next recorded frame is dissolved into from the last one over n frames
"""
from dataclasses import dataclass

BLENDS = ("dissolve", "cut")


@dataclass
class Step:
    template: str = ""
    view: str = ""
    frames: int = None
    pause: int = None


def _count(text, what, n):
    try:
        value = int(text)
    except ValueError:
        raise ValueError("step %d: %s must be a whole number, got '%s'" % (n, what, text))
    if value < 0:
        raise ValueError("step %d: %s must not be negative" % (n, what))
    return value


def parse_steps(text):
    """'Tmpl | view | 60 | 10; Tmpl2 | view2' -> [Step, ...]. Raises ValueError with a readable message."""
    steps = []
    for n, chunk in enumerate((c.strip() for c in text.split(";")), 1):
        if not chunk:
            continue
        parts = [p.strip() for p in chunk.split("|")]
        if len(parts) > 4:
            raise ValueError("step %d: at most 4 fields (template | view | frames | pause), got %d" % (n, len(parts)))
        parts += [""] * (4 - len(parts))
        template, view, frames, pause = parts
        if template == "-":
            template = ""
        steps.append(Step(template, view, _count(frames, "frames", n) if frames else None,
                          _count(pause, "pause", n) if pause else None))
    if not steps:
        raise ValueError("no steps given (format: 'template | view | frames | pause; ...')")
    for n, s in enumerate(steps, 1):
        if not s.template and not s.view and s.pause is None and n > 1:
            raise ValueError("step %d: empty (needs a template, a view or a pause)" % n)
    return steps


def check_names(steps, templates, views):
    """Error messages for unknown template or view names (empty list = fine)."""
    errors = []
    for n, s in enumerate(steps, 1):
        if s.template and s.template not in templates:
            errors.append("step %d: no FigureStyle template named '%s'" % (n, s.template))
        if s.view and s.view not in views:
            errors.append("step %d: no named view '%s' (save one with 'view name %s')" % (n, s.view, s.view))
    return errors


def check_size(size):
    """None or (width, height) in pixels; raises ValueError for sizes ChimeraX cannot make a window of."""
    if size is not None and (len(size) != 2 or min(size) < 16 or max(size) > 8192):
        raise ValueError("size must be 'width height' in pixels, 16 to 8192 each")


def plan(steps, frames=60, pause=0, blend="dissolve", fade=15):
    """Operations for the whole film. `frames`/`pause` are the defaults for steps that give none; `fade` is the dissolve length."""
    if blend not in BLENDS:
        raise ValueError("blend must be one of %s" % ", ".join(BLENDS))
    ops = []
    for n, s in enumerate(steps):
        move = (frames if s.frames is None else s.frames) if (n and s.view) else 0
        hold = pause if s.pause is None else s.pause
        recorded = 0
        if n == 0:
            if s.template:
                ops.append(("template", s.template))
            if s.view:
                ops.append(("view", s.view, 0))
        elif s.template and blend == "dissolve" and fade > 0:
            ops += [("crossfade", fade), ("template", s.template), ("wait", 1)]   # camera stays while the style dissolves
            recorded += fade + 1
        if n and s.view:
            if s.template and (blend == "cut" or fade <= 0) and move > 0:
                half = move // 2                                                   # hard style cut halfway through the move
                ops += [("view", s.view, move), ("wait", half), ("template", s.template), ("wait", move - half)]
            else:
                if s.template and (blend == "cut" or fade <= 0):
                    ops.append(("template", s.template))
                ops += [("view", s.view, move), ("wait", move)] if move else [("view", s.view, 0)]
            recorded += move
        elif n and s.template and (blend == "cut" or fade <= 0):
            ops.append(("template", s.template))
        if recorded + hold == 0:
            hold = 1                                                               # every step shows at least one frame
        if hold:
            ops.append(("wait", hold))
    return ops


def frame_count(ops):
    """Frames the film will have (crossfade frames are counted by the wait that ends them)."""
    total, fade = 0, 0
    for op in ops:
        if op[0] == "crossfade":
            fade = op[1]
        elif op[0] == "wait":
            total += op[1] + (fade if fade else 0)
            fade = 0
    return total
