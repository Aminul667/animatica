"""Comparison of four visual directions (colours + lit 3D pipes), to choose the new house look.
Nothing here is in the package yet: the 3D "pipe" styling is done by dress_3d() below.

    animatica look_compare.py -a -s          one still per look, 3D and 2D
"""
import bpy
from mathutils import Vector

from animatica import *  # noqa: F403
from animatica.materials import make

LOOKS = {
    "Paper": dict(
        theme=Theme(background="#F3EEE4", text="#2B2A28", axis="#2B2A28", grid="#D6CDBE", grid_minor="#E6DFD3",
                    number_color="#77716A", palette=["#C8553D", "#2A9D8F", "#3D5A80", "#E0A93B"]),
        sun=2.2, shadow=0.72),
    "Studio": dict(
        theme=Theme(background="#C7CACF", text="#1F2329", axis="#2E3440", grid="#B0B4BB", grid_minor="#BBBEC4",
                    number_color="#4E545D", palette=["#D1495B", "#00798C", "#EDAE49", "#30638E"]),
        sun=2.6, shadow=0.62),
    "Blueprint": dict(
        theme=Theme(background="#14294A", text="#F1E9DA", axis="#F1E9DA", grid="#294470", grid_minor="#1D3660",
                    number_color="#A9B4C7", palette=["#F4A259", "#F1E9DA", "#8CB8E8", "#E86A5C"]),
        sun=2.4, shadow=0.55),
    "Dusk": dict(
        theme=Theme(background="#251B20", text="#F2E6DA", axis="#CDB8A6", grid="#3B2D32", grid_minor="#2F2328",
                    number_color="#A08E84", palette=["#D98B5F", "#9DB59A", "#E86F68", "#E9C46A"]),
        sun=2.4, shadow=0.5),
}


# ---------------------------------------------------------------- 3D styling (candidate for the package)
def _pipe_mat(name, color):
    m = make(name, color, look="lit", roughness=0.38)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Strength"].default_value = 0.0
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.25
    return m


def _floor(theme, shadow, low, high):
    """Seamless floor in the background colour that only darkens where shadows fall:
    emission(background * lightness), lightness from a diffuse shader (EEVEE's Shader to RGB)."""
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.012))
    fl = bpy.context.active_object
    fl.name = "Floor"
    m = bpy.data.materials.new("Floor")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = low, high
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = shadow, 1.0
    mr.clamp = True
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[6].default_value = rgba(theme.background)
    em = nt.nodes.new("ShaderNodeEmission")
    L = nt.links.new
    L(diff.outputs[0], s2r.inputs[0])
    L(s2r.outputs["Color"], bw.inputs[0])
    L(bw.outputs[0], mr.inputs["Value"])
    L(mr.outputs[0], mix.inputs[7])
    L(mix.outputs[2], em.inputs["Color"])
    L(em.outputs[0], out.inputs["Surface"])
    fl.data.materials.append(m)
    return fl


