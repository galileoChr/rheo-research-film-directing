from __future__ import annotations

import bpy
from mathutils import Vector

from utils import vec3


def resolve_target(target, characters: dict[str, bpy.types.Object] | None = None) -> Vector:
    if isinstance(target, str):
        if not characters or target not in characters:
            raise ValueError(f"Camera target could not be resolved: {target}")
        return characters[target].location + Vector((0, 0, 1.35))
    if isinstance(target, Vector):
        return target
    return vec3(target, "camera.target")


def look_at(obj: bpy.types.Object, target) -> None:
    target_vector = target if isinstance(target, Vector) else vec3(target, "camera.target")
    direction = target_vector - obj.location
    if direction.length == 0:
        raise ValueError(f"Camera target could not be resolved: target equals {obj.name} position")
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def create_camera(camera_spec: dict, characters: dict[str, bpy.types.Object] | None = None) -> bpy.types.Object:
    camera_data = bpy.data.cameras.new(camera_spec.get("name", "Camera_Main"))
    camera = bpy.data.objects.new(camera_spec.get("name", "Camera_Main"), camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = vec3(camera_spec["start_position"], "camera.start_position")
    camera.data.lens = float(camera_spec.get("lens_mm", 35))
    look_at(camera, resolve_target(camera_spec["target"], characters))
    bpy.context.scene.camera = camera
    return camera


def animate_camera_position(camera: bpy.types.Object, start_frame: int, end_frame: int, start, end, target=None, characters=None) -> None:
    camera.location = vec3(start, f"{camera.name}.move.from")
    if target is not None:
        look_at(camera, resolve_target(target, characters))
    camera.keyframe_insert(data_path="location", frame=start_frame)
    camera.keyframe_insert(data_path="rotation_euler", frame=start_frame)

    camera.location = vec3(end, f"{camera.name}.move.to")
    if target is not None:
        look_at(camera, resolve_target(target, characters))
    camera.keyframe_insert(data_path="location", frame=end_frame)
    camera.keyframe_insert(data_path="rotation_euler", frame=end_frame)

    if camera.animation_data and camera.animation_data.action:
        for fcurve in camera.animation_data.action.fcurves:
            for point in fcurve.keyframe_points:
                point.interpolation = "SINE"


def create_camera_marker(name: str, frame: int, camera: bpy.types.Object) -> bpy.types.TimelineMarker:
    marker = bpy.context.scene.timeline_markers.new(name, frame=frame)
    marker.camera = camera
    return marker
