"""Animations: each writes keyframes between two frames when the scene plays it.
New ones get added here when a video needs them."""
import math
import bpy
from mathutils import Matrix, Vector

from .keys import key, value_at


class Animation:
    def __init__(self, mob, duration=None, ease="smooth"):
        self.mob = mob
        self.duration = duration      # seconds; None = use the play() duration
        self.ease = ease

    def apply(self, scene, f0, f1):
        raise NotImplementedError


class Create(Animation):
    """Draw the mob in its natural way (axes grow, others fade in)."""

    def apply(self, scene, f0, f1):
        self.mob.create(f0, f1, self.ease)


class FadeIn(Animation):
    def __init__(self, mob, shift=None, **kw):
        super().__init__(mob, **kw)
        self.offset = Vector(shift) if shift else None

    def apply(self, scene, f0, f1):
        m = self.mob
        m._visible(f0, True)
        m._fade(f0, 0.0)
        m._fade(f1, m.opacity, ease=self.ease)
        if self.offset is not None:
            end = m.root.location.copy()
            key(m.root, "location", f0, end - self.offset, self.ease)
            key(m.root, "location", f1, end, self.ease)


class FadeOut(Animation):
    def __init__(self, mob, shift=None, **kw):
        super().__init__(mob, **kw)
        self.offset = Vector(shift) if shift else None

    def apply(self, scene, f0, f1):
        m = self.mob
        m._fade(f0, m.alpha_now())
        m._fade(f1, 0.0, ease=self.ease)
        m._visible(f1 + 1, False)
        if self.offset is not None:
            start = m.root.location.copy()
            key(m.root, "location", f0, start, self.ease)
            key(m.root, "location", f1, start + self.offset, self.ease)
            m.root.location = start


class FadeTo(Animation):
    """Fade a visible mob to an opacity and keep it there (0.25 = dimmed, 1 = back to full), to
    draw the eye away from it and back without removing it.
        self.play(FadeTo(v, 0.25))     ...     self.play(FadeTo(v, 1))"""

    def __init__(self, mob, opacity, **kw):
        super().__init__(mob, **kw)
        self.value = opacity

    def apply(self, scene, f0, f1):
        m = self.mob
        m._fade(f0, m.alpha_now())
        m._fade(f1, self.value, ease=self.ease)


class Refine(Animation):
    """Split Riemann rectangles a into b (e.g. n = 2 -> 4): b appears exactly where a was, then
    every top settles to its own height. Afterwards b is the one on screen.
        r4 = ax.riemann(f, 0, 1, n=4)
        self.play(Refine(r2, r4), duration=1.5)"""

    def __init__(self, a, b, **kw):
        super().__init__(a, **kw)
        self.target = b

    def apply(self, scene, f0, f1):
        from .regions import refine
        refine(scene, self.mob, self.target, f0, f1, self.ease)


class MoveCamera(Animation):
    """Move the scene camera to new angles / distance / target, along an arc around the target.
        self.play(MoveCamera(theta=30, phi=50), duration=3)
        self.play(MoveCamera(frame=[ax]), duration=2)       # re-frame onto mobs (from the end angles)
    Anything not given stays as it is."""

    def __init__(self, theta=None, phi=None, distance=None, target=None, lens=None, width=None,
                 frame=None, margin=0.08, **kw):
        super().__init__(None, **kw)
        self.change = dict(theta=theta, phi=phi, distance=distance, target=target, lens=lens, width=width)
        self.frame_mobs, self.margin = frame, margin

    def _by(self):
        return {}

    def apply(self, scene, f0, f1):
        cam = scene.camera
        to = {k: v for k, v in self.change.items() if v is not None}
        by = self._by()
        if self.frame_mobs:
            st = cam.state_at(f1)                         # where the camera will be, with these changes
            st.update({k: (tuple(v) if k == "target" else float(v)) for k, v in to.items()})
            for k, v in by.items():
                st[k] += v
            to.update(cam.fit(self.frame_mobs, st, self.margin))
        cam.move(f0, f1, self.ease, to=to, by=by)


class OrbitCamera(MoveCamera):
    """Turn the camera around its target by `degrees` (positive = counter-clockwise seen from above).
    Orbits add to whatever else the camera is doing, so a slow background spin can run under
    other camera moves.
        self.play(OrbitCamera(90), duration=4)
        self.play(OrbitCamera(360, ease="linear"), duration=20, background=True)   # slow ambient spin"""

    def __init__(self, degrees=90, phi=None, **kw):
        super().__init__(phi=phi, **kw)
        self.degrees = degrees

    def _by(self):
        return {"theta": self.degrees}


