from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from camera import create_camera, create_camera_marker, look_at, resolve_target
from utils import fail, seconds_to_frame, vec3


def apply_shots(shots: list[dict], fps: int, characters: dict[str, bpy.types.Object]) -> dict[str, bpy.types.Object]:
    cameras: dict[str, bpy.types.Object] = {}
    if not shots:
        return cameras

    for index, shot in enumerate(shots, start=1):
        camera_spec = {
            "name": shot.get("camera", {}).get("name", f"Shot_{index:02d}_Camera"),
            "lens_mm": shot.get("camera", {}).get("lens_mm", 35),
            "start_position": shot["start_position"],
            "target": shot["target"],
        }
        camera = create_camera(camera_spec, characters)
        cameras[camera.name] = camera

        start_frame = max(1, seconds_to_frame(shot["start_time"], fps))
        end_frame = max(start_frame + 1, seconds_to_frame(shot["end_time"], fps))
        create_camera_marker(shot.get("id", f"shot_{index:02d}"), start_frame, camera)
        animate_natural_shot(camera, shot, start_frame, end_frame, characters)

        if index == 1:
            bpy.context.scene.camera = camera

    return cameras


def animate_natural_shot(camera: bpy.types.Object, shot: dict, start_frame: int, end_frame: int, characters: dict[str, bpy.types.Object]) -> None:
    start_position = vec3(shot["start_position"], f"{camera.name}.start_position")
    end_position = vec3(shot.get("end_position", shot["start_position"]), f"{camera.name}.end_position")
    target_spec = shot["target"]
    end_target_spec = shot.get("end_target", target_spec)
    target = resolve_target(target_spec, characters)
    end_target = resolve_target(end_target_spec, characters)

    style = shot.get("style", "locked")
    arc_strength = float(shot.get("arc_strength", 0.0))
    handheld = shot.get("handheld", {})
    keyframes = _natural_camera_keyframes(start_frame, end_frame, start_position, end_position, target, end_target, style, arc_strength, handheld, shot.get("id", camera.name))

    follow_offset = shot.get("follow_offset")
    follow_end_offset = shot.get("follow_end_offset", follow_offset)
    for frame, position, aim in keyframes:
        resolved_aim = _resolve_animated_aim(frame, target_spec, end_target_spec, characters, shot, start_frame, end_frame, aim)
        if follow_offset is not None:
            t = (frame - start_frame) / max(1, end_frame - start_frame)
            offset = vec3(follow_offset, f"{camera.name}.follow_offset").lerp(
                vec3(follow_end_offset, f"{camera.name}.follow_end_offset"), _smoothstep(t)
            )
            position = resolved_aim + offset
        camera.location = position
        look_at(camera, resolved_aim)
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)

    _smooth_camera_curves(camera)


def _resolve_animated_aim(
    frame: int,
    target_spec,
    end_target_spec,
    targets: dict[str, bpy.types.Object],
    shot: dict,
    start_frame: int,
    end_frame: int,
    fallback: Vector,
) -> Vector:
    offset = vec3(shot.get("target_offset", (0, 0, 1.0)), "shot.target_offset")
    if isinstance(target_spec, str) and target_spec in targets:
        bpy.context.scene.frame_set(frame)
        return targets[target_spec].location.copy() + offset
    if isinstance(end_target_spec, str) and end_target_spec in targets:
        bpy.context.scene.frame_set(frame)
        return targets[end_target_spec].location.copy() + offset
    return fallback


def _natural_camera_keyframes(
    start_frame: int,
    end_frame: int,
    start_position: Vector,
    end_position: Vector,
    target: Vector,
    end_target: Vector,
    style: str,
    arc_strength: float,
    handheld: dict,
    seed_text: str,
) -> list[tuple[int, Vector, Vector]]:
    frame_count = end_frame - start_frame
    interval = int(handheld.get("interval_frames", 8))
    amount = float(handheld.get("amount", 0.0))
    aim_amount = float(handheld.get("aim_amount", amount * 0.45))
    rng = random.Random(sum(ord(char) for char in seed_text))

    frames = {start_frame, end_frame, start_frame + frame_count // 2}
    if amount > 0:
        frames.update(range(start_frame, end_frame + 1, max(2, interval)))

    keyframes: list[tuple[int, Vector, Vector]] = []
    for frame in sorted(frames):
        t = (frame - start_frame) / frame_count
        eased = _smoothstep(t)
        position = start_position.lerp(end_position, eased)
        aim = target.lerp(end_target, eased)

        if style in {"arc", "handheld_arc", "orbit"} and arc_strength:
            position += _arc_offset(start_position, end_position, aim, t, arc_strength)

        if amount > 0 and frame not in {start_frame, end_frame}:
            position += Vector((
                rng.uniform(-amount, amount),
                rng.uniform(-amount * 0.55, amount * 0.55),
                rng.uniform(-amount * 0.45, amount * 0.45),
            ))
            aim += Vector((
                rng.uniform(-aim_amount, aim_amount),
                rng.uniform(-aim_amount, aim_amount),
                rng.uniform(-aim_amount * 0.6, aim_amount * 0.6),
            ))

        keyframes.append((frame, position, aim))

    return keyframes


def _arc_offset(start_position: Vector, end_position: Vector, aim: Vector, t: float, strength: float) -> Vector:
    movement = end_position - start_position
    if movement.length == 0:
        movement = Vector((1, 0, 0))
    to_target = aim - start_position
    side = movement.cross(Vector((0, 0, 1)))
    if side.length == 0:
        side = to_target.cross(Vector((0, 0, 1)))
    if side.length == 0:
        return Vector((0, 0, 0))
    side.normalize()
    return side * math.sin(t * math.pi) * strength


def _smoothstep(t: float) -> float:
    return t * t * (3 - 2 * t)


def _smooth_camera_curves(camera: bpy.types.Object) -> None:
    if not camera.animation_data or not camera.animation_data.action:
        return
    for fcurve in camera.animation_data.action.fcurves:
        for point in fcurve.keyframe_points:
            point.interpolation = "BEZIER"
            point.easing = "EASE_IN_OUT"
