from __future__ import annotations

import bpy

from objects import make_material
from utils import radians_xyz, vec3


def _safe_name(name: str) -> str:
    return "".join(char if char.isalnum() else "_" for char in name).strip("_")


def create_placeholder_character(character_spec: dict) -> bpy.types.Object:
    label = _safe_name(character_spec.get("name") or character_spec["id"])
    color = character_spec.get("color", (0.2, 0.6, 1.0))
    material = make_material(f"{label}_Material", (float(color[0]), float(color[1]), float(color[2]), 1))
    accent = make_material(f"{label}_Accent_Material", (1, 1, 1, 1))

    collection = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(collection)

    root = bpy.data.objects.new(f"{label}_ROOT", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.6
    root.location = vec3(character_spec["position"], f"{label}.position")
    root.rotation_euler = radians_xyz(character_spec["rotation"], f"{label}.rotation")
    root["collision_radius"] = float(character_spec.get("collision_radius", 0.72))
    collection.objects.link(root)

    def link_to_character(obj: bpy.types.Object) -> None:
        for existing in obj.users_collection:
            existing.objects.unlink(obj)
        collection.objects.link(obj)
        obj.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.35, depth=1.35, location=(0, 0, 0.75))
    body = bpy.context.object
    body.name = f"{label}_Body"
    body.data.materials.append(material)
    link_to_character(body)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.32, location=(0, 0, 1.6))
    head = bpy.context.object
    head.name = f"{label}_Head"
    head.data.materials.append(material)
    link_to_character(head)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.08, location=(-0.11, -0.285, 1.66))
    left_eye = bpy.context.object
    left_eye.name = f"{label}_Left_Eye"
    left_eye.data.materials.append(accent)
    link_to_character(left_eye)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.08, location=(0.11, -0.285, 1.66))
    right_eye = bpy.context.object
    right_eye.name = f"{label}_Right_Eye"
    right_eye.data.materials.append(accent)
    link_to_character(right_eye)

    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.45, radius2=0.18, depth=0.45, location=(0, 0, 0.2))
    base = bpy.context.object
    base.name = f"{label}_Base"
    base.data.materials.append(material)
    link_to_character(base)

    return root


def animate_character_position(root: bpy.types.Object, start_frame: int, end_frame: int, start, end) -> None:
    root.location = vec3(start, f"{root.name}.move.from")
    root.keyframe_insert(data_path="location", frame=start_frame)
    root.location = vec3(end, f"{root.name}.move.to")
    root.keyframe_insert(data_path="location", frame=end_frame)

    _smooth_root_motion(root)


def animate_character_path(root: bpy.types.Object, keyframes: list[tuple[int, list[float]]]) -> None:
    for frame, position in keyframes:
        root.location = vec3(position, f"{root.name}.path")
        root.keyframe_insert(data_path="location", frame=frame)

    _smooth_root_motion(root)


def _smooth_root_motion(root: bpy.types.Object) -> None:
    if root.animation_data and root.animation_data.action:
        for fcurve in root.animation_data.action.fcurves:
            for point in fcurve.keyframe_points:
                point.interpolation = "BEZIER"
                point.easing = "EASE_IN_OUT"
