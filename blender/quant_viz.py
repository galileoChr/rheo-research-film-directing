from __future__ import annotations

import math

import bpy


def create_quant_visualization(spec: dict | None) -> None:
    if not spec:
        return
    scene_type = spec.get("type")
    if scene_type == "probability_field":
        _create_probability_field(spec)
    elif scene_type == "expectation_variance":
        _create_expectation_variance(spec)
    else:
        raise ValueError(f"Unsupported quant visualization: {spec.get('type')}")


def _create_probability_field(spec: dict) -> None:
    bpy.context.scene.render.film_transparent = False
    _configure_glow()

    charcoal = _surface_material("Quant_Charcoal", (0.008, 0.012, 0.022, 1), 0.8)
    panel = _surface_material("Quant_Panel", (0.018, 0.028, 0.05, 1), 0.56)
    grid = _glow_material("Quant_Grid", (0.035, 0.14, 0.24, 1), 0.18)
    cyan = _glow_material("Quant_Cyan", (0.03, 0.62, 0.94, 1), 2.0)
    teal = _glow_material("Quant_Teal", (0.03, 0.95, 0.61, 1), 2.6)
    amber = _glow_material("Quant_Amber", (1.0, 0.59, 0.12, 1), 2.3)
    coral = _glow_material("Quant_Coral", (1.0, 0.22, 0.31, 1), 1.75)
    pale = _glow_material("Quant_Pale", (0.68, 0.84, 1.0, 1), 1.5)

    _add_cube("Quant_Backdrop", (0, 4.18, 5.6), (22.8, 0.28, 11.8), charcoal)
    _add_cube("Quant_Analysis_Panel", (0.4, 3.94, 5.25), (21.3, 0.1, 10.5), panel)
    _create_grid(grid)
    _create_frame(pale)
    _create_history(cyan, teal, coral)
    _create_probability_fan(cyan, teal, amber, coral)
    _create_info_marks(grid, pale)
    _create_copy(pale, cyan, amber)


def _create_expectation_variance(spec: dict) -> None:
    bpy.context.scene.render.film_transparent = False
    _configure_glow()

    charcoal = _surface_material("EV_Charcoal", (0.006, 0.01, 0.02, 1), 0.82)
    panel = _surface_material("EV_Panel", (0.014, 0.022, 0.042, 1), 0.6)
    panel_edge = _glow_material("EV_Panel_Edge", (0.06, 0.19, 0.36, 1), 0.45)
    cyan = _glow_material("EV_Cyan", (0.03, 0.74, 0.98, 1), 2.35)
    teal = _glow_material("EV_Teal", (0.02, 0.92, 0.65, 1), 2.35)
    coral = _glow_material("EV_Coral", (1.0, 0.27, 0.38, 1), 2.15)
    amber = _glow_material("EV_Amber", (1.0, 0.67, 0.16, 1), 2.45)
    pale = _glow_material("EV_Pale", (0.76, 0.88, 1.0, 1), 1.55)
    muted = _glow_material("EV_Muted", (0.25, 0.43, 0.67, 1), 0.65)

    _add_cube("EV_Backdrop", (0, 4.18, 5.6), (24.4, 0.28, 12.0), charcoal)
    _add_cube("EV_Left_Panel", (-5.45, 3.94, 5.2), (10.2, 0.1, 8.0), panel)
    _add_cube("EV_Right_Panel", (5.45, 3.94, 5.2), (10.2, 0.1, 8.0), panel)
    _ev_panel_frame(-5.45, panel_edge, "Low")
    _ev_panel_frame(5.45, panel_edge, "High")
    _ev_grid(muted)
    _ev_distribution(-5.45, 0.92, 2.65, teal, amber, "Low")
    _ev_distribution(5.45, 2.3, 1.1, coral, amber, "High")
    _ev_return_paths(cyan, teal, coral, amber)
    _ev_copy(pale, muted, teal, coral, amber)