# ---------------------------------------------------------------- equations
def _emission(mat):
    return mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


class LightUp(Animation):
    """Show a Tex symbol by symbol, left to right, each lighting up (a brief glow flash) as it
    fades in and settles from slightly below into place.
        self.play(LightUp(eq), duration=2)
    flash: how much brighter a symbol glows as it appears; rise: how far it settles (x its height)."""

    def __init__(self, tex, flash=3.0, rise=0.25, **kw):
        super().__init__(tex, **kw)
        self.flash, self.rise = flash, rise

    def apply(self, scene, f0, f1):
        from .materials import alpha_socket
        tex = self.mob
        n = len(tex.glyphs)
        span = f1 - f0
        w = max(3, round(span * 0.35)) if n > 1 else span          # each symbol's own little animation
        up = Vector((0, 1, 0))                                     # glyph space: +Y is up
        h_local = tex.height / max(tex.root.scale[1], 1e-9)
        for i, (g, m) in enumerate(zip(tex.glyphs, tex.glyph_mats)):
            s = f0 + (round((span - w) * i / (n - 1)) if n > 1 else 0)
            e = s + w
            tex._visible(s, True, [g])
            a = alpha_socket(m)
            key(a, "default_value", s, 0.0, "smooth")
            key(a, "default_value", s + max(1, round(w * 0.6)), 1.0, "smooth")
            em = _emission(m)
            base = em.default_value
            key(em, "default_value", s, base, "smooth")
            key(em, "default_value", s + max(1, round(w * 0.3)), base * self.flash, "smooth")
            key(em, "default_value", e, base, "smooth")
            home = g.location.copy()
            key(g, "location", s, home - up * h_local * self.rise, "smooth")
            key(g, "location", e, home, "smooth")
            g.location = home
        tex._alpha = 1.0


def _in_root(obj, root, frame):
    """obj's transform in root's own space at frame, from the keyed values (None if root is not
    an ancestor of obj)."""
    m = Matrix.Identity(4)
    o = obj
    while o is not None and o != root:
        basis = Matrix.LocRotScale(Vector(value_at(o, "location", frame)),
                                   o.rotation_euler.__class__(value_at(o, "rotation_euler", frame)),
                                   Vector(value_at(o, "scale", frame)))
        m = o.matrix_parent_inverse @ basis @ m
        o = o.parent
    return m if o == root else None


class Indicate(Animation):
    """Draw the eye to a term: it swells a little and flashes in the highlight colour, then settles.
        self.play(Indicate(eq.part("?")), duration=1)
    Works on a Tex, a part of one (Tex.part), or any mob (which then just swells, about its own centre).
    scale: how much it grows; color: the flash colour (default: the theme's highlight)."""

    def __init__(self, target, scale=1.2, color=None, **kw):
        super().__init__(target, **kw)
        self.k, self.color = scale, color

    def apply(self, scene, f0, f1):
        from .theme import DEFAULT, rgba
        t = self.mob
        peak = f0 + max(1, round((f1 - f0) * 0.4))
        glyphs = getattr(t, "glyphs", None)
        if not glyphs:                                       # any mob: swell the whole thing about its centre
            r = t.root
            s = value_at(r, "scale", f0)
            loc = value_at(r, "location", f0)
            # the centre of its parts, in the root's own space: a mob built in world coordinates (an
            # Arrow, a Line) has its root at the world origin, and scaling about that throws it off.
            # Built from the keyed transforms at f0, not matrix_world: Blender leaves that stale for
            # an object hidden at the current frame (a Dot just popped in), which threw the dot off
            pts = []
            for p in t.parts:
                m = _in_root(p, r, f0)
                if m is not None and getattr(p, "bound_box", None):
                    pts += [m @ Vector(c) for c in p.bound_box]
            centre = (Vector(map(min, *pts)) + Vector(map(max, *pts))) / 2 if pts else Vector()
            # where the root goes at the peak so the centre stays put: loc + R·S·c = loc' + R·(kS)·c
            rs = r.rotation_euler.to_matrix() @ Matrix.Diagonal(s)
            grown = loc - (self.k - 1) * (rs @ centre)
            key(r, "scale", f0, s, "smooth")
            key(r, "scale", peak, s * self.k, "smooth")
            key(r, "scale", f1, s, "smooth")
            key(r, "location", f0, loc, "smooth")
            key(r, "location", peak, grown, "smooth")
            key(r, "location", f1, loc, "smooth")
            r.scale, r.location = s, loc
            return
        theme = getattr(getattr(t, "tex", t), "theme", DEFAULT)
        flash = rgba(self.color or theme.highlight_color)
        locs = [value_at(g, "location", f0) for g in glyphs]
        lo = Vector(map(min, *locs)) if len(locs) > 1 else locs[0]
        hi = Vector(map(max, *locs)) if len(locs) > 1 else locs[0]
        c = (lo + hi) / 2                                    # grow about the term's centre
        for g, m, home in zip(glyphs, t.glyph_mats, locs):
            s = value_at(g, "scale", f0)
            key(g, "location", f0, home, "smooth")
            key(g, "location", peak, c + (home - c) * self.k, "smooth")
            key(g, "location", f1, home, "smooth")
            key(g, "scale", f0, s, "smooth")
            key(g, "scale", peak, s * self.k, "smooth")
            key(g, "scale", f1, s, "smooth")
            g.location, g.scale = home, s
            b = m.node_tree.nodes["Principled BSDF"]
            em = b.inputs["Emission Color" if "Emission Color" in b.inputs else "Emission"]
            base = tuple(em.default_value)
            key(em, "default_value", f0, base, "smooth")
            key(em, "default_value", peak, flash, "smooth")
            key(em, "default_value", f1, base, "smooth")
            em.default_value = base


