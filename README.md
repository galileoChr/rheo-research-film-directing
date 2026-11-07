# AI Film Engine Prototype

For filmmaking principles, the reusable directing skill, and the next creative development scope, see [Directing scope](docs/directing-scope.md) and [Direct short films](skills/direct-short-films/SKILL.md).

This repository is the first working prototype of an AI-assisted cinematic previs pipeline. It turns a structured, human-readable scene JSON file into an animated Blender scene that can be opened, adjusted, saved, and rendered from the terminal.

No external AI services, Seedance integration, MCP, facial tracking, or mocap are included yet. Milestone 1 is deliberately focused on proving:

```text
structured scene description -> Blender scene -> animated previs video
```

## Prerequisites

- macOS
- Blender installed locally
- Default expected Blender executable:

```text
/Applications/Blender.app/Contents/MacOS/Blender
```

The path is configured in [config/project.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/config/project.json), and can also be overridden per shell session:

```bash
export BLENDER_BIN="/path/to/Blender"
```

## Repository Structure

```text
config/                 Project-level configuration
scenes/                 Scene JSON files
blender/                Blender Python implementation
scripts/                Terminal entrypoints
output/                 Generated .blend and preview files
assets/                 Future character, environment, and reference assets
```

Key files:

- [scenes/scene_001.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scenes/scene_001.json): the demo scene specification
- [blender/build_scene.py](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/blender/build_scene.py): builds and saves a `.blend`
- [blender/render.py](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/blender/render.py): renders a preview video or PNG sequence
- [scripts/build_scene.sh](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scripts/build_scene.sh): builds `output/scene_001.blend`
- [scripts/open_scene.sh](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scripts/open_scene.sh): opens the generated Blender file
- [scripts/render_preview.sh](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scripts/render_preview.sh): renders the animation

## Blender Integration

Shell scripts find the repository root automatically from their own location, so they can be launched from any current directory.

The Blender executable is resolved in this order:

1. `BLENDER_BIN` environment variable
2. `blender_executable` in [config/project.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/config/project.json)
3. `/Applications/Blender.app/Contents/MacOS/Blender`

If Blender cannot be found or is not executable, the scripts exit with a clear error.

## Build A Scene

```bash
./scripts/build_scene.sh
```

This loads [scenes/scene_001.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scenes/scene_001.json), creates the room, characters, camera, lights, animation, and saves:

```text
output/scene_001.blend
```

You can also pass custom files:

```bash
./scripts/build_scene.sh scenes/scene_001.json output/scene_001.blend
```

The larger multi-shot demo can be built with:

```bash
./scripts/build_scene.sh scenes/scene_002.json
```

That writes:

```text
output/scene_002.blend
```

## Open The Scene

```bash
./scripts/open_scene.sh
```

This opens:

```text
output/scene_001.blend
```

in the regular Blender GUI for inspection and manual adjustment.

## Render The Preview

```bash
./scripts/render_preview.sh
```

This renders:

```text
output/scene_001_preview.mp4
```

The renderer is configured for fast previs using Eevee when available, falling back to Workbench if needed. If MP4 output is unavailable in the installed Blender build, the renderer falls back to a PNG sequence in:

```text
output/scene_001_preview_frames/
```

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

[scenes/scene_002.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scenes/scene_002.json) adds an optional `shots` section. Each shot has its own camera, timeline cut, start/end position, target, lens, arc strength, and subtle deterministic handheld drift.

It also includes a small `physics` previs vignette: a red ball rolls down a ramp, stays above the ramp and floor contact surfaces, bounces once, and knocks over blocks. The effect is baked into keyframes during scene generation so it renders consistently from Blender background mode.

This is currently a lightweight previs physics layer, not a full dynamic character simulation. Blender rigid bodies are prepared for static colliders, but character collision is handled by the scene builder so directed blocking remains deterministic.

Build and render it with:

```bash
./scripts/build_scene.sh scenes/scene_002.json
./scripts/render_preview.sh output/scene_002.blend
```

[scenes/scene_003.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scenes/scene_003.json) is a more cinematic loading-dock exchange with five shots, more props, no physics vignette, and stronger emphasis on blocking, lens choice, depth, and handheld camera movement.

[scenes/scene_004_race_track.json](/Users/chris-el-mac/Documents/Dev/rheo-research-3d-directing/scenes/scene_004_race_track.json) adds a first procedural racing prototype: an open course, curbs, rails, trackside props, and a generated sport motorcycle that follows the racing line with wheel spin and corner lean.

## Troubleshooting

If scripts report `Blender executable not found`, check the configured path:

```bash
cat config/project.json
```

Then either update `blender_executable` or override it:

```bash
export BLENDER_BIN="/Applications/Blender.app/Contents/MacOS/Blender"
```

If rendering fails with an MP4/FFmpeg error, check `output/scene_001_preview_frames/` for the PNG sequence fallback.

If a scene references a missing character or camera, the Blender script exits with a nonzero status and prints the unresolved ID.

If `./scripts/build_scene.sh` prints `Segmentation fault: 11` immediately after the Blender banner, try launching Blender once from Finder, updating Blender, or installing a stable prior release such as Blender 4.3/4.4 LTS and pointing `BLENDER_BIN` at it. In testing on this machine, Blender 5.2.1 LTS started for `--version` but crashed before running even a one-line `--python-expr`, inside Metal GPU backend detection.

## Next Planned Milestones

- Milestone 2: Natural-language screenplay -> scene JSON using an LLM
- Milestone 3: More sophisticated camera trajectories and shot definitions
- Milestone 4: Import actual GLB/FBX characters
- Milestone 5: Body motion capture / retargeting
- Milestone 6: Facial performance capture and expression retargeting
- Milestone 7: Dialogue and audio timing
- Milestone 8: Export specialized reference videos for Seedance or other video models
- Milestone 9: Optional Blender MCP control for direct conversational scene editing
- Milestone 10: Neural/stylized rendering pipeline that can replace or complement AI video models
