from __future__ import annotations

import math

import bpy
from mathutils import Vector

from objects import make_surface_material


def create_architecture_scene(spec: dict | None) -> None:
    if not spec:
        return
    scene_type = spec.get("type")
    if scene_type == "moonlit_palace_balcony":
        _create_moonlit_palace_balcony(spec)
    else:
        raise ValueError(f"Unsupported architecture scene: {scene_type}")


def _create_moonlit_palace_balcony(spec: dict) -> None:
    stone = _stone_brick_material("Palace_Limestone_Blockwork")
    tower_stone = _rough_stone_material("Palace_Tower_Limestone")
    trim = make_surface_material("Palace_Cut_Stone", (0.46, 0.47, 0.49, 1), "concrete")
    terrace = make_surface_material("Palace_Terrace_Stone", (0.16, 0.17, 0.19, 1), "concrete")
    recess = make_surface_material("Palace_Arch_Interior", (0.009, 0.017, 0.045, 1), "metal")
    coat = make_surface_material("Solitary_Figure_Coat", (0.012, 0.018, 0.045, 1), "rubber")
    hair = make_surface_material("Solitary_Figure_Hair", (0.035, 0.05, 0.09, 1), "metal")

    floor_z = float(spec.get("floor_z", 2.0))
    outline = [
        (5.3, -13.5),
        (5.3, 20.0),
        (-5.0, 20.0),
        (-12.5, 17.0),
        (-18.0, 10.0),
        (-19.8, 1.0),
        (-18.0, -8.5),
        (-11.5, -14.0),
        (-2.5, -16.0),
    ]
    _create_balcony_deck(outline, floor_z, terrace, trim)
    _create_balustrade(outline[2:] + [outline[0]], floor_z, trim)
    _create_understructure(outline[3:], floor_z, stone)
    _create_facade(floor_z, stone, tower_stone, trim, recess)
    _create_solitary_figure((-7.3, 2.8, floor_z), coat, hair)


def _create_balcony_deck(outline: list[tuple[float, float]], floor_z: float, terrace: bpy.types.Material, trim: bpy.types.Material) -> None:
    mesh = bpy.data.meshes.new("Palace_Balcony_Deck_Mesh")
    mesh.from_pydata([(x, y, floor_z) for x, y in outline], [], [tuple(range(len(outline)))])
    mesh.update()
    deck = bpy.data.objects.new("Palace_Curved_Balcony_Deck", mesh)
    bpy.context.scene.collection.objects.link(deck)
    deck.data.materials.append(terrace)
    solidify = deck.modifiers.new("Balcony_Stone_Thickness", "SOLIDIFY")
    solidify.thickness = 1.1
    solidify.offset = -1.0

    _curve_from_points("Palace_Deck_Edge", [(x, y, floor_z + 0.06) for x, y in outline[2:]], trim, 0.1)


def _create_balustrade(points: list[tuple[float, float]], floor_z: float, material: bpy.types.Material) -> None:
    sampled = _sample_polyline(points, 0.82)
    for index, point in enumerate(sampled):
        x, y = point
        _add_cube(f"Baluster_Base_{index:03d}", (x, y, floor_z + 0.14), (0.36, 0.36, 0.18), material)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.105, depth=0.78, location=(x, y, floor_z + 0.62))
        baluster = bpy.context.object
        baluster.name = f"Stone_Baluster_{index:03d}"
        baluster.data.materials.append(material)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.17, location=(x, y, floor_z + 1.0))
        capital = bpy.context.object
        capital.name = f"Baluster_Capital_{index:03d}"
        capital.data.materials.append(material)

    rail_points = [(x, y, floor_z + 1.18) for x, y in points]
    _curve_from_points("Palace_Balustrade_Top_Rail", rail_points, material, 0.12)
    _curve_from_points("Palace_Balustrade_Lower_Rail", [(x, y, floor_z + 0.28) for x, y in points], material, 0.08)


def _create_understructure(points: list[tuple[float, float]], floor_z: float, material: bpy.types.Material) -> None:
    for index, (x, y) in enumerate(_sample_polyline(points, 4.8)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.42, depth=5.8, location=(x, y, floor_z - 3.8))
        support = bpy.context.object
        support.name = f"Balcony_Load_Bearing_Column_{index:02d}"
        support.data.materials.append(material)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.52, location=(x, y, floor_z - 0.9))
        capital = bpy.context.object
        capital.name = f"Balcony_Column_Capital_{index:02d}"
        capital.scale = (1, 1, 0.45)
        capital.data.materials.append(material)


def _create_facade(
    floor_z: float,
    stone: bpy.types.Material,
    tower_stone: bpy.types.Material,
    trim: bpy.types.Material,
    recess: bpy.types.Material,
) -> None:
    _add_cube("Palace_Main_Facade", (6.25, 3.0, floor_z + 6.4), (1.5, 36.0, 12.8), stone)
    _add_cube("Palace_Lower_Stone_Band", (5.35, 3.0, floor_z + 1.05), (0.35, 36.4, 0.45), trim)
    _add_cube("Palace_Mid_Stone_Band", (5.35, 3.0, floor_z + 6.55), (0.35, 36.4, 0.34), trim)
    _add_cube("Palace_Upper_Cornice", (5.25, 3.0, floor_z + 12.85), (0.65, 37.2, 0.72), trim)
    _add_cube("Palace_Parapet", (6.15, 3.0, floor_z + 13.65), (1.2, 36.8, 0.95), stone)

    for index, center_y in enumerate((-8.5, -1.0, 6.5, 14.0)):
        _create_arch_recess(index, center_y, floor_z + 1.1, 1.7, stone, trim, recess)

    for index, center_y in enumerate((-12.2, -4.75, 2.75, 10.25, 17.7)):
        _add_cube(f"Facade_Pilaster_{index:02d}", (5.28, center_y, floor_z + 7.0), (0.46, 0.62, 11.8), trim)
        _add_cube(f"Facade_Pilaster_Cap_{index:02d}", (5.06, center_y, floor_z + 12.45), (0.72, 0.9, 0.42), trim)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.45, depth=13.8, location=(6.25, 20.0, floor_z + 7.0))
    tower = bpy.context.object
    tower.name = "Palace_Round_Tower"
    tower.data.materials.append(tower_stone)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.85, depth=0.45, location=(6.25, 20.0, floor_z + 13.95))
    tower_cornice = bpy.context.object
    tower_cornice.name = "Palace_Round_Tower_Cornice"
    tower_cornice.data.materials.append(trim)