class Count(Animation):
    """Run a Number to a new value: it counts there, eased like every other motion, so a dot
    moved over the same time (MoveTo) stays in step with the reading.
        self.play(Count(n, 1 / 3), duration=3)"""

    def __init__(self, number, to, **kw):
        super().__init__(number, **kw)
        self.to = to

    def apply(self, scene, f0, f1):
        from .scene import _progress
        n = self.mob
        a = n.value
        for f in range(f0, f1 + 1):
            p = _progress(f0, f1, self.ease, f)
            n.set(f, self.to if f == f1 else a + (self.to - a) * p)


class MorphTo(Animation):
    """Reshape a graph made with ax.plot(f, morph=True) into y = fn(x): every point keeps its x and
    moves to its new height, eased like Count, so sliders counted over the same time stay in step.
        g = ax.plot(lambda x: x**3 - 3*x, morph=True)
        self.play(MorphTo(g, lambda x: -x**3 + x), Count(a, -1), duration=2)"""

    def __init__(self, graph, fn, **kw):
        super().__init__(graph, **kw)
        self.fn = fn

    def apply(self, scene, f0, f1):
        self.mob.morph(self.fn, f0, f1, self.ease)


class MoveTo(Animation):
    """Move a mob so its position becomes point (world coordinates), e.g. a dot along a number line:
        self.play(MoveTo(dot, line.n2p(2.5)), Count(n, 2.5), duration=2)"""

    def __init__(self, mob, point, **kw):
        super().__init__(mob, **kw)
        self.point = Vector(point)

    def apply(self, scene, f0, f1):
        from .scene import _world
        r = self.mob.root
        parent = (_world(r.parent) @ r.matrix_parent_inverse) if r.parent else None
        local = parent.inverted() @ self.point if parent is not None else self.point
        key(r, "location", f0, value_at(r, "location", f0), self.ease)
        key(r, "location", f1, local, self.ease)


class Tug(Animation):
    """Pull at a mob that is fixed in place: it strains toward `toward` a little, springs back,
    wobbles and settles where it was (a point anchored to its coordinates).
        self.play(Tug(point, toward=(0.3, 0, 0.2)), duration=1.2)
    toward: the pull, in world units (default: a little up and right); pulls: how many times."""

    def __init__(self, mob, toward=(0.25, 0, 0.15), pulls=2, **kw):
        super().__init__(mob, **kw)
        self.toward = Vector(toward)
        self.pulls = pulls

    def apply(self, scene, f0, f1):
        r = self.mob.root
        home = value_at(r, "location", f0)
        key(r, "location", f0, home, "smooth")
        span = (f1 - f0) / self.pulls
        for i in range(self.pulls):
            s = f0 + span * i
            give = 1.0 / (i + 1)                              # each pull gives a little less
            key(r, "location", round(s + span * 0.4), home + self.toward * give, "smooth")
            key(r, "location", round(s + span * 0.7), home - self.toward * (0.15 * give), "smooth")
            key(r, "location", round(s + span), home, "smooth")
        r.location = home


