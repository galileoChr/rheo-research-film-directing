from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from animation import apply_events
from architecture import create_architecture_scene
from camera import create_camera
from characters import create_placeholder_character
from imports import create_imports
from lighting import create_lighting
from objects import create_environment, create_props
from physics import create_physics_demo
from quant_viz import create_quant_visualization
from scene_loader import load_scene
from shots import apply_shots
from utils import ensure_parent, fail, repo_root
from vehicles import create_vehicle_scene


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a Blender scene from scene JSON.")
    parser.add_argument("--scene", default=str(repo_root() / "scenes" / "scene_001.json"))
    parser.add_argument("--output", default=str(repo_root() / "output" / "scene_001.blend"))
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for datablock_collection in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for datablock in list(datablock_collection):
            if datablock.users == 0:
                datablock_collection.remove(datablock)


def configure_scene(scene_spec: dict) -> None:
    scene_meta = scene_spec["scene"]
    fps = int(scene_meta["fps"])
    duration = float(scene_meta["duration_seconds"])
    resolution = scene_meta["resolution"]

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = int(round(duration * fps))
    scene.render.fps = fps
    scene.render.resolution_x = int(resolution["width"])
    scene.render.resolution_y = int(resolution["height"])
    scene.render.resolution_percentage = int(resolution["percentage"])
    scene.unit_settings.system = "METRIC"

    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            scene.render.engine = "BLENDER_WORKBENCH"

    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 32


def build(scene_path: Path, output_path: Path) -> None:
    scene_spec = load_scene(scene_path)
    clear_scene()
    configure_scene(scene_spec)

    try:
        create_environment(scene_spec["environment"])
        create_imports(scene_spec.get("imports", []))
        create_props(scene_spec.get("props", []))
        create_architecture_scene(scene_spec.get("architecture"))
        create_quant_visualization(scene_spec.get("quant_visualization"))
        vehicles = create_vehicle_scene(scene_spec)
    except ValueError as exc:
        fail(str(exc))

    create_lighting(scene_spec.get("lighting", {}))

    characters = {
        character["id"]: create_placeholder_character(character)
        for character in scene_spec["characters"]
    }
    scene_targets = {**characters, **vehicles}

    shot_cameras = apply_shots(scene_spec.get("shots", []), int(scene_spec["scene"]["fps"]), scene_targets)
    if shot_cameras:
        cameras = shot_cameras
    else:
        main_camera = create_camera(scene_spec["camera"], scene_targets)
        cameras = {main_camera.name: main_camera}

    apply_events(scene_spec["events"], int(scene_spec["scene"]["fps"]), characters, cameras)
    create_physics_demo(scene_spec.get("physics", {}), bpy.context.scene.frame_start, bpy.context.scene.frame_end)

    ensure_parent(output_path)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))
    print(f"Saved Blender scene: {output_path}")


def main() -> None:
    args = parse_args()
    build(Path(args.scene), Path(args.output))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(str(exc))
