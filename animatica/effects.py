"""The look around the objects: after-effects (bloom, vignette) and the glossy floor.

Scene.build() calls finish(scene) after construct(), so the look is the same whether the video is
rendered by the `animatica` command or from inside Blender."""
import bpy

from .theme import rgba


def compositor(bscene, bloom=0.9, vignette=0.55):
    """Bloom on everything brighter than white, then darker corners (vignette = corner brightness).
    Replaces any compositor set-up made by an earlier build of the same scene."""
    old = getattr(bscene, "compositing_node_group", None)
    if not bloom and (not vignette or vignette >= 1):
        bscene.render.use_compositing = False
        return
    ng = bpy.data.node_groups.new("AnimaticaPost", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes.new, ng.links.new
    img = N("CompositorNodeRLayers").outputs["Image"]
    if bloom:
        g = N("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        for k, v in (("Threshold", 0.85), ("Strength", float(bloom)), ("Size", 0.7), ("Quality", "High")):
            try:
                g.inputs[k].default_value = v
            except (TypeError, KeyError, ValueError):
                pass
        L(img, g.inputs["Image"])
        img = g.outputs["Image"]
    if vignette and vignette < 1:
        em = N("CompositorNodeEllipseMask")
        em.inputs["Size"].default_value = (0.85, 0.75)
        bl = N("CompositorNodeBlur")
        bl.inputs["Size"].default_value = (220, 220)
        L(em.outputs["Mask"], bl.inputs["Image"])
        mr = N("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = float(vignette)
        L(bl.outputs["Image"], mr.inputs["Value"])
        mix = N("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        L(img, mix.inputs[6])
        L(mr.outputs[0], mix.inputs[7])
        img = mix.outputs[2]
    L(img, N("NodeGroupOutput").inputs[0])
    bscene.compositing_node_group = ng
    bscene.render.use_compositing = True
    if old is not None and old.users == 0:
        bpy.data.node_groups.remove(old)


def floor(z=0.0, size=200.0, color="#05060A", roughness=0.06):
    """A large dark mirror-like plane (only reflections show on it). Returns the object."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    ob = bpy.context.active_object
    ob.name = "Floor"
    m = bpy.data.materials.new("Floor")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba(color)
    b.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 1.0
    ob.data.materials.append(m)
    return ob


def finish(scene):
    """Apply the theme's after-effects and render settings to a built Scene."""
    th, s = scene.theme, scene.bscene
    compositor(s, th.bloom, th.vignette)
    if th.look == "glow":
        for o in s.objects:              # self-lit look: lamps must not mirror in glossy surfaces
            if o.type == "LIGHT":
                o.data.specular_factor = 0.0
    if any(o.name.startswith("Floor") for o in s.objects):
        ee = s.eevee
        ee.use_raytracing = True         # real reflections on the floor
        try:
            ee.ray_tracing_method = "SCREEN"
            ee.ray_tracing_options.resolution_scale = "1"
            ee.ray_tracing_options.screen_trace_quality = 1.0
        except (AttributeError, TypeError):
            pass