class Walk(Animation):
    """Move a mob along a Path at an even pace (its position is the mob's root), drawing the path in step
    behind it. bob: a little up-and-down per step (world units), for a walking figure; step: stride length.
        self.play(Walk(person, route, bob=0.03), duration=5)"""

    def __init__(self, mob, path, draw=True, bob=0.0, step=0.35, **kw):
        super().__init__(mob, **kw)
        self.path, self.draw, self.bob, self.step = path, draw, bob, step

    def apply(self, scene, f0, f1):
        from .scene import _progress
        m, path = self.mob, self.path
        if self.draw:
            path._visible(f0, True, [o for o in path.parts if o.type == "CURVE"])
            path._alpha = 1.0
        pieces = getattr(m, "pieces", []) if self.bob else []
        base = [p.location.z for p in pieces]
        for f in range(f0, f1 + 1):
            p = _progress(f0, f1, self.ease, f)
            q = path.at(p)
            key(m.root, "location", f, (q.x, m.root.location.y, q.z), "linear")
            if self.draw:
                key(path.curve, "bevel_factor_end", f, p, "linear")
            if pieces:
                lift = self.bob * abs(math.sin(math.pi * p * path.length / self.step))
                for ob, z in zip(pieces, base):
                    key(ob, "location", f, (ob.location.x, ob.location.y, z + lift), "linear")
        for ob, z in zip(pieces, base):
            ob.location.z = z


class Track(Animation):
    """Keep a LiveArrow running from a to b every frame; a and b are points or mobs (their position).
    readout: a Coords (column=True suits a vector) that rides beside the arrow's middle and shows its
    components, b - a, in units of `unit` world units (e.g. a grid's step); side: how far beside."""

    def __init__(self, arrow, a, b, readout=None, unit=1.0, side=0.55, **kw):
        super().__init__(arrow, **kw)
        self.a, self.b = a, b
        self.readout, self.unit, self.side = readout, unit, side

    def apply(self, scene, f0, f1):
        def where(x, f):
            return value_at(x.root, "location", f) if hasattr(x, "root") else Vector(x)

        arrow, r = self.mob, self.readout
        arrow._visible(f0, True)
        flip = 1.0
        for f in range(f0, f1 + 1):
            a, b = where(self.a, f), where(self.b, f)
            arrow.set(f, a, b)
            if r is None:
                continue
            d = b - a
            r.x.set(f, d.x / self.unit)
            r.y.set(f, d.z / self.unit)
            L = math.hypot(d.x, d.z)
            if L > 1e-6:
                n = Vector((-d.z / L, 0, d.x / L))              # to the arrow's left...
                flip = 1.0 if n.z >= -0.2 else -1.0             # ...or right, so the label stays above-ish
                n *= flip
            else:
                n = Vector((0, 0, 1))
            c = (a + b) / 2 + n * (self.side + r.width / 2)
            key(r.root, "location", f, (c.x, r.root.location.y, c.z), "linear")


class HeadToTail(Animation):
    """Slide vector v so it starts where vector onto ends (adding vectors head to tail).
        self.play(HeadToTail(v, u), duration=1.2)
    Both should share a parent (e.g. both from ax.vector)."""

    def __init__(self, v, onto, **kw):
        super().__init__(v, **kw)
        self.onto = onto

    def apply(self, scene, f0, f1):
        v = self.mob
        offset = self.onto.end - v.start
        r = v.root
        here = value_at(r, "location", f0)
        key(r, "location", f0, here, self.ease)
        key(r, "location", f1, here + offset, self.ease)
        v.start, v.end = v.start + offset, v.end + offset


