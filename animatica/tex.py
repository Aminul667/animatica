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


_SVG = "http://www.w3.org/2000/svg"
_XLINK = "http://www.w3.org/1999/xlink"
_IMPORTS = [0]


def _wrap(el, transform):
    """el inside a new <g transform=...> (returns the outer group)."""
    import xml.etree.ElementTree as ET
    g = ET.Element(f"{{{_SVG}}}g", {"transform": transform})
    g.append(el)
    return g


def _unique_svg(svg):
    """A copy of svg where every drawn symbol is its own uniquely named <path> (the <use>
    references expanded), with its colour noted. Blender's importer drops colours and names
    objects after the referenced glyph, so this is how colours are matched to objects.
    Returns (path, {object name: fill or None})."""
    import xml.etree.ElementTree as ET
    ET.register_namespace("", _SVG)
    ET.register_namespace("xlink", _XLINK)
    tree = ET.parse(svg)
    root = tree.getroot()
    defs = {el.get("id"): el for el in root.iter() if el.get("id")}
    _IMPORTS[0] += 1
    prefix = f"atx{_IMPORTS[0]}_"
    fills, count = {}, [0]

    def walk(el, fill):
        f = el.get("fill", fill)
        style = el.get("style", "")
        if "fill:" in style:
            f = style.split("fill:")[1].split(";")[0].strip()
        for i, c in enumerate(list(el)):
            tag = c.tag.split("}")[-1]
            if tag == "defs":
                continue
            if tag == "use":
                ref = (c.get(f"{{{_XLINK}}}href") or c.get("href") or "").lstrip("#")
                cf = c.get("fill", f)
                name = f"{prefix}{count[0]:04d}"
                count[0] += 1
                outer = ET.Element(f"{{{_SVG}}}g",
                                   {"transform": f"translate({c.get('x', '0')},{c.get('y', '0')})"})
                if c.get("transform"):
                    outer = _wrap(outer, c.get("transform"))
                leaf = outer
                while leaf.find(f"{{{_SVG}}}g") is not None:
                    leaf = leaf.find(f"{{{_SVG}}}g")
                src = defs.get(ref)
                hops = 0
                while src is not None and src.tag.split("}")[-1] == "use" and hops < 8:
                    tr = src.get("transform", "")                 # <use transform x y>: T, then x, y
                    if float(src.get("x", 0) or 0) or float(src.get("y", 0) or 0):
                        tr += f" translate({src.get('x', '0')},{src.get('y', '0')})"
                    inner = ET.SubElement(leaf, f"{{{_SVG}}}g", {"transform": tr.strip() or "translate(0,0)"})
                    leaf = inner
                    src = defs.get((src.get(f"{{{_XLINK}}}href") or src.get("href") or "").lstrip("#"))
                    hops += 1
                if src is None or not src.get("d"):
                    continue
                path = ET.SubElement(leaf, f"{{{_SVG}}}path", {"d": src.get("d"), "id": name})
                if cf:
                    path.set("fill", cf)
                el.remove(c)
                el.insert(i, outer)
                fills[name] = cf
            elif tag in ("rect", "path"):
                name = f"{prefix}{count[0]:04d}"
                count[0] += 1
                c.set("id", name)
                fills[name] = c.get("fill", f)
            else:
                walk(c, f)

    walk(root, None)
    out = os.path.join(CACHE, prefix + os.path.basename(svg))
    tree.write(out, xml_declaration=True, encoding="utf-8")
    return out, fills


