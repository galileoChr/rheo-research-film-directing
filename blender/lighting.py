from __future__ import annotations

import bpy
from mathutils import Vector


def create_lighting(lighting_spec: dict | None = None) -> None:
    lighting_spec = lighting_spec or {}
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.color = tuple(lighting_spec.get("world_color", (0.035, 0.04, 0.045)))
    if "background_strength" in lighting_spec:
        world.use_nodes = True
        background = world.node_tree.nodes.get("Background")
        if background:
            background.inputs["Color"].default_value = (*lighting_spec.get("world_color", (0.035, 0.04, 0.045)), 1)
            background.inputs["Strength"].default_value = float(lighting_spec["background_strength"])
    if lighting_spec.get("sky", False):
        world.use_nodes = True
        nodes = world.node_tree.nodes
        links = world.node_tree.links
        background = nodes.get("Background")
        if background:
            sky = nodes.new(type="ShaderNodeTexSky")
            sky.sky_type = "NISHITA"
            sky.sun_elevation = float(lighting_spec.get("sun_elevation", 0.62))
            sky.sun_rotation = float(lighting_spec.get("sun_rotation", 2.25))
            sky.altitude = float(lighting_spec.get("sky_altitude", 0.1))
            background.inputs["Strength"].default_value = float(lighting_spec.get("sky_strength", 0.28))
            links.new(sky.outputs["Color"], background.inputs["Color"])

    sun_spec = lighting_spec.get("sun")
    if sun_spec:
        bpy.ops.object.light_add(type="SUN", location=tuple(sun_spec.get("position", (0, 0, 20))))
        sun = bpy.context.object
        sun.name = sun_spec.get("name", "Daylight_Sun")
        sun.rotation_euler = tuple(sun_spec.get("rotation", (0.55, -0.35, -0.8)))
        sun.data.energy = float(sun_spec.get("energy", 3.2))
        sun.data.angle = float(sun_spec.get("angle", 0.08))
        sun.data.color = tuple(sun_spec.get("color", (1.0, 0.92, 0.78)))

    bpy.ops.object.light_add(type="AREA", location=tuple(lighting_spec.get("key_position", (0, -3.5, 5))))
    key = bpy.context.object
    key.name = "Key_Area_Light"
    key.data.energy = float(lighting_spec.get("key_energy", 450))
    key.data.size = float(lighting_spec.get("key_size", 4))
    key.data.color = tuple(lighting_spec.get("key_color", (1.0, 1.0, 1.0)))
    if "key_target" in lighting_spec:
        _aim_light_at(key, lighting_spec["key_target"])

    bpy.ops.object.light_add(type="POINT", location=tuple(lighting_spec.get("fill_position", (-2.5, 1, 2.4))))
    fill = bpy.context.object
    fill.name = "Cool_Fill_Light"
    fill.data.energy = float(lighting_spec.get("fill_energy", 95))
    fill.data.color = tuple(lighting_spec.get("fill_color", (0.62, 0.78, 1.0)))

    bpy.ops.object.light_add(type="POINT", location=tuple(lighting_spec.get("rim_position", (2.5, 2.6, 2.8))))
    rim = bpy.context.object
    rim.name = "Warm_Back_Rim_Light"
    rim.data.energy = float(lighting_spec.get("rim_energy", 125))
    rim.data.color = tuple(lighting_spec.get("rim_color", (1.0, 0.76, 0.46)))

    for index, extra in enumerate(lighting_spec.get("extra_area_lights", []), start=1):
        bpy.ops.object.light_add(type="AREA", location=tuple(extra.get("position", (0, 0, 4))))
        light = bpy.context.object
        light.name = extra.get("name", f"Extra_Area_Light_{index}")
        light.data.energy = float(extra.get("energy", 150))
        light.data.size = float(extra.get("size", 4))
        light.data.color = tuple(extra.get("color", (1.0, 1.0, 1.0)))
        if "target" in extra:
            _aim_light_at(light, extra["target"])


def _aim_light_at(light: bpy.types.Object, target: tuple[float, float, float] | list[float]) -> None:
    direction = Vector(target) - light.location
    if direction.length > 0:
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
