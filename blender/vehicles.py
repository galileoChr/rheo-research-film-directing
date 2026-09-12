from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector

from objects import color_rgba, make_material, make_surface_material
from utils import radians_xyz, repo_root, seconds_to_frame, vec3


def create_vehicle_scene(scene_spec: dict) -> dict[str, bpy.types.Object]:
    track_spec = scene_spec.get("track")
    vehicles = scene_spec.get("vehicles", [])
    if not track_spec and not vehicles:
        return {}

    track = TrackPath(track_spec or {})
    if track_spec and track_spec.get("visible", True):
        create_race_track(track_spec, track)

    roots: dict[str, bpy.types.Object] = {}
    fps = int(scene_spec["scene"]["fps"])
    for vehicle_spec in vehicles:
        if vehicle_spec.get("type", "motorcycle") != "motorcycle":
            raise ValueError(f"Unsupported vehicle type: {vehicle_spec.get('type')}")
        root = create_motorcycle(vehicle_spec, track)
        roots[vehicle_spec["id"]] = root
        animate_motorcycle(root, vehicle_spec, track, fps)
    return roots


class TrackPath:
    def __init__(self, spec: dict):
        source_curve = spec.get("source_curve")
        if source_curve:
            control_points, source_closed = _points_from_curve(source_curve)
            self.closed = bool(spec.get("closed", source_closed))
        else:
            raw_points = spec.get("points") or [
                [0, -8, 0],
                [8, -5, 0],
                [10, 3, 0],
                [4, 9, 0],
                [-7, 7, 0],
                [-10, -2, 0],
            ]
            control_points = [vec3(point, "track.points") for point in raw_points]
            self.closed = bool(spec.get("closed", True))
        if len(control_points) < 3:
            raise ValueError("Track needs at least three points.")

        height_offset = float(spec.get("height_offset", 0.0))
        if height_offset:
            control_points = [point + Vector((0, 0, height_offset)) for point in control_points]

        resolution = max(1, int(spec.get("curve_resolution", 1)))
        self.points = _catmull_rom_path(control_points, resolution, self.closed) if resolution > 1 else control_points
        self.segments: list[tuple[Vector, Vector, float]] = []
        self.total_length = 0.0
        last_index = len(self.points) if self.closed else len(self.points) - 1
        for index in range(last_index):
            start = self.points[index]
            end = self.points[(index + 1) % len(self.points)]
            length = (end - start).length
            if length > 0:
                self.segments.append((start, end, length))
                self.total_length += length

    def sample(self, distance: float, lane_offset: float = 0.0) -> tuple[Vector, Vector, float]:
        if self.total_length <= 0:
            return self.points[0], Vector((0, 1, 0)), 0.0

        wrapped_distance = distance % self.total_length if self.closed else max(0.0, min(distance, self.total_length))
        cursor = 0.0
        for index, (start, end, length) in enumerate(self.segments):
            if wrapped_distance <= cursor + length or index == len(self.segments) - 1:
                t = (wrapped_distance - cursor) / length
                position = start.lerp(end, t)
                tangent = (end - start).normalized()
                side = Vector((-tangent.y, tangent.x, 0))
                position += side * lane_offset
                turn = self.turn_amount(index)
                return position, tangent, turn
            cursor += length

        return self.points[-1], Vector((0, 1, 0)), 0.0

    def turn_amount(self, index: int) -> float:
        previous_segment = self.segments[index - 1]
        current_segment = self.segments[index]
        previous = (previous_segment[1] - previous_segment[0]).normalized()
        current = (current_segment[1] - current_segment[0]).normalized()
        return previous.x * current.y - previous.y * current.x


def _points_from_curve(curve_name: str) -> tuple[list[Vector], bool]:
    curve = bpy.data.objects.get(curve_name)
    if not curve:
        lowered_name = curve_name.lower()
        curve = next((obj for obj in bpy.context.scene.objects if obj.type == "CURVE" and obj.name.lower() == lowered_name), None)
    if not curve or curve.type != "CURVE":
        raise ValueError(f"Track source curve not found: {curve_name}")

    points: list[Vector] = []
    closed = False
    for spline in curve.data.splines:
        closed = closed or bool(spline.use_cyclic_u)
        if spline.bezier_points:
            for point in spline.bezier_points:
                points.append(curve.matrix_world @ point.co)
        else:
            for point in spline.points:
                points.append(curve.matrix_world @ point.co.to_3d())

    return _dedupe_nearby_points(points), closed


