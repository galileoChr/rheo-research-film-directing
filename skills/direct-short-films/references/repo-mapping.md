# Applying the skill to rheo-research-3d-directing

Inspected November 6, 2026. Paths below are relative to that repository's root, not the installed skill. Reinspect code before relying on this snapshot. For other projects, discover their equivalent controls rather than assuming these files exist.

The repo is an AI-assisted cinematic previs prototype: structured scene JSON → animated Blender scene → rendered preview. Its README also describes future AI, performance, and audio milestones. Do not confuse those intentions with existing support.

| Directing concern | Existing implementation | Use and limitation |
| --- | --- | --- |
| Total time and output size | `scenes/*.json`, `blender/scene_loader.py`, `blender/build_scene.py` | Scene metadata includes FPS, `duration_seconds`, and resolution. The loader validates required fields but does not prove story or shot-timeline coherence. |
| Shot order, cut timing, camera coverage | `blender/shots.py` | `start_time`, `end_time`, camera lens, positions, targets, follow offsets, arcs, and optional deterministic handheld movement. Cuts are camera markers at shot starts; changing an end time alone does not define the next cut. Verify actual playback and interval coverage. |
| Light and attention | `blender/lighting.py` | World/background, optional sky and sun, key/fill/rim, and extra area lights. The builder creates scene-level lighting. Per-shot animated lighting is not exposed as a general cue system here. Defaults are implementation choices, not artistic requirements. |
| Directed blocking | `blender/animation.py`, `blender/characters.py` | Character moves, timed waypoints, and collision holds. An inserted collision hold can alter intended pacing. Root movement does not implement facial acting, expressive eyelines, or vocal performance. |
| Render review | `blender/render.py`, `scripts/render_preview.sh` | MP4 preview with PNG fallback, plus still rendering support. Fast-preview color settings affect the look; judge through the actual output path. Inspect a whole sequence for timing. |
| Audio | `blender/render.py`, `configure_mp4` | `scene.render.ffmpeg.audio_codec = "NONE"`. The current preview path supplies no audible mix. A cue sheet or added JSON field alone will not change that. |
| Representative material | `scenes/scene_003.json`, `scenes/scene_009_moonlit_palace_balcony.json` | Loading-dock blocking/coverage and moonlit architecture/lighting provide possible test scenes. Their JSON alone cannot establish that the final images or pacing succeed. |

## Use today

Create a directing sidecar in a suitable project documentation location for the brief, beat table, attention/lighting plan, sound cue sheet, and review notes. Preserve existing scene JSON conventions. Translate only supported decisions into scene fields; explicitly mark the rest as manual work or proposed implementation.

Use the project's build and render scripts with explicit scene/output paths when implementing a requested experiment. Compare rendered frames for light and composition and a timed preview for movement and cuts. A screenshot is a composition aid; it does not validate timing, sound, or the complete arc.

## Candidate development order

1. Link shot IDs to beat intent and review notes in sidecar documents, with an existing short sequence as the first complete exercise.
2. Add a minimal sound assembly/export path when requested: time-based cues, explicit missing-asset reporting, synchronized output, and a repeatable listening check. Decide whether assembly belongs in Blender or a separate edit stage before extending the schema.
3. Add only the directing controls that concrete review shows are missing: lighting changes over time, expressive holds/eyelines, easier retiming, or audio transitions, for example.
4. Evaluate generative imagery against the same shot and sequence intentions. Stable identity, continuity, editability, and performance matter alongside visual finish.

This is proposed scope, not a claim that these features were implemented with the skill.
