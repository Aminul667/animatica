"""Materials. Every material Animatica makes has an Alpha that fades can drive."""
import bpy

from .theme import rgba


def make(name, color, look="flat", alpha=1.0, roughness=0.45, metallic=0.0, attribute=None, glow=1.0):
    """look='flat': unlit graphic colour (emission only). look='glow': the same, at `glow` times the
    brightness (above 1 it blooms). look='lit': shaded, slight glow.
    attribute: colour attribute name to use instead of a flat colour (e.g. height colouring)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    ek = "Emission Color" if "Emission Color" in b.inputs else "Emission"
    c = rgba(color)
    if look in ("flat", "glow"):
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        b.inputs["Roughness"].default_value = 1.0
        if "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = 0.0
        b.inputs[ek].default_value = c
        b.inputs["Emission Strength"].default_value = glow if look == "glow" else 1.0
    else:
        b.inputs["Base Color"].default_value = c
        b.inputs["Roughness"].default_value = roughness
        b.inputs["Metallic"].default_value = metallic
        b.inputs[ek].default_value = c
        b.inputs["Emission Strength"].default_value = 0.15
    if attribute:
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = attribute
        nt.links.new(at.outputs["Color"], b.inputs[ek])
        if look == "lit":
            nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Alpha"].default_value = alpha
    m.use_backface_culling = False
    if alpha < 1.0:
        blend_smoothly(m)
    return m


def blend_smoothly(mat):
    """See-through by true blending, not EEVEE's default dithering (which shows as grain while a
    fade passes through half alpha)."""
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"


def alpha_socket(mat):
    """The material's alpha input. Every fade goes through here, so it also makes the material
    blend smoothly."""
    blend_smoothly(mat)
    return mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
