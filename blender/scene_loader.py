from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from utils import fail


def load_scene(path: str | Path) -> dict[str, Any]:
    scene_path = Path(path)
    if not scene_path.exists():
        fail(f"Scene JSON not found: {scene_path}")

    try:
        with scene_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        fail(f"Scene JSON is invalid: {scene_path} ({exc})")

    validate_scene(data, scene_path)
    return data


def validate_scene(data: dict[str, Any], scene_path: Path) -> None:
    for key in ("scene", "environment", "characters", "camera", "events"):
        if key not in data:
            fail(f"Scene JSON missing required section '{key}' in {scene_path}")

    scene = data["scene"]
    for key in ("id", "fps", "duration_seconds", "resolution"):
        if key not in scene:
            fail(f"Scene metadata missing required field '{key}'")

    resolution = scene["resolution"]
    for key in ("width", "height", "percentage"):
        if key not in resolution:
            fail(f"Scene resolution missing required field '{key}'")

    seen_ids: set[str] = set()
    for character in data["characters"]:
        for key in ("id", "name", "position", "rotation"):
            if key not in character:
                fail(f"Character is missing required field '{key}'")
        if character["id"] in seen_ids:
            fail(f"Duplicate character id: {character['id']}")
        seen_ids.add(character["id"])

    camera = data["camera"]
    for key in ("name", "lens_mm", "start_position", "target"):
        if key not in camera:
            fail(f"Camera is missing required field '{key}'")

    for event in data["events"]:
        for key in ("start_time", "end_time", "action"):
            if key not in event:
                fail(f"Event is missing required field '{key}'")
        if float(event["end_time"]) < float(event["start_time"]):
            fail(f"Event ends before it starts: {event}")
