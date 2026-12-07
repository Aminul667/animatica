"""Low-level object builders."""
import bpy
from mathutils import Vector


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def empty(name="Empty", location=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None))
    e.empty_display_size = 0.2
    e.location = location
    return e


def _aim(obj, direction):
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(direction).normalized())


def rod(name, start, end, radius, vertices=16):
    """Cylinder from start to end with its origin at start: scaling local Z grows it from start."""
    start, end = Vector(start), Vector(end)
    L = (end - start).length
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=L, vertices=vertices)
    o = bpy.context.active_object
    o.name = name
    for v in o.data.vertices:
        v.co.z += L / 2
    _aim(o, end - start)
    o.location = start
    bpy.ops.object.shade_smooth()
    return o


def cone(name, tip, direction, radius, length, vertices=20):
    """Cone whose point is at tip, pointing along direction; origin at the tip's base."""
    d = Vector(direction).normalized()
    bpy.ops.mesh.primitive_cone_add(radius1=radius, radius2=0, depth=length, vertices=vertices)
    o = bpy.context.active_object
    o.name = name
    for v in o.data.vertices:
        v.co.z += length / 2
    _aim(o, d)
    o.location = Vector(tip) - d * length
    bpy.ops.object.shade_smooth()
    return o
