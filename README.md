# Rheo · Film Directing Research

**An editable 3D rehearsal space for short films.**

Rheo explores how to turn a directing idea into a scene you can stage, light, animate, watch, and revise. The current prototype converts structured scene JSON into a Blender scene and a rendered preview. The broader research connects that controllable foundation with AI-assisted filmmaking.

![Rheo workflow: direct a beat, describe the scene in JSON, stage it in Blender, render and review, then revise.](docs/images/directing-pipeline.svg)

The guiding question: **what should the audience understand and feel at this moment?** Camera position, blocking, lighting, timing, and eventually sound should serve that experience.

[Get started](#get-started) · [Example scenes](#example-scenes) · [Scene format](docs/scene-format.md) · [Directing skill](skills/direct-short-films/SKILL.md) · [Research scope](docs/directing-scope.md)

## What this looks like

These are existing Blender renders from the local prototype. They show previs and visual experiments, rather than finished short films. The diagram above illustrates the workflow.

| Staging and camera coverage | Lighting and atmosphere |
| --- | --- |
| ![A loading-dock previs scene with colored placeholder characters, crates, and several layers of depth.](docs/images/blocking-previs.png) | ![A small figure on a palace balcony under blue moonlight, with mountains beyond.](docs/images/moonlit-lighting.png) |
| [Loading-dock exchange](scenes/scene_003.json): test blocking, framing, depth, and cuts. | [Moonlit palace balcony](scenes/scene_009_moonlit_palace_balcony.json): explore light, scale, mood, and camera movement. |

![An educational visualization in Blender: a branching probability field with colored trajectories and labeled possible outcomes.](docs/images/educational-visualization.png)

[Probability field](scenes/scene_010_probability_field.json): the same pipeline also supports educational visual storytelling. Stills show composition and appearance; a rendered sequence is needed to evaluate motion and pacing.

## What works today

| Capability | Current implementation |
| --- | --- |
| Scene construction | JSON describes scene timing, environment, characters, props, and camera setup. Python builds an editable `.blend` file. |
| Blocking | Placeholder characters move along timed paths and waypoints. Collision handling can insert holds. |
| Camera direction | Multiple shots, camera markers for cuts, lens selection, targets, follow offsets, arcs, and optional deterministic handheld drift. |
| Lighting | Configurable world, sky/sun, key, fill, rim, and additional area lights. |
| Visual experiments | Procedural racing, architecture, lightweight physics, imported assets, and educational graphics. Some scenes require local assets. |
| Preview output | Fast Blender renders to MP4, with a PNG-sequence fallback; still renders are also supported. |
| Directing practice | A reusable skill for story, performance, lighting, framing, pacing, sound planning, and review. |

**Current limits:** previews are silent—the MP4 renderer explicitly disables audio. Character movement is not full facial or body performance. External AI services, automated screenplay-to-scene generation, mocap, and Seedance/MCP integration are not implemented. This is a research prototype, not a finished text-to-film product.

## Get started

The scripts are developed for macOS with a local Blender installation and Python 3. No API key or external AI account is required for the basic demos.

```bash
git clone https://github.com/galileoChr/rheo-research-film-directing.git
cd rheo-research-film-directing

# Build the basic scene, open it, then render a preview.
./scripts/build_scene.sh
./scripts/open_scene.sh
./scripts/render_preview.sh
```

The defaults produce `output/scene_001.blend` and `output/scene_001_preview.mp4`. If MP4 encoding fails, inspect `output/scene_001_preview_frames/` for the fallback image sequence.

Blender defaults to `/Applications/Blender.app/Contents/MacOS/Blender`. To use another installation:

```bash
export BLENDER_BIN="/path/to/Blender"
```

The executable is resolved from `BLENDER_BIN`, then [config/project.json](config/project.json), then the default application path. Scripts locate the repository root themselves; run the examples above from the checkout root so their relative scene paths resolve correctly.

For a multi-shot scene:

```bash
./scripts/build_scene.sh scenes/scene_003.json
./scripts/open_scene.sh output/scene_003.blend
./scripts/render_preview.sh output/scene_003.blend
```

## Example scenes

| Scene | What to explore | Assets |
| --- | --- | --- |
| [001 · First scene](scenes/scene_001.json) | Basic character and camera movement | Procedural |
| [002 · Multi-shot demo](scenes/scene_002.json) | Cuts, collision holds, and a ball/ramp/block vignette | Procedural |
| [003 · Loading dock](scenes/scene_003.json) | Five-shot coverage, blocking, depth, and camera motion | Procedural |
| [004 · Race track](scenes/scene_004_race_track.json) | A directed racing line, wheel spin, and corner lean | Procedural |
| [009 · Moonlit balcony](scenes/scene_009_moonlit_palace_balcony.json) | Atmospheric lighting and architectural framing | Included generated backdrop |
| [010 · Probability field](scenes/scene_010_probability_field.json) | Animated educational graphics | Procedural |
| [011 · Expectation and variance](scenes/scene_011_expectation_variance.json) | Explaining an idea through motion and spatial composition | Procedural |

Scenes 005–008 include experiments with imported tracks or vehicles. Local downloaded models are excluded from this repository, so inspect each scene's asset paths before building those examples. The standalone [illustrated-quant experiment](illustrated-quant/index.html) explores an illustrated presentation of related educational material.

## Directing before polishing

Use the [Direct short films skill](skills/direct-short-films/SKILL.md) to connect an intended audience experience to concrete filmmaking decisions:

1. Define the opening promise and the ending's payoff or emotional change.
2. Give each beat and shot a purpose.
3. Plan performance, framing, light, movement, and sound together.
4. Watch a complete rough sequence and identify what actually works.
5. Revise the most consequential problem before spending on finish.

The skill includes a [transcript-based synthesis](skills/direct-short-films/references/transcript-principles.md), a [practical craft and review guide](skills/direct-short-films/references/craft-and-review.md), and an [implementation map](skills/direct-short-films/references/repo-mapping.md). The original supplied interview transcript is archived with the references; the synthesis distinguishes the speaker's arguments from added practical techniques.

For use with an agent that supports local skills, copy `skills/direct-short-films` to its skill directory. The [ZIP package](dist/direct-short-films.zip) contains the same skill and references. An example request:

> Use $direct-short-films to turn this premise into a 45-second wordless short with a shot plan, motivated lighting, sound cues, and an ending that lands.

## Repository map

```text
scenes/                   Editable scene specifications
blender/                  Scene building, animation, lights, and rendering
scripts/                  Build, open, and preview commands
config/                   Local Blender executable and output defaults
assets/generated/         Included generated backdrops
docs/                     Directing scope, scene format, and README images
skills/direct-short-films/ Reusable directing guidance and references
dist/                     Packaged directing skill
illustrated-quant/        Standalone illustrated visualization experiment
output/                   Local renders and Blender files (Git-ignored)
```

See [scene format and examples](docs/scene-format.md) for JSON fields, character definitions, timed movement, waypoints, and multi-shot setup. Times are expressed in seconds and converted to Blender frames by the implementation.

## Research direction

The next useful milestone is a small, complete audiovisual directing exercise. That means a coherent beginning-to-end experience, a timed preview, provisional sound, and a review that produces concrete revisions.

The [scope document](docs/directing-scope.md) expands the priorities:

- Add repeatable, synchronized sound assembly and export.
- Improve performance, retiming, and lighting controls where actual film reviews expose gaps.
- Connect natural-language direction to editable scene specifications.
- Explore richer characters, body/facial performance, and AI-assisted rendering while preserving directorial control.

These are development directions, not currently available features.

## Troubleshooting

- **Blender executable not found:** set `BLENDER_BIN` or edit [config/project.json](config/project.json), then check that the executable exists.
- **Blender crashes before running Python:** try launching Blender directly and check the installed build and graphics support. A crash before the script starts may be an installation/runtime issue.
- **MP4 fails:** inspect the generated PNG sequence. The fallback location is controlled by the renderer's `--png-fallback-dir` argument and defaults to `output/scene_001_preview_frames/`, including for custom scenes unless explicitly overridden.
- **Missing asset:** use a procedural demo or provide the local model at the path referenced by the scene.
- **No audio:** expected in the current renderer; sound planning exists, but audio assembly/export remains future work.

The lightweight physics and collision systems support predictable previs, not a full character simulation. Changes to blocking or collision holds should be checked in playback because they can change the timing of a scene.
