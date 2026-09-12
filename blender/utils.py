from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Iterable


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def fail(message: str, exit_code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(exit_code)


def seconds_to_frame(seconds: float, fps: int) -> int:
    return int(round(float(seconds) * int(fps)))


def vec3(values: Iterable[float], label: str) -> Vector:
    from mathutils import Vector

    data = list(values)
    if len(data) != 3:
        fail(f"{label} must be a 3-element list.")
    return Vector((float(data[0]), float(data[1]), float(data[2])))


def radians_xyz(degrees_xyz: Iterable[float], label: str) -> tuple[float, float, float]:
    values = list(degrees_xyz)
    if len(values) != 3:
        fail(f"{label} must be a 3-element rotation list.")
    return tuple(math.radians(float(value)) for value in values)


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