class Write(Animation):
    """Handwriting: a glowing pen traces each symbol's outline, then the symbol fills in while the
    bright outline fades away. Symbols follow each other left to right, overlapping.
        self.play(Write(eq), duration=2)
    lag: how far apart symbols start, as a fraction of each one's own time (smaller = more overlap);
    pen: outline brightness (x the text glow); width: outline thickness (x the text height)."""

    def __init__(self, tex, lag=0.25, pen=2.5, width=0.035, **kw):
        super().__init__(tex, **kw)
        self.lag, self.pen, self.width = lag, pen, width

    def apply(self, scene, f0, f1):
        from .materials import alpha_socket, make
        tex = self.mob
        n = len(tex.glyphs)
        span = f1 - f0
        w = span / (1 + self.lag * (n - 1)) if n else span          # each symbol's own time
        s_scale = max(tex.root.scale[0], 1e-12)
        depth = tex.height * self.width / 2 / s_scale               # outline radius in glyph units
        th = tex.theme
        for i, (g, m) in enumerate(zip(tex.glyphs, tex.glyph_mats)):
            s = f0 + round(i * self.lag * w)
            e = max(s + 3, round(s + w))
            traced = s + max(2, round((e - s) * 0.65))
            # the pen: a copy of the glyph drawn as an outline only
            pen = g.copy()
            pen.animation_data_clear()                  # a copy shares the glyph's keyframes otherwise
            pen.data = g.data.copy()
            pen.data.animation_data_clear()
            pen.data.dimensions = "3D"                  # bevel start/end (tracing) only works on 3D curves
            pen.data.fill_mode = "FULL"
            pen.data.extrude = 0.0
            pen.data.bevel_depth = depth / max(g.scale[0], 1e-12)
            pen.data.bevel_resolution = 1
            pen.data.bevel_factor_mapping_end = "SPLINE"
            pen.name = g.name + ".pen"
            bpy.context.scene.collection.objects.link(pen)
            bsdf = m.node_tree.nodes["Principled BSDF"]
            ek = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
            pm = make(pen.name, "#FFFFFF", look=th.look, glow=_emission(m).default_value * self.pen)
            pm.node_tree.nodes["Principled BSDF"].inputs[ek].default_value = bsdf.inputs[ek].default_value
            tex._add(pen, pm)
            tex._visible(s, True, [pen])
            key(pen.data, "bevel_factor_end", s, 0.0, "smooth")
            key(pen.data, "bevel_factor_end", traced, 1.0, "smooth")
            pa = alpha_socket(pm)
            key(pa, "default_value", traced, 1.0, "smooth")
            key(pa, "default_value", e, 0.0, "smooth")
            tex._visible(e + 1, False, [pen])
            # the symbol itself fills in under the pen
            fill_on = s + round((e - s) * 0.4)
            tex._visible(fill_on, True, [g])
            a = alpha_socket(m)
            key(a, "default_value", fill_on, 0.0, "smooth")
            key(a, "default_value", e, 1.0, "smooth")
        tex._alpha = 1.0


def _words(tex, pos, h):
    """Runs of symbols written touching each other (x^2, 2ab, b)^2): lists of glyph indices."""
    words, cur = [], []
    for i, p in enumerate(pos):
        if cur:
            j = cur[-1]
            gap = (p.x - tex.dims[i][0] / h / 2) - (pos[j].x + tex.dims[j][0] / h / 2)
            if gap > 0.12:
                words.append(cur)
                cur = []
        cur.append(i)
    return words + ([cur] if cur else [])


def _assign(ia, jb, cost):
    """Least-cost pairing between index lists ia and jb (exact when small, else closest first)."""
    import itertools
    k = min(len(ia), len(jb))
    if k == 0:
        return []
    if math.perm(max(len(ia), len(jb)), k) <= 50000:
        if len(ia) <= len(jb):
            options = (list(zip(ia, p)) for p in itertools.permutations(jb, k))
        else:
            options = (list(zip(p, jb)) for p in itertools.permutations(ia, k))
        return min(options, key=lambda ps: sum(cost(i, j) for i, j in ps))
    out, ua, ub = [], set(), set()
    for _, i, j in sorted((cost(i, j), i, j) for i in ia for j in jb):
        if i not in ua and j not in ub:
            out.append((i, j))
            ua.add(i)
            ub.add(j)
    return out


