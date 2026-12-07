"""ARCHIVE (the chosen look is now the package default, see showcase.py).
Comparison of four visual directions (colours + lit 3D pipes), to choose the new house look.
Nothing here is in the package yet: the 3D "pipe" styling is done by dress_3d() below.

    animatica look_compare.py -a -s          one still per look, 3D and 2D
"""
import math

import bpy
from mathutils import Vector

from animatica import *  # noqa: F403
from animatica.materials import make

# these candidates predate the glow default: plain look, no after-effects, the old sizes
OLD = dict(look="flat", bloom=0, vignette=1, floor=False, stroke=0.018, number_size=0.094, label_size=0.19,
           text_3d=1.0)

LOOKS = {
    "Paper": dict(
        theme=Theme(**OLD, background="#F3EEE4", text="#2B2A28", axis="#2B2A28", grid="#D6CDBE", grid_minor="#E6DFD3",
                    number_color="#77716A", palette=["#C8553D", "#2A9D8F", "#3D5A80", "#E0A93B"]),
        sun=2.2, shadow=0.72),
    "Studio": dict(
        theme=Theme(**OLD, background="#C7CACF", text="#1F2329", axis="#2E3440", grid="#B0B4BB", grid_minor="#BBBEC4",
                    number_color="#4E545D", palette=["#D1495B", "#00798C", "#EDAE49", "#30638E"]),
        sun=2.6, shadow=0.62),
    "Blueprint": dict(
        theme=Theme(**OLD, background="#14294A", text="#F1E9DA", axis="#F1E9DA", grid="#294470", grid_minor="#1D3660",
                    number_color="#A9B4C7", palette=["#F4A259", "#F1E9DA", "#8CB8E8", "#E86A5C"]),
        sun=2.4, shadow=0.55),
    "Dusk": dict(
        theme=Theme(**OLD, background="#251B20", text="#F2E6DA", axis="#CDB8A6", grid="#3B2D32", grid_minor="#2F2328",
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


# ---------------------------------------------------------------- Neon: glowing white axes, blue grid, glossy floor
NEON = Theme(background="#04060D", text="#FFFFFF", axis="#FFFFFF", grid="#FFFFFF", grid_minor="#FFFFFF",
             number_color="#FFFFFF", palette=["#FFFFFF"], stroke=0.011, floor=False, bloom=0, vignette=1,
             number_size=0.094, label_size=0.19, text_3d=1.0)      # pure white, thin lines
LOOKS["Neon"] = dict(theme=NEON, neon=True)


def _glow(mat, strength):
    mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength


def _grid_shader(nt, spacing, width, color, strength, fade=(5.0, 22.0), plane="XY"):
    """Procedural grid lines (antialiased), fading out with distance from the camera.
    Returns the socket giving the emission strength."""
    N, L = nt.nodes.new, nt.links.new
    tc = N("ShaderNodeTexCoord")
    sep = N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    masks = []
    for comp in {"XY": "XY", "XZ": "XZ", "YZ": "YZ"}[plane]:
        v = sep.outputs[comp]
        div = N("ShaderNodeMath"); div.operation = "DIVIDE"; div.inputs[1].default_value = spacing
        L(v, div.inputs[0])
        add = N("ShaderNodeMath"); add.operation = "ADD"; add.inputs[1].default_value = 0.5
        L(div.outputs[0], add.inputs[0])
        fr = N("ShaderNodeMath"); fr.operation = "FRACT"
        L(add.outputs[0], fr.inputs[0])
        sub = N("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 0.5
        L(fr.outputs[0], sub.inputs[0])
        ab = N("ShaderNodeMath"); ab.operation = "ABSOLUTE"
        L(sub.outputs[0], ab.inputs[0])
        mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = width / spacing
        mr.inputs["From Max"].default_value = width / spacing * 0.25
        L(ab.outputs[0], mr.inputs["Value"])
        masks.append(mr.outputs[0])
    mx = N("ShaderNodeMath"); mx.operation = "MAXIMUM"
    L(masks[0], mx.inputs[0]); L(masks[1], mx.inputs[1])
    cam = N("ShaderNodeCameraData")
    fd = N("ShaderNodeMapRange")
    fd.inputs["From Min"].default_value, fd.inputs["From Max"].default_value = fade
    fd.inputs["To Min"].default_value, fd.inputs["To Max"].default_value = 1.0, 0.0
    L(cam.outputs["View Distance"], fd.inputs["Value"])
    m1 = N("ShaderNodeMath"); m1.operation = "MULTIPLY"
    L(mx.outputs[0], m1.inputs[0]); L(fd.outputs[0], m1.inputs[1])
    m2 = N("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = strength
    L(m1.outputs[0], m2.inputs[0])
    return m2.outputs[0]


def _neon_surface(name, size, location, rotation, spacing, width, strength, glossy, plane, fade=(12.0, 34.0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=location, rotation=rotation)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # object coords = metres
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba("#05070E")
    b.inputs["Roughness"].default_value = 0.06 if glossy else 0.9
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 1.0 if glossy else 0.0
    ek = "Emission Color" if "Emission Color" in b.inputs else "Emission"
    b.inputs[ek].default_value = rgba(NEON.grid)
    nt.links.new(_grid_shader(nt, spacing, width, NEON.grid, strength, fade=fade, plane="XY"),
                 b.inputs["Emission Strength"])
    ob.data.materials.append(m)
    return ob


def _compositor(scene, bloom=True, vignette=0.55):
    """Bloom on everything brighter than white, then darker corners."""
    s = scene.bscene
    ng = bpy.data.node_groups.new("Post", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes.new, ng.links.new
    rl = N("CompositorNodeRLayers")
    img = rl.outputs["Image"]
    if bloom:
        g = N("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        for k, v in (("Threshold", 0.85), ("Strength", 0.9), ("Size", 0.7), ("Quality", "High")):
            try:
                g.inputs[k].default_value = v
            except (TypeError, KeyError, ValueError):
                pass
        L(img, g.inputs["Image"])
        img = g.outputs["Image"]
    if vignette:
        em = N("CompositorNodeEllipseMask")
        em.inputs["Size"].default_value = (0.85, 0.75)
        bl = N("CompositorNodeBlur")
        bl.inputs["Size"].default_value = (220, 220)
        L(em.outputs["Mask"], bl.inputs["Image"])
        mr = N("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = vignette
        L(bl.outputs["Image"], mr.inputs["Value"])
        mix = N("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        L(img, mix.inputs[6])
        L(mr.outputs[0], mix.inputs[7])
        img = mix.outputs[2]
    out = N("NodeGroupOutput")
    L(img, out.inputs[0])
    s.compositing_node_group = ng
    s.render.use_compositing = True


def dress_neon(scene, ax):
    for mat in ax.mats:
        if mat.name.startswith("Axis"):
            _glow(mat, 3.0)
        elif mat.name.startswith("GridMajor"):
            _glow(mat, 0.22)
        elif mat.name.startswith("GridMinor"):
            _glow(mat, 0.08)
        elif mat.name.startswith("Tex"):
            _glow(mat, 1.15)


def dress_neon_3d(scene, ax):
    dress_neon(scene, ax)
    for n, frac in ax.numbers:                       # numbers beside the axes, on (not under) the floor
        p = n.root.location
        if abs(p.x) > 1e-6 and abs(p.y) < 1e-6 and p.z < 0:
            n.root.location = (p.x, -0.3, 0.1)
        elif abs(p.y) > 1e-6 and abs(p.x) < 1e-6 and p.z < 0:
            n.root.location = (-0.3, p.y, 0.1)
    for lab in ax.labels:
        if lab.root.location.z < 0.3:
            lab.root.location.z += 0.2
    _neon_surface("Floor", (60, 60), (0, 0, -0.01), (0, 0, 0), 1.0, 0.01, 0.0, True, "XY")   # glossy, no grid
    for o in scene.bscene.objects:            # everything glows: the lamps must not mirror in the glossy floor
        if o.type == "LIGHT":
            o.data.specular_factor = 0.0
    ee = scene.bscene.eevee
    ee.use_raytracing = True
    try:
        ee.ray_tracing_method = "SCREEN"
        ee.ray_tracing_options.resolution_scale = "1"
        ee.ray_tracing_options.screen_trace_quality = 1.0
    except (AttributeError, TypeError):
        pass
    _compositor(scene)


def make_scenes():
    out = {}
    for name, look in LOOKS.items():
        th = look["theme"]
        cols = th.palette[:3]

        def construct3d(self, look=look, cols=cols):
            th = look["theme"]
            if look.get("neon"):
                ax = ThreeDAxes(x_range=(-5, 5, 1), y_range=(-4, 5, 1), z_range=(0, 5, 1), numbers=True,
                                labels=("x", "y", "z"), grid=True, grid_minor=False, theme=th,
                                number_size=0.17, label_size=0.32)
                dress_neon_3d(self, ax)
                self.camera.frame(ax, theta=-62, phi=66, margin=0.06)
                self.play(Create(ax), duration=1.5)
                self.wait(0.5)
                return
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
            if look.get("neon"):
                dress_neon(self, ax)
                for m in eq.mats + title.mats:
                    _glow(m, 1.15)
                _compositor(self)
            self.play(Create(ax), FadeIn(eq), FadeIn(title), duration=1.5)
            self.wait(0.5)

        for kind, fn in (("3D", construct3d), ("2D", construct2d)):
            cls_name = f"{name}{kind}"
            cls = type(cls_name, (Scene,), {"construct": fn, "__module__": __name__})
            cls.__init__ = (lambda self, th=th: Scene.__init__(self, theme=th))
            out[cls_name] = cls
    return out


globals().update(make_scenes())