def _ev_panel_frame(center_x: float, material: bpy.types.Material, prefix: str) -> None:
    for suffix, location, dimensions in (
        ("Top", (center_x, 3.78, 9.22), (9.9, 0.055, 0.035)),
        ("Bottom", (center_x, 3.78, 1.2), (9.9, 0.055, 0.035)),
        ("Left", (center_x - 4.95, 3.78, 5.21), (0.035, 0.055, 8.05)),
        ("Right", (center_x + 4.95, 3.78, 5.21), (0.035, 0.055, 8.05)),
    ):
        _add_cube(f"EV_{prefix}_Frame_{suffix}", location, dimensions, material)


def _ev_grid(material: bpy.types.Material) -> None:
    for index, z in enumerate((2.15, 3.25, 4.35, 5.45, 6.55)):
        _add_cube(f"EV_Grid_{index:02d}", (0, 3.81, z), (20.0, 0.018, 0.012), material)
    for index, x in enumerate((-8.2, -5.45, -2.7, 2.7, 5.45, 8.2)):
        _add_cube(f"EV_Vertical_Grid_{index:02d}", (x, 3.81, 5.2), (0.012, 0.018, 7.95), material)


def _ev_distribution(
    center_x: float,
    spread: float,
    peak: float,
    material: bpy.types.Material,
    mean_material: bpy.types.Material,
    prefix: str,
) -> None:
    baseline = 5.05
    points = []
    for index in range(37):
        x = center_x - 3.75 + index * (7.5 / 36)
        z = baseline + peak * math.exp(-0.5 * ((x - center_x) / spread) ** 2)
        points.append((x, 3.68, z))
    curve = _curve(f"EV_{prefix}_Distribution", points, material, 0.065)
    curve.data.bevel_factor_end = 0.0
    curve.data.keyframe_insert(data_path="bevel_factor_end", frame=10)
    curve.data.bevel_factor_end = 1.0
    curve.data.keyframe_insert(data_path="bevel_factor_end", frame=78)
    _add_cube(f"EV_{prefix}_Mean", (center_x, 3.67, 6.65), (0.045, 0.04, 3.5), mean_material)
    _add_uv_sphere(f"EV_{prefix}_Mean_Point", (center_x, 3.56, baseline), 0.12, mean_material)

    for sample_index, offset in enumerate((-2.25, -1.5, -0.85, -0.35, 0.25, 0.72, 1.25, 1.95)):
        x = center_x + offset
        z = baseline + peak * math.exp(-0.5 * (offset / spread) ** 2)
        marker = _add_uv_sphere(f"EV_{prefix}_Sample_{sample_index:02d}", (x, 3.56, baseline), 0.055, material)
        marker.scale = (0.01, 0.01, 0.01)
        marker.keyframe_insert(data_path="scale", frame=42 + sample_index * 2)
        marker.location = (x, 3.56, z)
        marker.scale = (1, 1, 1)
        marker.keyframe_insert(data_path="location", frame=62 + sample_index * 2)
        marker.keyframe_insert(data_path="scale", frame=62 + sample_index * 2)
        _smooth(marker)


def _ev_return_paths(line: bpy.types.Material, stable: bpy.types.Material, volatile: bpy.types.Material, mean: bpy.types.Material) -> None:
    left_points = [
        (-9.5, 3.64, 2.05), (-8.3, 3.64, 2.22), (-7.1, 3.64, 2.14), (-5.9, 3.64, 2.47),
        (-4.7, 3.64, 2.35), (-3.5, 3.64, 2.74), (-2.3, 3.64, 2.62), (-1.05, 3.64, 3.12),
    ]
    right_points = [
        (1.05, 3.64, 2.05), (2.25, 3.64, 2.65), (3.45, 3.64, 1.58), (4.7, 3.64, 3.18),
        (5.9, 3.64, 1.18), (7.0, 3.64, 3.7), (8.1, 3.64, 2.35), (9.45, 3.64, 3.12),
    ]
    _ev_animated_path("EV_Lower_Dispersion_Path", left_points, stable, 110, 228)
    _ev_animated_path("EV_Wider_Dispersion_Path", right_points, volatile, 110, 228)
    _add_cube("EV_Left_Expected_Level", (-5.25, 3.73, 3.12), (8.5, 0.025, 0.028), mean)
    _add_cube("EV_Right_Expected_Level", (5.25, 3.73, 3.12), (8.5, 0.025, 0.028), mean)
    for index, (x, _y, z) in enumerate(left_points[1:] + right_points[1:]):
        material = stable if index < len(left_points) - 1 else volatile
        _add_cube(f"EV_Return_Candle_{index:02d}", (x, 3.6, z), (0.12, 0.07, 0.26), material)


