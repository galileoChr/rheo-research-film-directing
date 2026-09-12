from __future__ import annotations

import math

import bpy

from camera import animate_camera_position
from characters import animate_character_path, animate_character_position
from utils import fail, seconds_to_frame


def apply_events(events: list[dict], fps: int, characters: dict[str, bpy.types.Object], cameras: dict[str, bpy.types.Object]) -> None:
    character_events = [event for event in events if "character" in event]
    camera_events = [event for event in events if "camera" in event]
    other_events = [event for event in events if "character" not in event and "camera" not in event]

    apply_character_events(character_events, fps, characters)
    apply_camera_events(camera_events, fps, characters, cameras)

    for event in other_events:
        fail(f"Event must reference either a character or camera: {event}")


def apply_character_events(events: list[dict], fps: int, characters: dict[str, bpy.types.Object]) -> None:
    planned_samples: dict[str, dict[int, tuple[float, float, float]]] = {
        character_id: {1: tuple(root.location)}
        for character_id, root in characters.items()
    }

    for event in sorted(events, key=lambda item: float(item["start_time"])):
        action = event["action"]
        start_frame = seconds_to_frame(event["start_time"], fps)
        end_frame = seconds_to_frame(event["end_time"], fps)

        character_id = event["character"]
        if character_id not in characters:
            fail(f"Unknown character referenced by event: {character_id}")
        if action != "move":
            fail(f"Unsupported character action: {action}")

        root = characters[character_id]
        path_keyframes = _character_path_keyframes(event, fps) if event.get("waypoints") else [(start_frame, event["from"]), (end_frame, event["to"])]
        collision_keyframes, samples = _apply_character_collision(character_id, root, path_keyframes, end_frame, characters, planned_samples)
        if len(collision_keyframes) > 2 or event.get("waypoints"):
            animate_character_path(root, collision_keyframes)
        else:
            animate_character_position(root, collision_keyframes[0][0], collision_keyframes[-1][0], collision_keyframes[0][1], collision_keyframes[-1][1])
        planned_samples[character_id].update(samples)


def apply_camera_events(events: list[dict], fps: int, characters: dict[str, bpy.types.Object], cameras: dict[str, bpy.types.Object]) -> None:
    for event in events:
        action = event["action"]
        start_frame = seconds_to_frame(event["start_time"], fps)
        end_frame = seconds_to_frame(event["end_time"], fps)

        camera_name = event["camera"]
        if camera_name not in cameras:
            fail(f"Unknown camera referenced by event: {camera_name}")
        if action != "move":
            fail(f"Unsupported camera action: {action}")
        animate_camera_position(cameras[camera_name], start_frame, end_frame, event["from"], event["to"], event.get("target"), characters)


def _character_path_keyframes(event: dict, fps: int) -> list[tuple[int, list[float]]]:
    keyframes: list[tuple[int, list[float]]] = [
        (seconds_to_frame(event["start_time"], fps), event["from"])
    ]

    waypoints = event.get("waypoints", [])
    for index, waypoint in enumerate(waypoints, start=1):
        if isinstance(waypoint, dict):
            if "time" not in waypoint or "position" not in waypoint:
                fail(f"Character waypoint must include time and position: {waypoint}")
            keyframes.append((seconds_to_frame(waypoint["time"], fps), waypoint["position"]))
        else:
            t = index / (len(waypoints) + 1)
            seconds = float(event["start_time"]) + (float(event["end_time"]) - float(event["start_time"])) * t
            keyframes.append((seconds_to_frame(seconds, fps), waypoint))

    keyframes.append((seconds_to_frame(event["end_time"], fps), event["to"]))
    keyframes.sort(key=lambda item: item[0])
    return keyframes


def _apply_character_collision(
    character_id: str,
    root: bpy.types.Object,
    keyframes: list[tuple[int, list[float]]],
    end_frame: int,
    characters: dict[str, bpy.types.Object],
    planned_samples: dict[str, dict[int, tuple[float, float, float]]],
) -> tuple[list[tuple[int, list[float]]], dict[int, tuple[float, float, float]]]:
    samples = _sample_path(keyframes)
    radius = float(root.get("collision_radius", 0.72))
    last_safe_frame = keyframes[0][0]
    last_safe_position = tuple(float(value) for value in keyframes[0][1])
    collision_with: str | None = None

    for frame in sorted(samples):
        position = samples[frame]
        if frame == keyframes[0][0]:
            continue
        for other_id, other_root in characters.items():
            if other_id == character_id:
                continue
            other_position = _position_at(planned_samples.get(other_id, {}), frame, tuple(other_root.location))
            min_distance = radius + float(other_root.get("collision_radius", 0.72))
            if _distance_xy(position, other_position) < min_distance:
                collision_with = other_id
                break
        if collision_with:
            break
        last_safe_frame = frame
        last_safe_position = position

    if not collision_with:
        return keyframes, samples

    held_samples = {
        frame: samples[frame] if frame <= last_safe_frame else last_safe_position
        for frame in range(keyframes[0][0], end_frame + 1)
    }
    print(f"Collision hold: {character_id} stops at frame {last_safe_frame} before contacting {collision_with}")
    compact_keyframes = [
        (frame, position)
        for frame, position in keyframes
        if frame < last_safe_frame
    ]
    compact_keyframes.append((last_safe_frame, list(last_safe_position)))
    compact_keyframes.append((end_frame, list(last_safe_position)))
    return compact_keyframes, held_samples


def _sample_path(keyframes: list[tuple[int, list[float]]]) -> dict[int, tuple[float, float, float]]:
    samples: dict[int, tuple[float, float, float]] = {}
    for index, (start_frame, start_position) in enumerate(keyframes[:-1]):
        end_frame, end_position = keyframes[index + 1]
        frame_span = max(1, end_frame - start_frame)
        for frame in range(start_frame, end_frame + 1):
            t = (frame - start_frame) / frame_span
            eased = t * t * (3 - 2 * t)
            samples[frame] = tuple(
                float(start_position[axis]) + (float(end_position[axis]) - float(start_position[axis])) * eased
                for axis in range(3)
            )
    return samples


def _position_at(samples: dict[int, tuple[float, float, float]], frame: int, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    if not samples:
        return fallback
    available = [sample_frame for sample_frame in samples if sample_frame <= frame]
    if not available:
        return fallback
    return samples[max(available)]


def _distance_xy(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])
