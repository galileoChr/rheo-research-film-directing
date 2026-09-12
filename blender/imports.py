from __future__ import annotations

from pathlib import Path

import bpy

from objects import make_material
from utils import radians_xyz, repo_root, vec3


def create_imports(imports: list[dict]) -> dict[str, bpy.types.Object]:
    imported_roots: dict[str, bpy.types.Object] = {}
    for spec in imports:
        root = append_blend_objects(spec)
        imported_roots[spec.get("id", root.name)] = root
    return imported_roots


def append_blend_objects(spec: dict) -> bpy.types.Object:
    source = Path(spec["path"])
    if not source.is_absolute():
        source = repo_root() / source
    if not source.exists():
        raise ValueError(f"Imported blend file not found: {source}")

    root = bpy.data.objects.new(spec.get("name", spec.get("id", source.stem)), None)
    bpy.context.scene.collection.objects.link(root)
    root.empty_display_type = "CUBE"
    root.empty_display_size = 1.5
    root.location = vec3(spec.get("position", (0, 0, 0)), f"{root.name}.position")
    root.rotation_euler = radians_xyz(spec.get("rotation", (0, 0, 0)), f"{root.name}.rotation")
    scale = spec.get("scale", (1, 1, 1))
    if isinstance(scale, (int, float)):
        root.scale = (float(scale), float(scale), float(scale))
    else:
        root.scale = tuple(float(value) for value in scale)

    with bpy.data.libraries.load(str(source), link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)

    material_mode = spec.get("material_mode")
    materials = _racetrack_materials() if material_mode == "neutral_racetrack" else {}
    for obj in data_to.objects:
        if obj is None:
            continue
        if obj.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        if obj.type == "MESH":
            obj.visible_shadow = True
        if obj.type in {"MESH", "CURVE"}:
            if material_mode == "neutral_racetrack":
                _apply_racetrack_material(obj, materials)

    return root


def _racetrack_materials() -> dict[str, bpy.types.Material]:
    return {
        "asphalt": make_material("Imported_Asphalt", (0.13, 0.125, 0.135, 1)),
        "dirt": make_material("Imported_Dirt_Infield", (0.68, 0.44, 0.24, 1)),
        "wall": make_material("Imported_Wall_Concrete", (0.74, 0.72, 0.76, 1)),
        "rail": make_material("Imported_Rail_Light", (0.88, 0.88, 0.92, 1)),
        "bleacher": make_material("Imported_Bleacher_Metal", (0.58, 0.59, 0.64, 1)),
    }


def _apply_racetrack_material(obj: bpy.types.Object, materials: dict[str, bpy.types.Material]) -> None:
    name = obj.name.lower()
    if "bleacher" in name:
        material = materials["bleacher"]
    elif "fence" in name or "rail" in name:
        material = materials["rail"]
    elif "wall" in name:
        material = materials["wall"]
    elif "plane" in name:
        material = materials["dirt"]
    else:
        material = materials["asphalt"]

    obj.data.materials.clear()
    obj.data.materials.append(material)
