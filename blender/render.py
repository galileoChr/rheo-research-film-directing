from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from utils import ensure_parent, fail, repo_root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a previs animation from the open Blender file.")
    parser.add_argument("--output", default=str(repo_root() / "output" / "scene_001_preview.mp4"))
    parser.add_argument("--png-fallback-dir", default=str(repo_root() / "output" / "scene_001_preview_frames"))
    parser.add_argument("--still-frame", type=int, default=None)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def configure_fast_preview() -> None:
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            scene.render.engine = "BLENDER_WORKBENCH"

    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 16

    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1


def configure_mp4(output_path: Path) -> None:
    scene = bpy.context.scene
    scene.render.filepath = str(output_path)
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.audio_codec = "NONE"


def configure_png_sequence(frame_dir: Path) -> None:
    scene = bpy.context.scene
    frame_dir.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(frame_dir / "frame_")
    scene.render.image_settings.file_format = "PNG"


def render_animation(output_path: Path, png_fallback_dir: Path) -> None:
    ensure_parent(output_path)
    configure_fast_preview()
    try:
        configure_mp4(output_path)
        bpy.ops.render.render(animation=True)
        print(f"Rendered preview video: {output_path}")
    except Exception as exc:
        print(f"MP4 render failed, rendering PNG sequence instead: {exc}", file=sys.stderr)
        configure_png_sequence(png_fallback_dir)
        bpy.ops.render.render(animation=True)
        print(f"Rendered PNG sequence: {png_fallback_dir}")


def render_still(frame: int, output_path: Path) -> None:
    configure_fast_preview()
    still_path = output_path.with_suffix(".png")
    ensure_parent(still_path)
    bpy.context.scene.frame_set(frame)
    bpy.context.scene.render.filepath = str(still_path)
    bpy.context.scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print(f"Rendered still frame {frame}: {still_path}")


def main() -> None:
    args = parse_args()
    output_path = Path(args.output)
    if args.still_frame is not None:
        render_still(args.still_frame, output_path)
    else:
        render_animation(output_path, Path(args.png_fallback_dir))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(str(exc))