def _ev_animated_path(name: str, points: list[tuple[float, float, float]], material: bpy.types.Material, start_frame: int, end_frame: int) -> None:
    path = _curve(name, points, material, 0.055)
    path.data.bevel_factor_end = 0.0
    path.data.keyframe_insert(data_path="bevel_factor_end", frame=start_frame)
    path.data.bevel_factor_end = 1.0
    path.data.keyframe_insert(data_path="bevel_factor_end", frame=end_frame)


def _ev_copy(
    pale: bpy.types.Material,
    muted: bpy.types.Material,
    stable: bpy.types.Material,
    volatile: bpy.types.Material,
    mean: bpy.types.Material,
) -> None:
    _text("EV_Kicker", "HYPOTHETICAL DISTRIBUTIONS", (0, 3.46, 10.38), 0.29, mean, align="CENTER")
    _text("EV_Headline", "SAME EDGE. DIFFERENT RIDE.", (0, 3.46, 9.72), 0.61, pale, align="CENTER")
    _text("EV_Formula", "E[R] = +0.10R", (0, 3.46, 9.1), 0.34, mean, align="CENTER")
    _text("EV_Left_Title", "LOWER DISPERSION", (-5.45, 3.46, 8.62), 0.32, stable, align="CENTER")
    _text("EV_Right_Title", "WIDER DISPERSION", (5.45, 3.46, 8.62), 0.32, volatile, align="CENTER")
    _text("EV_Left_Mean", "SAME EXPECTED RETURN", (-5.45, 3.46, 4.52), 0.23, muted, align="CENTER")
    _text("EV_Right_Mean", "SAME EXPECTED RETURN", (5.45, 3.46, 4.52), 0.23, muted, align="CENTER")
    _text("EV_Variance", "VAR(X) = E[(X - MU)^2]", (0, 3.46, 0.55), 0.28, pale, align="CENTER")
    _text("EV_Left_Path_Label", "SMOOTHER PATH", (-5.45, 3.46, 1.48), 0.22, stable, align="CENTER")
    _text("EV_Right_Path_Label", "DEEPER SWINGS", (5.45, 3.46, 1.48), 0.22, volatile, align="CENTER")