def _create_arch_recess(index: int, center_y: float, base_z: float, radius: float, stone: bpy.types.Material, trim: bpy.types.Material, recess: bpy.types.Material) -> None:
    inset_x = 5.47
    verts = [(inset_x, center_y - radius, base_z)]
    for step in range(17):
        theta = math.pi - math.pi * step / 16
        verts.append((inset_x, center_y + radius * math.cos(theta), base_z + radius * math.sin(theta)))
    mesh = bpy.data.meshes.new(f"Arch_Recess_{index:02d}_Mesh")
    mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
    mesh.update()
    inset = bpy.data.objects.new(f"Palace_Arch_Recess_{index:02d}", mesh)
    bpy.context.scene.collection.objects.link(inset)
    inset.data.materials.append(recess)

    _add_cube(f"Arch_Trim_Left_{index:02d}", (5.27, center_y - radius, base_z + radius * 0.5), (0.24, 0.26, radius), trim)
    _add_cube(f"Arch_Trim_Right_{index:02d}", (5.27, center_y + radius, base_z + radius * 0.5), (0.24, 0.26, radius), trim)
    arch_points = []
    for step in range(17):
        theta = math.pi - math.pi * step / 16
        arch_points.append((5.27, center_y + radius * math.cos(theta), base_z + radius * math.sin(theta)))
    _curve_from_points(f"Arch_Trim_Top_{index:02d}", arch_points, trim, 0.13)
    _add_cube(f"Arch_Sill_{index:02d}", (5.24, center_y, base_z + 0.08), (0.32, radius * 2.2, 0.22), trim)


def _create_solitary_figure(position: tuple[float, float, float], coat: bpy.types.Material, hair: bpy.types.Material) -> None:
    x, y, z = position
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.2, depth=1.35, location=(x, y, z + 0.78))
    body = bpy.context.object
    body.name = "Solitary_Figure_Coat"
    body.data.materials.append(coat)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.28, radius2=0.17, depth=0.62, location=(x, y, z + 0.31))
    lower = bpy.context.object
    lower.name = "Solitary_Figure_Coat_Tail"
    lower.data.materials.append(coat)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.2, location=(x, y, z + 1.58))
    head = bpy.context.object
    head.name = "Solitary_Figure_Head"
    head.data.materials.append(hair)
    for side in (-1, 1):
        _add_cube(f"Solitary_Figure_Arm_{side}", (x + side * 0.23, y + 0.02, z + 0.88), (0.09, 0.1, 0.82), coat, rotation=(0, side * 8, 0))


def _stone_brick_material(name: str) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.82
    brick = nodes.new(type="ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = (0.46, 0.465, 0.48, 1)
    brick.inputs["Color2"].default_value = (0.34, 0.35, 0.37, 1)
    brick.inputs["Mortar"].default_value = (0.16, 0.165, 0.18, 1)
    brick.inputs["Scale"].default_value = 5.5
    brick.inputs["Row Height"].default_value = 0.45
    bump = nodes.new(type="ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.035
    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(brick.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def _rough_stone_material(name: str) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.86
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 5.0
    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.31, 0.32, 0.35, 1)
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[1].color = (0.5, 0.51, 0.53, 1)
    bump = nodes.new(type="ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.045
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def _curve_from_points(name: str, points: list[tuple[float, float, float]], material: bpy.types.Material, bevel: float) -> bpy.types.Object:
    curve_data = bpy.data.curves.new(name, "CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 2
    curve_data.bevel_depth = bevel
    curve_data.bevel_resolution = 2
    spline = curve_data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coord in zip(spline.points, points):
        point.co = (*coord, 1.0)
    curve = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(curve)
    curve.data.materials.append(material)
    return curve


def _sample_polyline(points: list[tuple[float, float]], spacing: float) -> list[tuple[float, float]]:
    sampled = [points[0]]
    carry = 0.0
    for start, end in zip(points, points[1:]):
        start_v = Vector(start)
        end_v = Vector(end)
        direction = end_v - start_v
        length = direction.length
        if length == 0:
            continue
        direction.normalize()
        distance = spacing - carry
        while distance < length:
            point = start_v + direction * distance
            sampled.append((point.x, point.y))
            distance += spacing
        carry = max(0.0, distance - length)
    if (Vector(sampled[-1]) - Vector(points[-1])).length > spacing * 0.35:
        sampled.append(points[-1])
    return sampled


def _add_cube(name: str, location: tuple[float, float, float], dimensions: tuple[float, float, float], material: bpy.types.Material, rotation: tuple[float, float, float] = (0, 0, 0)) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1, location=location, rotation=tuple(math.radians(value) for value in rotation))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    return obj