def _dedupe_nearby_points(points: list[Vector]) -> list[Vector]:
    deduped: list[Vector] = []
    for point in points:
        if not deduped or (point - deduped[-1]).length > 0.001:
            deduped.append(point)
    if len(deduped) > 1 and (deduped[0] - deduped[-1]).length <= 0.001:
        deduped.pop()
    return deduped


def _catmull_rom_path(points: list[Vector], resolution: int, closed: bool) -> list[Vector]:
    sampled: list[Vector] = []
    segment_count = len(points) if closed else len(points) - 1
    for index in range(segment_count):
        p0 = points[index - 1] if index > 0 else (points[-1] if closed else points[index])
        p1 = points[index]
        p2 = points[(index + 1) % len(points)]
        p3 = points[(index + 2) % len(points)] if closed or index + 2 < len(points) else p2
        for step in range(resolution):
            sampled.append(_catmull_rom_point(p0, p1, p2, p3, step / resolution))
    if not closed:
        sampled.append(points[-1])
    return sampled


def _catmull_rom_point(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    t2 = t * t
    t3 = t2 * t
    return (p1 * 2.0 + (p2 - p0) * t + (p0 * 2.0 - p1 * 5.0 + p2 * 4.0 - p3) * t2 + (-p0 + p1 * 3.0 - p2 * 3.0 + p3) * t3) * 0.5


def create_race_track(spec: dict, track: TrackPath) -> None:
    width = float(spec.get("width", 3.0))
    road_material = make_surface_material("Track_Asphalt_Matte", color_rgba(spec.get("road_color"), (0.055, 0.06, 0.06)), "asphalt")
    curb_red = make_surface_material("Track_Curb_Red", (0.9, 0.08, 0.06, 1), "paint")
    curb_white = make_surface_material("Track_Curb_White", (0.9, 0.9, 0.84, 1), "paint")
    rail_material = make_surface_material("Track_Rail_Dark", (0.08, 0.085, 0.09, 1), "metal")
    support_material = make_surface_material("Track_Support_Concrete", color_rgba(spec.get("support_color"), (0.5, 0.52, 0.52)), "concrete")

    left_vertices: list[Vector] = []
    right_vertices: list[Vector] = []
    for index, point in enumerate(track.points):
        previous = track.points[index - 1]
        next_point = track.points[(index + 1) % len(track.points)] if track.closed or index < len(track.points) - 1 else point
        tangent = (next_point - previous).normalized()
        side = Vector((-tangent.y, tangent.x, 0))
        left_vertices.append(point + side * (width * 0.5))
        right_vertices.append(point - side * (width * 0.5))

    vertices = [tuple(vertex) for vertex in left_vertices + right_vertices]
    faces = []
    last_index = len(track.points) if track.closed else len(track.points) - 1
    for index in range(last_index):
        next_index = (index + 1) % len(track.points)
        faces.append((index, next_index, len(track.points) + next_index, len(track.points) + index))

    mesh = bpy.data.meshes.new("Race_Track_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    road = bpy.data.objects.new("Race_Track_Asphalt", mesh)
    bpy.context.scene.collection.objects.link(road)
    road.data.materials.append(road_material)

    _create_track_edges(track, width, curb_red, curb_white)
    _create_start_finish(track)
    if spec.get("barriers", True):
        _create_guard_rails(track, width, rail_material)
    if spec.get("supports", False):
        _create_track_supports(track, width, support_material, spec)
    if spec.get("collision", {}).get("enabled", False):
        _create_track_collision_meshes(track, width, road, spec["collision"])


def _create_track_collision_meshes(track: TrackPath, width: float, road: bpy.types.Object, collision_spec: dict) -> None:
    """Create passive colliders separately from the visual geometry for later simulation work."""
    collection = bpy.data.collections.new("Collision_Meshes")
    bpy.context.scene.collection.children.link(collection)
    debug_visible = bool(collision_spec.get("debug_visible", True))

    road_collider = road.copy()
    road_collider.data = road.data.copy()
    road_collider.name = "COLLIDER_Road_Surface"
    road_collider.location.z -= float(collision_spec.get("road_offset", 0.035))
    bpy.context.scene.collection.objects.link(road_collider)
    _add_passive_collider(road_collider, "MESH")
    _move_to_collection(road_collider, collection)
    road_collider.display_type = "WIRE"
    road_collider.show_wire = debug_visible
    road_collider.show_all_edges = debug_visible
    road_collider.color = (0.08, 0.8, 1.0, 1.0)
    road_collider.hide_render = True

    barrier_height = float(collision_spec.get("barrier_height", 0.86))
    barrier_thickness = float(collision_spec.get("barrier_thickness", 0.16))
    for segment_index, (start, end, length) in enumerate(track.segments):
        tangent = (end - start).normalized()
        side = Vector((-tangent.y, tangent.x, 0))
        yaw = math.atan2(tangent.y, tangent.x)
        pieces = max(1, int(length // 4.0))
        for piece in range(pieces):
            center = start.lerp(end, (piece + 0.5) / pieces)
            for edge_side in (-1, 1):
                bpy.ops.mesh.primitive_cube_add(
                    size=1,
                    location=center + side * edge_side * (width * 0.75) + Vector((0, 0, barrier_height * 0.5)),
                    rotation=(0, 0, yaw),
                )
                collider = bpy.context.object
                collider.name = f"COLLIDER_Barrier_{segment_index:02d}_{piece:02d}_{'L' if edge_side < 0 else 'R'}"
                collider.dimensions = (length / pieces + 0.05, barrier_thickness, barrier_height)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                _add_passive_collider(collider, "BOX")
                _move_to_collection(collider, collection)
                collider.display_type = "WIRE"
                collider.show_wire = debug_visible
                collider.show_all_edges = debug_visible
                collider.color = (1.0, 0.42, 0.05, 1.0)
                collider.hide_render = True


def _move_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    for current_collection in list(obj.users_collection):
        current_collection.objects.unlink(obj)
    collection.objects.link(obj)


def _add_passive_collider(obj: bpy.types.Object, collision_shape: str) -> None:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.rigidbody.object_add()
    obj.rigid_body.type = "PASSIVE"
    obj.rigid_body.collision_shape = collision_shape
    obj.rigid_body.friction = 0.82
    obj.rigid_body.restitution = 0.08
    obj.select_set(False)


def _create_track_edges(track: TrackPath, width: float, red: bpy.types.Material, white: bpy.types.Material) -> None:
    for index, (start, end, length) in enumerate(track.segments):
        tangent = (end - start).normalized()
        side = Vector((-tangent.y, tangent.x, 0))
        yaw = math.atan2(tangent.y, tangent.x)
        pieces = max(1, int(length // 1.4))
        for piece in range(pieces):
            t = (piece + 0.5) / pieces
            center = start.lerp(end, t)
            material = red if (piece + index) % 2 == 0 else white
            for edge_side in (-1, 1):
                bpy.ops.mesh.primitive_cube_add(size=1, location=center + side * edge_side * (width * 0.55) + Vector((0, 0, 0.035)), rotation=(0, 0, yaw))
                curb = bpy.context.object
                curb.name = "Track_Curb"
                curb.dimensions = (1.05, 0.16, 0.07)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                curb.data.materials.append(material)


def _create_start_finish(track: TrackPath) -> None:
    start, end, _length = track.segments[0]
    tangent = (end - start).normalized()
    yaw = math.atan2(tangent.y, tangent.x) + math.radians(90)
    bpy.ops.mesh.primitive_cube_add(size=1, location=start + tangent * 0.9 + Vector((0, 0, 0.045)), rotation=(0, 0, yaw))
    stripe = bpy.context.object
    stripe.name = "Start_Finish_Stripe"
    stripe.dimensions = (3.4, 0.16, 0.035)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    stripe.data.materials.append(make_material("Start_Finish_White", (0.95, 0.95, 0.9, 1)))


def _create_guard_rails(track: TrackPath, width: float, material: bpy.types.Material) -> None:
    for start, end, length in track.segments:
        tangent = (end - start).normalized()
        side = Vector((-tangent.y, tangent.x, 0))
        yaw = math.atan2(tangent.y, tangent.x)
        pieces = max(1, int(length // 3.0))
        for piece in range(pieces):
            t = (piece + 0.5) / pieces
            center = start.lerp(end, t)
            for edge_side in (-1, 1):
                bpy.ops.mesh.primitive_cube_add(size=1, location=center + side * edge_side * (width * 0.78) + Vector((0, 0, 0.42)), rotation=(0, 0, yaw))
                rail = bpy.context.object
                rail.name = "Track_Guard_Rail"
                rail.dimensions = (2.2, 0.12, 0.18)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                rail.data.materials.append(material)


def _create_track_supports(track: TrackPath, width: float, material: bpy.types.Material, spec: dict) -> None:
    stride = max(1, int(spec.get("support_stride", 6)))
    min_height = float(spec.get("support_min_height", 0.65))
    radius = float(spec.get("support_radius", 0.16))
    for index, point in enumerate(track.points):
        if index % stride != 0 or point.z < min_height:
            continue
        previous = track.points[index - 1]
        next_point = track.points[(index + 1) % len(track.points)] if track.closed or index < len(track.points) - 1 else point
        tangent = (next_point - previous).normalized()
        side = Vector((-tangent.y, tangent.x, 0))
        for offset in (-width * 0.32, width * 0.32):
            top = point + side * offset + Vector((0, 0, -0.08))
            height = max(0.1, top.z)
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=height, location=(top.x, top.y, height * 0.5))
            column = bpy.context.object
            column.name = "Track_Elevated_Support"
            column.data.materials.append(material)
        if index % (stride * 2) == 0:
            center = point + Vector((0, 0, -0.08))
            yaw = math.atan2(tangent.y, tangent.x)
            bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0, 0, yaw))
            beam = bpy.context.object
            beam.name = "Track_Cross_Beam"
            beam.dimensions = (0.22, width * 0.9, 0.14)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            beam.data.materials.append(material)


def create_motorcycle(spec: dict, track: TrackPath) -> bpy.types.Object:
    if spec.get("asset_path"):
        return _create_imported_motorcycle(spec, track)

    model_scale = float(spec.get("model_scale", 1.0))
    root = bpy.data.objects.new(spec.get("name", spec["id"]), None)
    bpy.context.scene.collection.objects.link(root)
    root.name = spec.get("name", spec["id"])
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 0.9 * model_scale

    body_color = color_rgba(spec.get("color"), (0.86, 0.05, 0.04))
    accent_color = color_rgba(spec.get("accent_color"), (0.98, 0.86, 0.1))
    body = make_surface_material(f"{root.name}_Paint", body_color, "paint")
    accent = make_surface_material(f"{root.name}_Accent", accent_color, "paint")
    tire = make_surface_material(f"{root.name}_Tire_Rubber", (0.005, 0.005, 0.005, 1), "rubber")
    metal = make_surface_material(f"{root.name}_Metal", (0.48, 0.5, 0.52, 1), "metal")
    glass = make_surface_material(f"{root.name}_Glass", (0.55, 0.82, 1.0, 1), "metal")

    wheel_radius = float(spec.get("wheel_radius", 0.46)) * model_scale
    front_wheel = _add_wheel("Front_Wheel", (0, 1.18 * model_scale, wheel_radius), wheel_radius, tire, metal, root)
    rear_wheel = _add_wheel("Rear_Wheel", (0, -1.08 * model_scale, wheel_radius), wheel_radius, tire, metal, root)
    root["front_wheel"] = front_wheel.name
    root["rear_wheel"] = rear_wheel.name
    root["wheel_radius"] = wheel_radius

    _add_cube("Main_Fairing", _scaled_tuple((0, 0.22, 0.94), model_scale), _scaled_tuple((0.48, 1.35, 0.42), model_scale), (8, 0, 0), body, root)
    _add_cube("Seat", _scaled_tuple((0, -0.56, 1.18), model_scale), _scaled_tuple((0.44, 0.82, 0.18), model_scale), (-8, 0, 0), tire, root)
    _add_cube("Tank", _scaled_tuple((0, 0.06, 1.24), model_scale), _scaled_tuple((0.52, 0.72, 0.32), model_scale), (0, 0, 0), accent, root)
    _add_cube("Tail", _scaled_tuple((0, -1.16, 1.05), model_scale), _scaled_tuple((0.34, 0.54, 0.25), model_scale), (-14, 0, 0), body, root)
    _add_cube("Front_Fork_Left", _scaled_tuple((-0.22, 0.95, 0.86), model_scale), _scaled_tuple((0.055, 0.16, 0.9), model_scale), (-18, 0, 0), metal, root)
    _add_cube("Front_Fork_Right", _scaled_tuple((0.22, 0.95, 0.86), model_scale), _scaled_tuple((0.055, 0.16, 0.9), model_scale), (-18, 0, 0), metal, root)
    _add_cube("Swingarm", _scaled_tuple((0, -0.62, 0.66), model_scale), _scaled_tuple((0.14, 0.9, 0.08), model_scale), (0, 0, 0), metal, root)
    _add_cube("Handlebar", _scaled_tuple((0, 1.07, 1.43), model_scale), _scaled_tuple((0.92, 0.06, 0.06), model_scale), (0, 0, 0), metal, root)
    _add_cube("Exhaust", _scaled_tuple((0.34, -0.72, 0.72), model_scale), _scaled_tuple((0.11, 0.96, 0.11), model_scale), (0, 0, 0), metal, root)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.16 * model_scale, location=_scaled_tuple((0, 1.02, 1.18), model_scale))
    headlight = bpy.context.object
    headlight.name = f"{root.name}_Headlight"
    headlight.scale = (1.0, 0.34, 0.48)
    headlight.parent = root
    headlight.data.materials.append(glass)

    start_distance = float(spec.get("start_progress", 0.0))
    start_position, tangent, _turn = track.sample(start_distance, float(spec.get("lane_offset", 0.0)))
    root.location = start_position
    root.rotation_euler = (_pitch_for_forward_y(tangent), 0, _yaw_for_forward_y(tangent))
    return root


def _create_imported_motorcycle(spec: dict, track: TrackPath) -> bpy.types.Object:
    root = bpy.data.objects.new(spec.get("name", spec["id"]), None)
    bpy.context.scene.collection.objects.link(root)
    root.name = spec.get("name", spec["id"])
    root.empty_display_type = "ARROWS"

    source = Path(spec["asset_path"])
    if not source.is_absolute():
        source = repo_root() / source
    if not source.exists():
        raise ValueError(f"Motorcycle model not found: {source}")

    imported = _import_obj_parts(
        source,
        str(spec.get("import_forward_axis", "NEGATIVE_Z")),
        str(spec.get("import_up_axis", "Y")),
    )
    if not imported:
        raise ValueError(f"Motorcycle model imported no mesh objects: {source}")

    for obj in imported:
        obj.name = f"{root.name}_{obj.name}"
    _apply_imported_motorcycle_materials(root, imported, spec)

    model_min, model_max = _bounds_for_objects(imported)
    model_origin = Vector((
        (model_min.x + model_max.x) * 0.5,
        (model_min.y + model_max.y) * 0.5,
        model_min.z,
    ))
    _translate_mesh_vertices(imported, -model_origin)

    normalized_min, normalized_max = _bounds_for_objects(imported)
    target_length = float(spec.get("target_length", 1.7)) * float(spec.get("model_scale", 1.0))
    native_length = max(0.001, normalized_max.y - normalized_min.y)
    root_scale = target_length / native_length
    root.scale = (root_scale, root_scale, root_scale)
    root.empty_display_size = max(0.2, target_length * 0.45)

    front_parts = _parts_matching(imported, ("tyre_f", "wheel_f"))
    rear_parts = _parts_matching(imported, ("tyre_b", "wheel_b"))
    front_wheel, front_radius = _create_wheel_pivot(root, "Front_Wheel", front_parts)
    rear_wheel, rear_radius = _create_wheel_pivot(root, "Rear_Wheel", rear_parts)
    for obj in imported:
        if obj.parent is None:
            obj.parent = root

    root["front_wheel"] = front_wheel.name
    root["rear_wheel"] = rear_wheel.name
    root["wheel_radius"] = max(front_radius, rear_radius, 0.35) * root_scale

    start_distance = float(spec.get("start_progress", 0.0))
    start_position, tangent, _turn = track.sample(start_distance, float(spec.get("lane_offset", 0.0)))
    root.location = start_position
    root.rotation_euler = (_pitch_for_forward_y(tangent), 0, _yaw_for_forward_y(tangent))
    return root


def _import_obj_parts(source: Path, forward_axis: str, up_axis: str) -> list[bpy.types.Object]:
    before = set(bpy.context.scene.objects)
    bpy.ops.wm.obj_import(
        filepath=str(source),
        use_split_objects=True,
        use_split_groups=True,
        forward_axis=forward_axis,
        up_axis=up_axis,
    )
    imported = [obj for obj in bpy.context.scene.objects if obj not in before and obj.type == "MESH"]
    for obj in imported:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return imported


def _apply_imported_motorcycle_materials(root: bpy.types.Object, objects: list[bpy.types.Object], spec: dict) -> None:
    if not spec.get("procedural_materials", False):
        return

    paint = _make_principled_material(
        f"{root.name}_Procedural_Paint",
        color_rgba(spec.get("paint_color", spec.get("color")), (0.12, 0.015, 0.01)),
        metallic=float(spec.get("paint_metallic", 0.18)),
        roughness=float(spec.get("paint_roughness", 0.34)),
        noise_scale=float(spec.get("paint_noise_scale", 36.0)),
        bump_strength=float(spec.get("paint_bump_strength", 0.025)),
    )
    rider = _make_principled_material(
        f"{root.name}_Rider_Suit",
        color_rgba(spec.get("rider_color"), (0.11, 0.105, 0.1)),
        metallic=0.0,
        roughness=0.62,
        noise_scale=52.0,
        bump_strength=0.05,
    )

    for obj in objects:
        lower_name = obj.name.lower()
        material = rider if any(token in lower_name for token in ("biker", "rider", "boi")) else paint
        obj.data.materials.clear()
        obj.data.materials.append(material)


def _make_principled_material(
    name: str,
    color: tuple[float, float, float, float],
    *,
    metallic: float,
    roughness: float,
    noise_scale: float,
    bump_strength: float,
) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        if "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = color
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness

        noise = nodes.new(type="ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 9.0
        noise.inputs["Roughness"].default_value = 0.58
        bump = nodes.new(type="ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.12
        material.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        material.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def _bounds_for_objects(objects: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    minimum = Vector((math.inf, math.inf, math.inf))
    maximum = Vector((-math.inf, -math.inf, -math.inf))
    for obj in objects:
        if obj.type != "MESH":
            continue
        for vertex in obj.data.vertices:
            coord = obj.matrix_world @ vertex.co
            minimum.x = min(minimum.x, coord.x)
            minimum.y = min(minimum.y, coord.y)
            minimum.z = min(minimum.z, coord.z)
            maximum.x = max(maximum.x, coord.x)
            maximum.y = max(maximum.y, coord.y)
            maximum.z = max(maximum.z, coord.z)
    return minimum, maximum


def _translate_mesh_vertices(objects: list[bpy.types.Object], offset: Vector) -> None:
    for obj in objects:
        if obj.type != "MESH":
            continue
        for vertex in obj.data.vertices:
            vertex.co += offset
        obj.data.update()


def _parts_matching(objects: list[bpy.types.Object], names: tuple[str, ...]) -> list[bpy.types.Object]:
    return [obj for obj in objects if any(name in obj.name.lower() for name in names)]


def _create_wheel_pivot(root: bpy.types.Object, name: str, parts: list[bpy.types.Object]) -> tuple[bpy.types.Object, float]:
    pivot = bpy.data.objects.new(f"{root.name}_{name}", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.empty_display_type = "SINGLE_ARROW"
    pivot.empty_display_size = 0.45
    pivot.parent = root

    if not parts:
        return pivot, 0.35

    minimum, maximum = _bounds_for_objects(parts)
    center = (minimum + maximum) * 0.5
    radius = max(maximum.y - minimum.y, maximum.z - minimum.z) * 0.5
    pivot.location = center
    _translate_mesh_vertices(parts, -center)
    for obj in parts:
        obj.parent = pivot
    return pivot, radius


def _scaled_tuple(values: tuple[float, float, float], scale: float) -> tuple[float, float, float]:
    return tuple(value * scale for value in values)


def _add_wheel(name: str, location: tuple[float, float, float], radius: float, tire: bpy.types.Material, metal: bpy.types.Material, parent: bpy.types.Object) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=radius * 0.185, major_segments=48, minor_segments=12, location=location, rotation=(0, math.radians(90), 0))
    wheel = bpy.context.object
    wheel.name = f"{parent.name}_{name}"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    wheel.parent = parent
    wheel.data.materials.append(tire)

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius * 0.42, depth=0.16, location=location, rotation=(0, math.radians(90), 0))
    hub = bpy.context.object
    hub.name = f"{parent.name}_{name}_Hub"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    hub.parent = wheel
    hub.location = (0, 0, 0)
    hub.rotation_euler = (0, 0, 0)
    hub.data.materials.append(metal)

    marker_location = (location[0], location[1], location[2] + radius)
    bpy.ops.mesh.primitive_cube_add(size=1, location=marker_location)
    marker = bpy.context.object
    marker.name = f"{parent.name}_{name}_Roll_Marker"
    marker.dimensions = (radius * 0.15, radius * 0.43, radius * 0.17)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    marker.parent = wheel
    marker.location = (0, 0, radius)
    marker.rotation_euler = (0, 0, 0)
    marker.data.materials.append(metal)
    return wheel


def _add_cube(name: str, location: tuple[float, float, float], scale: tuple[float, float, float], rotation: tuple[float, float, float], material: bpy.types.Material, parent: bpy.types.Object) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1, location=location, rotation=radians_xyz(rotation, name))
    obj = bpy.context.object
    obj.name = f"{parent.name}_{name}"
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.parent = parent
    obj.data.materials.append(material)
    return obj


def animate_motorcycle(root: bpy.types.Object, spec: dict, track: TrackPath, fps: int) -> None:
    start_frame = max(1, seconds_to_frame(spec.get("start_time", 0), fps))
    end_frame = max(start_frame + 1, seconds_to_frame(spec.get("end_time", 10), fps))
    lane_offset = float(spec.get("lane_offset", 0.0))
    start_distance = float(spec.get("start_progress", 0.0))
    laps = float(spec.get("laps", 1.0))
    lean_degrees = float(spec.get("lean_degrees", 20))
    key_interval = int(spec.get("key_interval_frames", 6))
    distance_total = track.total_length * laps
    frames = sorted(set(range(start_frame, end_frame + 1, key_interval)) | {start_frame, end_frame})

    front_wheel = bpy.data.objects.get(root.get("front_wheel", ""))
    rear_wheel = bpy.data.objects.get(root.get("rear_wheel", ""))
    wheel_radius = float(root.get("wheel_radius", 0.46))

    for frame in frames:
        t = (frame - start_frame) / max(1, end_frame - start_frame)
        race_t = _race_ease(t)
        distance = start_distance + distance_total * race_t
        position, tangent, turn = track.sample(distance, lane_offset)
        lean = math.radians(max(-lean_degrees, min(lean_degrees, -turn * lean_degrees)))

        root.location = position
        root.rotation_euler = (_pitch_for_forward_y(tangent), lean, _yaw_for_forward_y(tangent))
        root.keyframe_insert(data_path="location", frame=frame)
        root.keyframe_insert(data_path="rotation_euler", frame=frame)

        wheel_spin = -(distance / max(0.01, wheel_radius))
        for wheel in (front_wheel, rear_wheel):
            if wheel:
                wheel.rotation_euler = (wheel_spin, 0, 0)
                wheel.keyframe_insert(data_path="rotation_euler", frame=frame)

    _smooth_curves(root)
    for wheel in (front_wheel, rear_wheel):
        if wheel:
            _linear_curves(wheel)


def _race_ease(t: float) -> float:
    base = t * t * (3 - 2 * t)
    surge = math.sin(t * math.pi * 4) * 0.018
    return max(0.0, min(1.0, base + surge))


def _yaw_for_forward_y(tangent: Vector) -> float:
    return math.atan2(-tangent.x, tangent.y)


def _pitch_for_forward_y(tangent: Vector) -> float:
    horizontal_length = math.hypot(tangent.x, tangent.y)
    return -math.atan2(tangent.z, max(0.001, horizontal_length))


def _smooth_curves(obj: bpy.types.Object) -> None:
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        for point in fcurve.keyframe_points:
            point.interpolation = "BEZIER"
            point.easing = "EASE_IN_OUT"


def _linear_curves(obj: bpy.types.Object) -> None:
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        for point in fcurve.keyframe_points:
            point.interpolation = "LINEAR"
