from __future__ import annotations

import math
from pathlib import Path

import bpy

from utils import radians_xyz, repo_root, vec3


def make_material(name: str, color: tuple[float, float, float, float]) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    return material


def make_surface_material(
    name: str,
    color: tuple[float, float, float, float],
    profile: str | None = None,
) -> bpy.types.Material:
    """Create a small set of repeatable procedural materials for previs surfaces."""
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if not bsdf:
        return material

    presets = {
        "asphalt": (0.0, 0.76, 7.5, 0.16, 0.18),
        "concrete": (0.0, 0.74, 4.0, 0.1, 0.12),
        "grass": (0.0, 0.88, 3.2, 0.18, 0.13),
        "sand": (0.0, 0.92, 2.4, 0.1, 0.1),
        "metal": (0.72, 0.26, 18.0, 0.07, 0.06),
        "paint": (0.2, 0.28, 36.0, 0.025, 0.08),
        "rubber": (0.0, 0.58, 24.0, 0.08, 0.08),
    }
    metallic, roughness, noise_scale, bump_strength, bump_distance = presets.get(profile or "", (0.0, 0.65, 0.0, 0.0, 0.0))
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if noise_scale:
        noise = nodes.new(type="ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 5.0
        bump = nodes.new(type="ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_distance
        material.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        material.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def color_rgba(values, default=(0.48, 0.47, 0.44)) -> tuple[float, float, float, float]:
    color = values or default
    return (float(color[0]), float(color[1]), float(color[2]), 1)


def create_ground_plane(size: float = 10.0, color=None) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "Stage_Ground"
    ground.data.materials.append(make_material("Ground_Matte_Warm_Grey", color_rgba(color)))
    return ground


def create_simple_room(width: float = 8.0, depth: float = 6.5, height: float = 3.6, floor_size: float = 10.0) -> list[bpy.types.Object]:
    objects: list[bpy.types.Object] = []
    wall_material = make_material("Room_Walls_Soft_Grey", (0.64, 0.66, 0.67, 1))

    wall_specs = [
        ("Room_Back_Wall", (0, depth / 2, height / 2), (width, 0.12, height)),
        ("Room_Left_Wall", (-width / 2, 0, height / 2), (0.12, depth, height)),
        ("Room_Right_Wall", (width / 2, 0, height / 2), (0.12, depth, height))
    ]

    for name, location, scale in wall_specs:
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        wall = bpy.context.object
        wall.name = name
        wall.dimensions = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        wall.data.materials.append(wall_material)
        objects.append(wall)

    return objects


def create_wide_room(environment: dict) -> None:
    floor_size = float(environment.get("floor_size", 16))
    width = float(environment.get("width", 14))
    depth = float(environment.get("depth", 12))
    height = float(environment.get("height", 4.2))
    create_ground_plane(floor_size, environment.get("floor_color"))
    create_simple_room(width=width, depth=depth, height=height, floor_size=floor_size)
    _create_floor_grid(floor_size)


def create_open_stage(environment: dict) -> None:
    floor_size = float(environment.get("floor_size", 28))
    ground = create_ground_plane(floor_size, environment.get("floor_color", (0.22, 0.27, 0.24)))
    profile = environment.get("floor_material")
    if profile:
        ground.data.materials.clear()
        ground.data.materials.append(make_surface_material("Stage_Ground_Surface", color_rgba(environment.get("floor_color")), profile))
    if environment.get("grid", False):
        _create_floor_grid(floor_size)


def _create_floor_grid(size: float) -> None:
    grid_material = make_material("Floor_Blocking_Grid_Dark", (0.18, 0.18, 0.18, 1))
    half = int(size // 2)
    for index in range(-half, half + 1):
        for name, location, dimensions in (
            (f"Grid_X_{index}", (0, index, 0.006), (size, 0.018, 0.018)),
            (f"Grid_Y_{index}", (index, 0, 0.007), (0.018, size, 0.018)),
        ):
            bpy.ops.mesh.primitive_cube_add(size=1, location=location)
            line = bpy.context.object
            line.name = name
            line.dimensions = dimensions
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            line.data.materials.append(grid_material)


def create_prop(prop: dict) -> bpy.types.Object:
    primitive = prop.get("primitive", "cube")
    name = prop.get("name", prop.get("id", "Scene_Prop"))
    location = vec3(prop.get("position", (0, 0, 0)), f"{name}.position")
    rotation = radians_xyz(prop.get("rotation", (0, 0, 0)), f"{name}.rotation")
    material = make_surface_material(
        f"{name}_Material",
        color_rgba(prop.get("color"), (0.55, 0.55, 0.55)),
        prop.get("material_profile"),
    )

    if primitive == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1, location=location, rotation=rotation)
    elif primitive == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1, location=location, rotation=rotation)
    elif primitive == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.5, location=location, rotation=rotation)
    elif primitive == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.5, radius2=0.12, depth=1, location=location, rotation=rotation)
    elif primitive == "image_backdrop":
        return create_image_backdrop(prop)
    else:
        raise ValueError(f"Unsupported prop primitive: {primitive}")

    obj = bpy.context.object
    obj.name = name
    obj.dimensions = tuple(float(value) for value in prop.get("scale", (1, 1, 1)))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    return obj


def create_image_backdrop(prop: dict) -> bpy.types.Object:
    name = prop.get("name", prop.get("id", "Image_Backdrop"))
    image_path = Path(prop["image_path"])
    if not image_path.is_absolute():
        image_path = repo_root() / image_path
    if not image_path.exists():
        raise ValueError(f"Backdrop image not found: {image_path}")

    location = vec3(prop.get("position", (0, 20, 8)), f"{name}.position")
    width, height = (float(value) for value in prop.get("scale", (64, 36)))
    bpy.ops.mesh.primitive_plane_add(size=2, location=location, rotation=(math.radians(90), 0, 0))
    backdrop = bpy.context.object
    backdrop.name = name
    backdrop.scale = (width * 0.5, height * 0.5, 1)

    material = bpy.data.materials.new(f"{name}_Image_Material")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    for node in list(nodes):
        nodes.remove(node)
    output = nodes.new(type="ShaderNodeOutputMaterial")
    emission = nodes.new(type="ShaderNodeEmission")
    texture = nodes.new(type="ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(image_path), check_existing=True)
    emission.inputs["Strength"].default_value = float(prop.get("emission_strength", 0.45))
    links.new(texture.outputs["Color"], emission.inputs["Color"])
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    backdrop.data.materials.append(material)
    return backdrop


def create_props(props: list[dict]) -> None:
    return [create_prop(prop) for prop in props]


def create_environment(environment: dict) -> None:
    environment_type = environment.get("type", "simple_room")
    if environment_type == "simple_room":
        create_ground_plane(environment.get("floor_size", 10), environment.get("floor_color"))
        create_simple_room()
    elif environment_type == "wide_room":
        create_wide_room(environment)
    elif environment_type == "open_stage":
        create_open_stage(environment)
    else:
        raise ValueError(f"Unsupported environment type: {environment_type}")
