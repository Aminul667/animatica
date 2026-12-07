"""Animations: each writes keyframes between two frames when the scene plays it.
New ones get added here when a video needs them."""
from mathutils import Vector

from .keys import key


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

    def _end_state(self, cam):
        st = dict(cam.state)
        st.update({k: (tuple(v) if k == "target" else float(v)) for k, v in self.change.items() if v is not None})
        if self.frame_mobs:
            st.update(cam.fit(self.frame_mobs, st, self.margin))
        return st

    def apply(self, scene, f0, f1):
        cam = scene.camera
        end = self._end_state(cam)
        cam._key(f0, self.ease)
        cam._key(f1, self.ease, end)
        cam.state = end


class OrbitCamera(MoveCamera):
    """Turn the camera around its target by `degrees` (positive = counter-clockwise seen from above).
        self.play(OrbitCamera(90), duration=4)
        self.play(OrbitCamera(360, ease="linear"), duration=20, background=True)   # slow ambient spin"""

    def __init__(self, degrees=90, phi=None, **kw):
        super().__init__(phi=phi, **kw)
        self.degrees = degrees

    def _end_state(self, cam):
        self.change["theta"] = cam.state["theta"] + self.degrees
        return super()._end_state(cam)


# ---------------------------------------------------------------- equations
def _emission(mat):
    return mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


class Write(Animation):
    """Write a Tex: its symbols appear left to right, each lighting up (a brief glow flash) as it
    fades in and settles from slightly below into place.
        self.play(Write(eq), duration=2)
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


def _match(sa, sb):
    """Pairs (i, j) of the same symbol in two glyph lists: in order first, then any leftovers
    with the same shape (so a + b -> b + a moves the letters across)."""
    import difflib
    pairs = []
    for blk in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_matching_blocks():
        pairs += [(blk.a + k, blk.b + k) for k in range(blk.size)]
    used_a, used_b = {i for i, _ in pairs}, {j for _, j in pairs}
    for i, sig in enumerate(sa):
        if i in used_a:
            continue
        for j, sig_b in enumerate(sb):
            if j not in used_b and sig_b == sig:
                pairs.append((i, j))
                used_a.add(i)
                used_b.add(j)
                break
    return pairs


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
        pairs = _match(a.signatures, b.signatures)
        h_local = a.height / max(a.root.scale[1], 1e-12)
        for i, j in pairs:
            ga, gb = a.glyphs[i], b.glyphs[j]
            start = ga.location.copy()
            target = a_inv @ (b_root @ gb.location)
            key(ga, "location", f0, start, self.ease)
            dx = target.x - start.x
            if abs(dx) > h_local * 0.8 and self.arc:
                # long moves go round each other: rightwards over the top, leftwards underneath
                lift = min(abs(dx) * 0.25, h_local * 1.1) * (1 if dx > 0 else -1)
                key(ga, "location", (f0 + f1) // 2, (start + target) / 2 + Vector((0, lift, 0)), "smooth")
            key(ga, "location", f1, target, self.ease)
            key(ga, "scale", f0, ga.scale.copy(), self.ease)
            key(ga, "scale", f1, gb.scale * ratio, self.ease)
            a._visible(f1, False, [ga])
            b._visible(f1, True, [gb])
        gone = [k for k in range(len(a.glyphs)) if k not in {i for i, _ in pairs}]
        new = [k for k in range(len(b.glyphs)) if k not in {j for _, j in pairs}]
        for k in gone:
            sock = alpha_socket(a.glyph_mats[k])
            key(sock, "default_value", f0, sock.default_value, self.ease)
            key(sock, "default_value", mid, 0.0, self.ease)
            a._visible(mid + 1, False, [a.glyphs[k]])
        for k in new:
            sock = alpha_socket(b.glyph_mats[k])
            b._visible(mid, True, [b.glyphs[k]])
            key(sock, "default_value", mid, 0.0, self.ease)
            key(sock, "default_value", f1, 1.0, self.ease)
        a._alpha, b._alpha = 0.0, 1.0