def _import_glyphs(svg):
    before, cols = set(bpy.data.objects), set(bpy.data.collections)
    svg, fills = _unique_svg(svg)
    try:
        bpy.ops.import_curve.svg(filepath=svg)
    finally:
        os.remove(svg)
    new = [o for o in bpy.data.objects if o not in before and o.type == "CURVE"]
    for col in set(bpy.data.collections) - cols:          # move out of the importer's collection
        for o in list(col.objects):
            col.objects.unlink(o)
            if o.name not in bpy.context.scene.collection.objects:
                bpy.context.scene.collection.objects.link(o)
        bpy.data.collections.remove(col)
    bpy.context.view_layer.update()
    for o in new:
        f = fills.get(o.name.split(".")[0])
        if f and f.lower() not in ("#000", "#000000", "black", "none"):
            o["fill"] = f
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
        self.math = math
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
            m = make(f"Tex.{i}", g.get("fill") or color or theme.text, look=theme.look, glow=theme.text_glow)
            if hasattr(m, "surface_render_method"):
                m.surface_render_method = "BLENDED"        # smooth fades, not grainy half-alpha
            self._add(g, m)
            self.glyphs.append(g)
            self.glyph_mats.append(m)
        self.root.scale = (s, s, s)
        self.root.rotation_euler = ORIENT[orient]
        self.width, self.height = (hi.x - lo.x) * s, (hi.y - lo.y) * s

    # ------------------------------------------------------------ picking a term
    def part(self, latex=None, occurrence=0, glyphs=None):
        """A term of this expression, to mark (Box, Underline, Note) or Indicate.
            eq.part("x^2")                 # the symbols of x^2 in eq
            eq.part("x", occurrence=1)     # the second x
            eq.part(glyphs=range(3, 6))    # symbols 3 to 5, counted left to right
        The term is compiled on its own and found in the expression by the shapes of its symbols."""
        if glyphs is not None:
            return Part(self, [self.glyphs[i] for i in glyphs])
        if latex is None:
            return Part(self, list(self.glyphs))
        # compiled in this Tex's own mode first (text digits differ from maths digits), then the other
        own = getattr(self, "math", True)
        for math in (own, not own):
            sub = _import_glyphs(svg_for(latex, math, self.theme.tex_preamble))
            want = [_signature(g) for g in sub]
            for g in sub:
                data = g.data
                bpy.data.objects.remove(g, do_unlink=True)
                bpy.data.curves.remove(data)
            n = len(want)
            for loose in (False, True):        # exact shapes first; then ignore the width/height ratio
                same = (lambda a, b: a[:2] == b[:2]) if loose else (lambda a, b: a == b)
                hits = [i for i in range(len(self.signatures) - n + 1)
                        if all(same(self.signatures[i + k], want[k]) for k in range(n))]
                if hits:
                    if occurrence >= len(hits):
                        raise ValueError(f"{latex!r} appears {len(hits)} time(s) in {self.latex!r}; "
                                         f"occurrence={occurrence} is too many")
                    i = hits[occurrence]
                    return Part(self, self.glyphs[i:i + n])
        raise ValueError(f"{latex!r} was not found in {self.latex!r}")


class Part:
    """Some symbols of a Tex (see Tex.part). Marks attach to the Tex, so they follow it."""

    def __init__(self, tex, glyphs):
        self.tex, self.glyphs = tex, glyphs
        self.glyph_mats = [tex.glyph_mats[tex.glyphs.index(g)] for g in glyphs]

    def frame(self):
        """World-space (centre, right, up, half width, half height) of the symbols' ink, measured
        in the Tex's own plane: right and up are its unit directions."""
        from .scene import _world
        w = _world(self.tex.root)
        right = (w.to_3x3() @ Vector((1, 0, 0))).normalized()
        up = (w.to_3x3() @ Vector((0, 1, 0))).normalized()
        pts = []
        for g in self.glyphs:
            m = _world(g)
            for sp in g.data.splines:
                pts += [m @ p.co for p in sp.bezier_points] + [m @ Vector(p.co[:3]) for p in sp.points]
        xs, ys = [p.dot(right) for p in pts], [p.dot(up) for p in pts]
        o = w.to_translation()
        depth = o - right * o.dot(right) - up * o.dot(up)          # the plane's offset
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        centre = depth + right * cx + up * cy
        return centre, right, up, (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
