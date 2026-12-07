"""Keyframes and easing. Everything Animatica animates becomes ordinary Blender keyframes,
so the result can be scrubbed and hand-edited in Blender's timeline."""

EASE = {"smooth": "BEZIER", "linear": "LINEAR", "step": "CONSTANT"}


def fcurves(id_data):
    """F-curves of an ID for both the legacy and the layered (Blender 4.4+) action API."""
    ad = getattr(id_data, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    legacy = getattr(act, "fcurves", None)
    if legacy is not None and len(legacy):
        return list(legacy)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def key(owner, prop, frame, value=None, ease="smooth"):
    """Optionally set owner.prop, then keyframe it at frame."""
    if value is not None:
        setattr(owner, prop, value)
    owner.keyframe_insert(prop, frame=frame)
    interp = EASE.get(ease, "BEZIER")
    # always set it: re-keying an existing keyframe keeps its old interpolation otherwise
    # (e.g. a camera move starting on the frame where the camera was placed with a "step" key)
    path = owner.path_from_id(prop)
    for fc in fcurves(owner.id_data):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 1e-3:
                    kp.interpolation = interp