def _match(a, b, pos_a, pos_b):
    """Pairs (i, j) of the same symbol in Tex a and Tex b (pos_*: glyph positions / height).
    1. Whole words that appear in both (x^2, 2ab, +) pair up, nearest first.
    2. The remaining symbols pair within each kind with the least total travel; a symbol never
       changes size by more than 30% (an exponent 2 stays an exponent).
    So a + b = b + a -> b + a = a + b swaps the terms on each side, and x^2 + 2x -> 2x + x^2
    moves x^2 and 2x across as wholes."""
    ha, hb = a.line, b.line

    def kind(tex, h, i):
        return (tex.signatures[i], round(math.log(max(tex.dims[i][1] / h, 1e-6)) / math.log(1.3)))

    ka = [kind(a, ha, i) for i in range(len(a.glyphs))]
    kb = [kind(b, hb, j) for j in range(len(b.glyphs))]
    wa, wb = _words(a, pos_a, ha), _words(b, pos_b, hb)

    def centre(words, pos, w):
        return sum((pos[i] for i in words[w]), Vector()) / len(words[w])

    pairs, used_a, used_b = [], set(), set()
    groups = {}
    for w, idx in enumerate(wa):
        groups.setdefault(tuple(ka[i] for i in idx), ([], []))[0].append(w)
    for w, idx in enumerate(wb):
        key_ = tuple(kb[j] for j in idx)
        if key_ in groups:
            groups[key_][1].append(w)
    for ws_a, ws_b in groups.values():
        for x, y in _assign(ws_a, ws_b,
                            lambda x, y: (centre(wa, pos_a, x) - centre(wb, pos_b, y)).length ** 2):
            for i, j in zip(wa[x], wb[y]):
                pairs.append((i, j))
                used_a.add(i)
                used_b.add(j)

    kinds = {}
    for i, k in enumerate(ka):
        if i not in used_a:
            kinds.setdefault(k, ([], []))[0].append(i)
    for j, k in enumerate(kb):
        if j not in used_b and k in kinds:
            kinds[k][1].append(j)
    for ia, jb in kinds.values():
        pairs += _assign(ia, jb, lambda i, j: (pos_a[i] - pos_b[j]).length ** 2)
    return sorted(pairs)


class Transform(Animation):
    """Morph one Tex into another: symbols found in both glide (and resize) to their new places,
    the others fade out / in. Symbols that travel far go round each other along arcs (arc=False:
    straight lines). Afterwards `b` is the one on screen.
        eq2 = Tex(r"a^2 + 2ab + b^2").move_to(eq1.root.location)
        self.play(Transform(eq1, eq2), duration=1.5)"""

    def __init__(self, a, b, arc=True, **kw):
        super().__init__(a, **kw)
        self.target, self.arc = b, arc

    def apply(self, scene, f0, f1):
        from .materials import alpha_socket
        from .scene import _world
        a, b = self.mob, self.target
        mid = f0 + (f1 - f0) // 2
        a_inv = _world(a.root).inverted()
        b_root = _world(b.root)
        ratio = b.root.scale[0] / max(a.root.scale[0], 1e-12)
        h_local = a.height / max(a.root.scale[1], 1e-12)
        pos_a = [value_at(g, "location", f0) / a.line for g in a.glyphs]
        pos_b = [g.location / b.line for g in b.glyphs]
        pairs = _match(a, b, pos_a, pos_b)
        for i, j in pairs:
            ga, gb = a.glyphs[i], b.glyphs[j]
            start = value_at(ga, "location", f0)
            target = a_inv @ (b_root @ gb.location)
            key(ga, "location", f0, start, self.ease)
            dx = target.x - start.x
            if abs(dx) > h_local * 0.8 and self.arc:
                # long moves go round each other: rightwards over the top, leftwards underneath
                lift = min(abs(dx) * 0.25, h_local * 1.1) * (1 if dx > 0 else -1)
                key(ga, "location", (f0 + f1) // 2, (start + target) / 2 + Vector((0, lift, 0)), "smooth")
            key(ga, "location", f1, target, self.ease)
            key(ga, "scale", f0, value_at(ga, "scale", f0), self.ease)
            key(ga, "scale", f1, gb.scale * ratio, self.ease)
            a._visible(f1, False, [ga])
            b._visible(f1, True, [gb])
        gone = [k for k in range(len(a.glyphs)) if k not in {i for i, _ in pairs}]
        new = [k for k in range(len(b.glyphs)) if k not in {j for _, j in pairs}]
        for k in gone:
            sock = alpha_socket(a.glyph_mats[k])
            key(sock, "default_value", f0, value_at(sock, "default_value", f0), self.ease)
            key(sock, "default_value", mid, 0.0, self.ease)
            a._visible(mid + 1, False, [a.glyphs[k]])
        for k in new:
            sock = alpha_socket(b.glyph_mats[k])
            b._visible(mid, True, [b.glyphs[k]])
            key(sock, "default_value", mid, 0.0, self.ease)
            key(sock, "default_value", f1, 1.0, self.ease)
        a._alpha, b._alpha = 0.0, 1.0