def _configure_glow() -> None:
    scene = bpy.context.scene
    scene.use_nodes = True
    nodes = scene.node_tree.nodes
    links = scene.node_tree.links
    nodes.clear()
    render_layers = nodes.new(type="CompositorNodeRLayers")
    glare = nodes.new(type="CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.size = 6
    composite = nodes.new(type="CompositorNodeComposite")
    links.new(render_layers.outputs["Image"], glare.inputs["Image"])
    links.new(glare.outputs["Image"], composite.inputs["Image"])


def _create_grid(material: bpy.types.Material) -> None:
    for index, x in enumerate(range(-10, 11, 2)):
        _add_cube(f"Quant_Vertical_Grid_{index:02d}", (x, 3.82, 5.25), (0.016, 0.024, 9.25), material)
    for index, z in enumerate((1.2, 3.0, 4.8, 6.6, 8.4)):
        _add_cube(f"Quant_Horizontal_Grid_{index:02d}", (0, 3.82, z), (20.2, 0.024, 0.016), material)


def _create_frame(material: bpy.types.Material) -> None:
    _add_cube("Quant_Frame_Top", (0, 3.79, 10.05), (20.35, 0.06, 0.055), material)
    _add_cube("Quant_Frame_Bottom", (0, 3.79, 0.58), (20.35, 0.06, 0.055), material)
    _add_cube("Quant_Frame_Left", (-10.15, 3.79, 5.3), (0.055, 0.06, 9.52), material)
    _add_cube("Quant_Frame_Right", (10.15, 3.79, 5.3), (0.055, 0.06, 9.52), material)


def _create_history(line: bpy.types.Material, bullish: bpy.types.Material, bearish: bpy.types.Material) -> None:
    points = [
        (-9.3, 3.72, 2.45), (-8.25, 3.72, 3.1), (-7.2, 3.72, 2.78),
        (-6.1, 3.72, 3.85), (-5.15, 3.72, 3.45), (-4.1, 3.72, 4.5),
        (-3.0, 3.72, 4.05), (-1.9, 3.72, 5.1), (-0.85, 3.72, 4.7), (0, 3.72, 5.25),
    ]
    _curve("Quant_Price_History", points, line, 0.06)

    candle_values = [
        (2.5, 2.9, 2.2, 3.15), (2.9, 2.65, 2.45, 3.3), (2.65, 3.7, 2.5, 3.85),
        (3.7, 3.35, 3.1, 3.95), (3.35, 4.35, 3.2, 4.55), (4.35, 3.95, 3.75, 4.65),
        (3.95, 4.82, 3.75, 5.0), (4.82, 4.45, 4.2, 5.1), (4.45, 5.25, 4.2, 5.48),
    ]
    for index, (open_value, close_value, low, high) in enumerate(candle_values):
        x = -8.85 + index * 1.03
        material = bullish if close_value >= open_value else bearish
        _add_cube(f"Quant_Candle_Body_{index:02d}", (x, 3.63, (open_value + close_value) / 2), (0.42, 0.15, abs(close_value - open_value)), material)
        _add_cube(f"Quant_Candle_Wick_{index:02d}", (x, 3.66, (low + high) / 2), (0.05, 0.06, high - low), material)

    _add_cube("Quant_Now_Column", (0, 3.72, 5.25), (0.055, 0.05, 7.95), _glow_material("Quant_Now_Glow", (0.7, 0.88, 1.0, 1), 2.0))
    _add_uv_sphere("Quant_Current_Price", (0, 3.58, 5.25), 0.17, _glow_material("Quant_Current_Price_Glow", (1.0, 0.83, 0.28, 1), 4.6))


def _create_probability_fan(
    line: bpy.types.Material,
    upside: bpy.types.Material,
    middle: bpy.types.Material,
    downside: bpy.types.Material,
) -> None:
    outcomes = (-3.45, -2.65, -1.85, -1.15, -0.5, 0.15, 0.75, 1.45, 2.25, 3.05, 3.75)
    for index, outcome in enumerate(outcomes):
        material = upside if outcome > 1.0 else downside if outcome < -1.0 else middle if abs(outcome) < 0.6 else line
        points = _future_path(outcome, index)
        path = _curve(f"Quant_Possible_Path_{index:02d}", points, material, 0.035 if abs(outcome) > 1 else 0.05)
        path.data.bevel_factor_end = 0.0
        path.data.keyframe_insert(data_path="bevel_factor_end", frame=55)
        path.data.bevel_factor_end = 1.0
        path.data.keyframe_insert(data_path="bevel_factor_end", frame=116)
        _animate_probability_marker(index, points, material)


def _future_path(outcome: float, index: int) -> list[tuple[float, float, float]]:
    wave = math.sin(index * 1.7) * 0.34
    return [
        (0.0, 3.66, 5.25),
        (1.8, 3.66, 5.25 + outcome * 0.12 + wave),
        (3.8, 3.66, 5.25 + outcome * 0.46 - wave * 0.4),
        (6.2, 3.66, 5.25 + outcome * 0.74 + wave * 0.3),
        (9.4, 3.66, 5.25 + outcome),
    ]


def _animate_probability_marker(index: int, points: list[tuple[float, float, float]], material: bpy.types.Material) -> None:
    marker = _add_uv_sphere(f"Quant_Probability_Marker_{index:02d}", points[0], 0.08, material)
    marker.scale = (0.01, 0.01, 0.01)
    marker.keyframe_insert(data_path="scale", frame=54 + index)
    marker.scale = (1.0, 1.0, 1.0)
    marker.keyframe_insert(data_path="scale", frame=62 + index)
    start_frame = 66 + index * 2
    for point_index, point in enumerate(points):
        marker.location = point
        marker.keyframe_insert(data_path="location", frame=start_frame + point_index * 18)
    _smooth(marker)


def _create_info_marks(grid: bpy.types.Material, pale: bpy.types.Material) -> None:
    for index, label in enumerate(("LOWER", "BASE", "UPPER")):
        z = (2.0, 5.25, 8.5)[index]
        _add_cube(f"Quant_Outcome_Tick_{label}", (9.8, 3.7, z), (0.52, 0.06, 0.032), grid)
        _text(f"Quant_Outcome_Label_{label}", label, (8.95, 3.48, z - 0.16), 0.25, pale, align="RIGHT")


def _create_copy(pale: bpy.types.Material, cyan: bpy.types.Material, amber: bpy.types.Material) -> None:
    _text("Quant_Kicker", "WHAT IF?", (-7.85, 3.48, 9.32), 0.31, amber)
    _text("Quant_Headline", "THE NEXT CANDLE IS A RANGE", (-7.85, 3.48, 8.58), 0.48, pale)
    _text("Quant_History_Label", "OBSERVED PRICE", (-8.85, 3.48, 1.05), 0.25, cyan)
    _text("Quant_Fan_Label", "POSSIBLE OUTCOMES", (2.55, 3.48, 9.35), 0.31, pale)
    _text("Quant_Footer", "PRICE IS ONE PATH. PROBABILITY IS THE MAP.", (-9.35, 3.48, 0.18), 0.28, pale)


def _text(name: str, body: str, location: tuple[float, float, float], size: float, material: bpy.types.Material, align: str = "LEFT") -> bpy.types.Object:
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.align_x = align
    curve.size = size
    curve.extrude = 0.006
    curve.bevel_depth = 0.002
    text = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(text)
    text.location = location
    text.rotation_euler = (math.radians(90), 0, 0)
    text.data.materials.append(material)
    return text


def _surface_material(name: str, color: tuple[float, float, float, float], roughness: float) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = color
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    return material


def _glow_material(name: str, color: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    for node in list(nodes):
        nodes.remove(node)
    output = nodes.new(type="ShaderNodeOutputMaterial")
    emission = nodes.new(type="ShaderNodeEmission")
    emission.inputs["Color"].default_value = color
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    material.diffuse_color = color
    return material


def _curve(name: str, points: list[tuple[float, float, float]], material: bpy.types.Material, bevel: float) -> bpy.types.Object:
    curve_data = bpy.data.curves.new(name, "CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 8
    curve_data.bevel_depth = bevel
    curve_data.bevel_resolution = 3
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, coord in zip(spline.bezier_points, points):
        point.co = coord
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    curve = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(curve)
    curve.data.materials.append(material)
    return curve


def _add_cube(name: str, location: tuple[float, float, float], dimensions: tuple[float, float, float], material: bpy.types.Material) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    return obj


def _add_uv_sphere(name: str, location: tuple[float, float, float], radius: float, material: bpy.types.Material) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=radius, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    return obj


def _smooth(obj: bpy.types.Object) -> None:
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        for point in fcurve.keyframe_points:
            point.interpolation = "BEZIER"
