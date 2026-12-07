"""LaTeX equations: latex + dvisvgm (MiKTeX / TeX Live) -> SVG -> Blender curve glyphs.
Compiled SVGs are cached on disk, so repeated expressions cost nothing."""
import hashlib
import os
import shutil
import subprocess
import tempfile

import bpy
from mathutils import Matrix, Vector

from .materials import make
from .mob import Mob
from .theme import DEFAULT

CACHE = os.path.join(tempfile.gettempdir(), "animatica_tex")
PREAMBLE = "\\documentclass[preview]{standalone}\n\\usepackage{amsmath,amssymb,amsfonts}\n"
ORIENT = {"screen": (1.5707963, 0, 0), "flat": (0, 0, 0)}  # screen = upright in XZ, facing -Y


def _run(args):
    # stdin must be given explicitly: tools launched from Blender's background mode
    # otherwise fail on Windows ("API error 87")
    return subprocess.run(args, capture_output=True, text=True, timeout=120,
                          stdin=subprocess.DEVNULL, cwd=CACHE)


def _tool(name):
    p = shutil.which(name)
    if not p:
        raise RuntimeError(f"'{name}' not found: install MiKTeX or TeX Live.")
    return p


def svg_for(latex, math=True, preamble=""):
    os.makedirs(CACHE, exist_ok=True)
    body = f"$\\displaystyle {latex}$" if math else latex
    doc = PREAMBLE + preamble + "\n\\begin{document}\n" + body + "\n\\end{document}\n"
    h = hashlib.md5(doc.encode("utf-8")).hexdigest()[:16]
    svg = os.path.join(CACHE, h + ".svg")
    if os.path.exists(svg):
        return svg
    with open(os.path.join(CACHE, h + ".tex"), "w", encoding="utf-8") as fh:
        fh.write(doc)
    r = _run([_tool("latex"), "-interaction=nonstopmode", "-halt-on-error", h + ".tex"])
    if r.returncode != 0:
        errs = [ln for ln in r.stdout.splitlines() if ln.startswith("!")]
        raise RuntimeError(f"LaTeX error in {latex!r}: {' '.join(errs) or r.stdout[-300:]}")
    r = _run([_tool("dvisvgm"), "--no-fonts", "--verbosity=0", "-o", h + ".svg", h + ".dvi"])
    if not os.path.exists(svg):
        raise RuntimeError(f"dvisvgm failed for {latex!r}: {r.stderr[-300:]}")
    return svg


def _import_glyphs(svg):
    before, cols = set(bpy.data.objects), set(bpy.data.collections)
    bpy.ops.import_curve.svg(filepath=svg)
    new = [o for o in bpy.data.objects if o not in before and o.type == "CURVE"]
    for col in set(bpy.data.collections) - cols:          # move out of the importer's collection
        for o in list(col.objects):
            col.objects.unlink(o)
            if o.name not in bpy.context.scene.collection.objects:
                bpy.context.scene.collection.objects.link(o)
        bpy.data.collections.remove(col)
    bpy.context.view_layer.update()
    new.sort(key=lambda o: min((o.matrix_world @ Vector(c)).x for c in o.bound_box))
    return new


def _center_origin(g):
    """Put a glyph's origin at its own centre (so it can be moved and scaled as one symbol)."""
    if g.data.users > 1:
        g.data = g.data.copy()
    c = sum((Vector(v) for v in g.bound_box), Vector()) / 8
    g.data.transform(Matrix.Translation(-c))
    g.location += g.matrix_basis.to_3x3() @ c


def _signature(g):
    """What a glyph looks like (ignoring position and size), to recognise the same symbol."""
    pts = sum(len(sp.bezier_points) + len(sp.points) for sp in g.data.splines)
    d = g.dimensions
    return (len(g.data.splines), pts, round(d.x / max(d.y, 1e-9), 1))


def _extent(glyphs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for g in glyphs:
        for c in g.bound_box:
            w = g.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    return lo, hi


_LINE = {}


def _line_height(preamble):
    """Height of a full text line (capital top to descender bottom) in SVG units, so that labels
    like x and y come out the same size instead of each being stretched to `height`."""
    if preamble not in _LINE:
        glyphs = _import_glyphs(svg_for(r"\mathrm{A}y", True, preamble))
        lo, hi = _extent(glyphs)
        _LINE[preamble] = hi.y - lo.y
        for g in glyphs:
            data = g.data
            bpy.data.objects.remove(g, do_unlink=True)
            bpy.data.curves.remove(data)
    return _LINE[preamble]


class Tex(Mob):
    """A LaTeX expression.
    height: the font size in world units: the height of a full line of text (capital to descender),
    so every Tex with the same height has the same letter size (x, y and z match; morphing one
    equation into another keeps the symbols' size). size_by="ink": instead, the drawn expression
    itself is exactly `height` tall.
    orient: 'screen' (upright, facing -Y, the default camera direction) or 'flat'."""

    def __init__(self, latex, height=0.5, color=None, theme=DEFAULT, orient="screen", math=True, depth=0.0,
                 size_by="line"):
        super().__init__("Tex")
        self.latex = latex
        self.theme = theme
        glyphs = _import_glyphs(svg_for(latex, math, theme.tex_preamble))
        lo, hi = _extent(glyphs)
        height *= theme.tex_scale
        ref = _line_height(theme.tex_preamble) if size_by == "line" else hi.y - lo.y
        s = height / max(ref, 1e-9)
        mid = (lo + hi) / 2
        self.glyphs, self.glyph_mats = [], []
        self.signatures = [_signature(g) for g in glyphs]       # measured while still evaluated
        self.dims = [(g.dimensions.x, g.dimensions.y) for g in glyphs]   # symbol sizes, local units
        self.line = _line_height(theme.tex_preamble)            # font size (line height), local units
        for i, g in enumerate(glyphs):
            g.location -= mid
            _center_origin(g)
            g.data.fill_mode = "BOTH"
            g.data.extrude = depth / s if depth else 0.0
            m = make(f"Tex.{i}", color or theme.text, look=theme.look, glow=theme.text_glow)
            self._add(g, m)
            self.glyphs.append(g)
            self.glyph_mats.append(m)
        self.root.scale = (s, s, s)
        self.root.rotation_euler = ORIENT[orient]
        self.width, self.height = (hi.x - lo.x) * s, (hi.y - lo.y) * s