def dress_3d(scene, ax, look):
    """Pipes with a lit material, ring ticks, a ball where the axes meet, soft shadows on the floor."""
    theme = look["theme"]
    mats = [_pipe_mat(f"Pipe{i}", c) for i, c in enumerate(ax.axis_colors)]
    for i, ln in enumerate(ax.lines):
        ln.data.materials[0] = mats[i]
    for tp in ax.tips:
        i = int(tp.name[3]) if tp.name[3:4].isdigit() else 0
        tp.data.materials[0] = mats[i]
    stroke = ax.lines[0].dimensions.x / 2
    for i, (ln, tp) in enumerate(zip(ax.lines, ax.tips)):
        L = tp.dimensions.z
        k_len, k_rad = 0.55, 0.75
        for v in tp.data.vertices:
            v.co.x *= k_rad
            v.co.y *= k_rad
            v.co.z = v.co.z * k_len + L * (1 - k_len)
        top = max(v.co.z for v in ln.data.vertices)
        for v in ln.data.vertices:
            if v.co.z > top - 1e-6:
                v.co.z += L * (1 - k_len) - L * 0.15
    # ticks -> rings around the pipe
    rings = []
    old_ticks = [t for t, _ in ax.ticks]
    for tick, frac in ax.ticks:
        axis_i = max(range(3), key=lambda k: abs(tick.location[k]))
        d = Vector((0, 0, 0))
        d[axis_i] = 1
        bpy.ops.mesh.primitive_torus_add(major_radius=stroke * 1.45, minor_radius=stroke * 0.5,
                                         major_segments=32, minor_segments=12, location=tick.location)
        ring = bpy.context.active_object
        ring.rotation_mode = "QUATERNION"
        ring.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
        bpy.ops.object.shade_smooth()
        ax._add(ring, mats[axis_i])
        rings.append((ring, frac))
    ax.parts = [p for p in ax.parts if p not in old_ticks]
    for t in old_ticks:
        bpy.data.objects.remove(t, do_unlink=True)
    ax.ticks = rings
    bpy.ops.mesh.primitive_uv_sphere_add(radius=stroke * 1.7, segments=32, ring_count=16)
    ball = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    ax._add(ball, _pipe_mat("Ball", theme.axis))
    ax.tips.append(ball)
    # numbers lie beside the pipes on the floor instead of under it
    for n, frac in ax.numbers:
        p = n.root.location
        if abs(p.x) > 1e-6 and abs(p.y) < 1e-6 and p.z < 0:          # x numbers
            n.root.location = (p.x, -0.32, 0.1)
        elif abs(p.y) > 1e-6 and abs(p.x) < 1e-6 and p.z < 0:        # y numbers
            n.root.location = (-0.32, p.y, 0.1)
        elif abs(p.z) > 1e-6:                                         # z numbers clear of the rings
            n.root.location = (p.x - 0.1, p.y, p.z)
    import math
    bg = rgba(theme.background)
    amb = 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]
    fill = 0.6 * math.cos(math.radians(60)) / math.pi       # a sun of strength S lights white at S/pi
    key_tilt = 0.85
    for lab in ax.labels:
        if lab.root.location.z < 0.3:
            lab.root.location.z += 0.22
    _floor(theme, look["shadow"], amb + fill, amb + fill + look["sun"] * math.cos(key_tilt) / math.pi * 0.55)
    for o in scene.bscene.objects:
        if o.type == "LIGHT":
            if o.name.startswith("Key"):
                o.data.energy = look["sun"]
                o.data.angle = 0.18
                o.rotation_euler = (key_tilt, 0.0, -0.75)        # from front-left: shadows fall onto the grid
            else:
                o.data.energy = 0.6
                o.data.use_shadow = False
    ee = scene.bscene.eevee
    for attr, val in (("use_shadows", True), ("use_raytracing", True), ("use_gtao", True)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)


def make_scenes():
    out = {}
    for name, look in LOOKS.items():
        th = look["theme"]
        cols = th.palette[:3]

        def construct3d(self, look=look, cols=cols):
            th = look["theme"]
            ax = ThreeDAxes(x_range=(0, 4, 1), y_range=(0, 4, 1), z_range=(0, 3, 1), numbers=True,
                            labels=("x", "y", "z"), colors=cols, grid=True, grid_minor=False,
                            stroke=0.042, theme=th)
            dress_3d(self, ax, look)
            self.camera.frame(ax, theta=-55, phi=62, margin=0.1)
            self.play(Create(ax), duration=1.5)
            self.wait(0.5)

        def construct2d(self, look=look, cols=cols, name=name):
            th = look["theme"]
            self.camera.flat(center=(1.6, 1.25), width=10.5)
            ax = Axes(x_range=(-2, 5, 1), y_range=(-1, 3, 1), numbers=True, labels=("x", "y"),
                      grid=True, theme=th)
            eq = Tex(r"f(x) = \sin x + \tfrac{1}{2}x^2", height=0.42, color=cols[0], theme=th)
            eq.move_to((2.9, 0, 2.55))
            title = Tex(r"\text{" + name + "}", height=0.34, color=th.text, theme=th, math=False)
            title.move_to((-0.9, 0, 3.55))
            self.play(Create(ax), FadeIn(eq), FadeIn(title), duration=1.5)
            self.wait(0.5)

        for kind, fn in (("3D", construct3d), ("2D", construct2d)):
            cls_name = f"{name}{kind}"
            cls = type(cls_name, (Scene,), {"construct": fn, "__module__": __name__})
            cls.__init__ = (lambda self, th=th: Scene.__init__(self, theme=th))
            out[cls_name] = cls
    return out


globals().update(make_scenes())
