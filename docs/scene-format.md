# Scene format and animation examples

[Back to the project README](../README.md)

## Scene JSON

The JSON describes what happens. Blender Python decides how to implement it.

The top-level sections are:

- `scene`: ID, name, FPS, duration, and resolution
- `environment`: simple environment type
- `characters`: placeholder character declarations
- `camera`: lens, position, and target
- `events`: timed animation events in seconds

Time is expressed in seconds, not Blender frame numbers. Internally, Blender code converts seconds using:

```text
seconds_to_frame(seconds, fps)
```

## Add A Character

Add an item to `characters`:

```json
{
  "id": "character_c",
  "name": "Character C",
  "primitive": "capsule",
  "position": [1, -1, 0],
  "rotation": [0, 0, 45],
  "color": [0.3, 0.9, 0.6]
}
```

Each character becomes a Blender collection with a root object and named child objects such as:

```text
Character_C_ROOT
Character_C_Body
Character_C_Head
```

Animation is applied to the root, so the whole placeholder moves together and can later be replaced with a rig.

## Create An Animation Event

Move a character:

```json
{
  "start_time": 0,
  "end_time": 3,
  "character": "character_a",
  "action": "move",
  "from": [-2, 0, 0],
  "to": [0, 0, 0]
}
```

Move the camera while aiming at the characters:

```json
{
  "start_time": 6,
  "end_time": 8,
  "camera": "Camera_Main",
  "action": "move",
  "from": [3, -6, 2.5],
  "to": [1.2, -4.4, 2.1],
  "target": [0.25, 0.25, 1.4]
}
```

Supported Milestone 1 actions:

- character `move`
- camera `move`

Character movement events can include `waypoints` to avoid straight-line intersections:

```json
{
  "start_time": 0,
  "end_time": 4,
  "character": "character_a",
  "action": "move",
  "from": [-5, -1.5, 0],
  "waypoints": [
    { "time": 1.8, "position": [-3.4, -2.3, 0] }
  ],
  "to": [-1.45, -0.75, 0]
}
```

Characters can also define `collision_radius`. During scene generation, character paths are sampled in frame space. If a moving character would enter another character's radius, the builder inserts a hold so the moving character stops before contact.

## Multi-Shot Demo

[scenes/scene_002.json](../scenes/scene_002.json) adds an optional `shots` section. Each shot has its own camera, timeline cut, start/end position, target, lens, arc strength, and subtle deterministic handheld drift.

It also includes a small `physics` previs vignette: a red ball rolls down a ramp, stays above the ramp and floor contact surfaces, bounces once, and knocks over blocks. The effect is baked into keyframes during scene generation so it renders consistently from Blender background mode.

This is currently a lightweight previs physics layer, not a full dynamic character simulation. Blender rigid bodies are prepared for static colliders, but character collision is handled by the scene builder so directed blocking remains deterministic.

Build and render it with:

```bash
./scripts/build_scene.sh scenes/scene_002.json
./scripts/render_preview.sh output/scene_002.blend
```

[scenes/scene_003.json](../scenes/scene_003.json) is a more cinematic loading-dock exchange with five shots, more props, no physics vignette, and stronger emphasis on blocking, lens choice, depth, and handheld camera movement.

[scenes/scene_004_race_track.json](../scenes/scene_004_race_track.json) adds a first procedural racing prototype: an open course, curbs, rails, trackside props, and a generated sport motorcycle that follows the racing line with wheel spin and corner lean.
