from __future__ import annotations

import math

import bpy

from objects import color_rgba, make_material


def setup_physics(frame_start: int, frame_end: int) -> None:
    scene = bpy.context.scene
    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    scene.gravity = (0, 0, -9.81)
    scene.rigidbody_world.point_cache.frame_start = frame_start
    scene.rigidbody_world.point_cache.frame_end = frame_end
    scene.rigidbody_world.time_scale = 1.0
    scene.rigidbody_world.substeps_per_frame = 12
    scene.rigidbody_world.solver_iterations = 18


def add_rigid_body(obj: bpy.types.Object, body_type: str, collision_shape: str = "BOX", mass: float = 1.0, friction: float = 0.65, restitution: float = 0.2) -> None:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.rigidbody.object_add()
    obj.select_set(False)
    obj.rigid_body.type = body_type
    obj.rigid_body.collision_shape = collision_shape
    obj.rigid_body.mass = mass
    obj.rigid_body.friction = friction
    obj.rigid_body.restitution = restitution


def add_passive_stage_colliders() -> None:
    for name in ("Stage_Ground", "Room_Back_Wall", "Room_Left_Wall", "Room_Right_Wall", "Center_Table", "Rear_Platform"):
        obj = bpy.data.objects.get(name)
        if obj and obj.rigid_body is None:
            add_rigid_body(obj, "PASSIVE", "BOX", mass=0, friction=0.85, restitution=0.08)


def create_physics_demo(spec: dict, frame_start: int, frame_end: int) -> None:
    if not spec.get("enabled", False):
        return

    setup_physics(frame_start, frame_end)
    add_passive_stage_colliders()

    origin = spec.get("origin", [-4.7, 4.7, 0])
    ox, oy, oz = (float(origin[0]), float(origin[1]), float(origin[2]))
    create_ramp(ox, oy, oz)
    ball = create_rolling_ball(ox - 1.7, oy, oz + 1.92)
    blocks = create_topple_blocks(ox + 1.25, oy, oz)
    animate_physics_demo(ball, blocks, frame_start, ox, oy, oz)


def animate_physics_demo(ball: bpy.types.Object, blocks: list[bpy.types.Object], frame_start: int, x: float, y: float, z: float) -> None:
    ramp_angle = math.radians(-12)
    ball_radius = 0.32

    def ramp_contact_z(world_x: float) -> float:
        center_z = z + 0.85 + math.tan(ramp_angle) * (world_x - x)
        return center_z + (0.08 / math.cos(abs(ramp_angle))) + ball_radius

    roll_frames = [
        (frame_start, (x - 1.7, y, ramp_contact_z(x - 1.7)), (0, 0, 0)),
        (frame_start + 20, (x - 0.9, y, ramp_contact_z(x - 0.9)), (0, math.radians(120), 0)),
        (frame_start + 40, (x + 0.05, y, ramp_contact_z(x + 0.05)), (0, math.radians(260), 0)),
        (frame_start + 62, (x + 1.15, y, ramp_contact_z(x + 1.15)), (0, math.radians(430), 0)),
        (frame_start + 78, (x + 1.9, y, ramp_contact_z(x + 1.9)), (0, math.radians(560), 0)),
        (frame_start + 94, (x + 2.55, y - 0.03, z + ball_radius), (0, math.radians(690), math.radians(8))),
        (frame_start + 108, (x + 3.05, y - 0.08, z + 0.58), (0, math.radians(790), math.radians(14))),
        (frame_start + 126, (x + 3.55, y - 0.11, z + ball_radius), (0, math.radians(910), math.radians(8))),
    ]
    for frame, location, rotation in roll_frames:
        ball.location = location
        ball.rotation_euler = rotation
        ball.keyframe_insert(data_path="location", frame=frame)
        ball.keyframe_insert(data_path="rotation_euler", frame=frame)

    for index, block in enumerate(blocks):
        start = frame_start + 66 + index * 5
        block.keyframe_insert(data_path="location", frame=start)
        block.keyframe_insert(data_path="rotation_euler", frame=start)
        block.location.x += 0.18 + index * 0.05
        block.location.y += -0.08 + index * 0.03
        block.location.z = 0.22
        block.rotation_euler = (math.radians(0), math.radians(72 + index * 8), math.radians(-16 + index * 9))
        block.keyframe_insert(data_path="location", frame=start + 22)
        block.keyframe_insert(data_path="rotation_euler", frame=start + 22)

    for obj in [ball, *blocks]:
        _smooth_physics_curves(obj)


def _smooth_physics_curves(obj: bpy.types.Object) -> None:
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        for point in fcurve.keyframe_points:
            point.interpolation = "BEZIER"


def create_ramp(x: float, y: float, z: float) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + 0.85), rotation=(0, math.radians(-12), 0))
    ramp = bpy.context.object
    ramp.name = "Physics_Ramp_Passive"
    ramp.dimensions = (4.4, 1.15, 0.16)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ramp.data.materials.append(make_material("Physics_Ramp_Material", (0.24, 0.29, 0.34, 1)))
    add_rigid_body(ramp, "PASSIVE", "BOX", mass=0, friction=0.35, restitution=0.05)
    return ramp


def create_rolling_ball(x: float, y: float, z: float) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.32, location=(x, y, z))
    ball = bpy.context.object
    ball.name = "Physics_Rolling_Ball_Active"
    ball.data.materials.append(make_material("Physics_Ball_Red", (0.9, 0.08, 0.06, 1)))
    return ball


def create_topple_blocks(x: float, y: float, z: float) -> list[bpy.types.Object]:
    blocks: list[bpy.types.Object] = []
    colors = [
        (0.92, 0.24, 0.18),
        (0.95, 0.72, 0.18),
        (0.2, 0.58, 0.9),
        (0.34, 0.82, 0.36),
        (0.75, 0.35, 0.92),
    ]
    for index, color in enumerate(colors):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + index * 0.46, y, z + 0.42), rotation=(0, 0, math.radians(index * 4 - 8)))
        block = bpy.context.object
        block.name = f"Physics_Topple_Block_{index + 1}"
        block.dimensions = (0.22, 0.62, 0.84)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        block.data.materials.append(make_material(f"Physics_Block_{index + 1}_Material", color_rgba(color)))
        blocks.append(block)
    return blocks
