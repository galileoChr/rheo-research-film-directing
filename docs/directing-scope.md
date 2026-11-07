# Directing scope for the AI Film Engine

The aim is to make short films whose story or intended experience works as a whole. The supplied interview argues that better image-making tools only become valuable filmmaking tools when artists can control attention, performance, lighting, timing, pacing, consistency, and structure. This repo can become a place to practice those decisions and improve the tools through complete short exercises.

The reusable entrypoint is [Direct short films](../skills/direct-short-films/SKILL.md). Its [29-part transcript synthesis](../skills/direct-short-films/references/transcript-principles.md) covers the craft, feedback, collaboration, technology, and production lessons. The [original transcript](../skills/direct-short-films/references/source-transcript.txt) is preserved unchanged for checking details. The [practical guide](../skills/direct-short-films/references/craft-and-review.md) includes a sound workflow and a worked directing example. Sound techniques are our addition: the interview itself gives little concrete audio instruction.

## What we are developing

For each short, make a compact directing package:

- A premise or experiential intention, audience, duration, constraints, and intended ending.
- A beat/shot plan connecting each moment to a change in audience understanding or feeling.
- Observable performance and blocking notes, including nonverbal meaning.
- Camera and lighting decisions that guide attention and support the chosen style.
- A sound cue sheet covering the relevant dialogue, ambience, effects, music, and silence.
- A complete timed previs or rough cut, a focused critique, and a record of the next revision.

These are working artifacts, sized to the film. A lighting experiment needs a clear question and comparison; it need not produce every document again. An educational visualization may center on a change in understanding rather than a character conflict. An evocative film may center on a progression of feeling rather than a conventional plot.

## What matters in review

| Area | Question that determines the next decision |
| --- | --- |
| Story and ending | What is promised, what changes, and what makes the final moment land? |
| Attention and light | Can viewers notice the important action at the intended moment while retaining the chosen mood? |
| Performance | Do action, eyelines, reaction, and delivery reveal intention or subtext? |
| Camera and continuity | Does coverage reveal useful information and sustain coherent space, identity, and style? |
| Timing and pacing | Is there enough time to perceive and respond, with unnecessary delay removed? |
| Sound | Do audible cues, perspective, clarity, dynamics, and silence support the image and edit? |
| Feedback | What did someone actually experience, and which note is an observation versus a suggested fix? |
| Production | Which change most improves the film within the available time, budget, and capabilities? |

A successful review distinguishes what was seen or heard from what remains hypothetical. A good still does not prove a good sequence. A successful trailer does not prove a sustained film. Do not let polishing an individual frame replace fixing an unclear action or an unearned ending.

## Where the repo stands

The [implementation mapping](../skills/direct-short-films/references/repo-mapping.md) records the inspected files and limits. Camera cuts and trajectories, lighting controls, blocking, and previews already provide a base for craft experiments. Character root movement is not full acting. Scene-level lights are not a general animated lighting-cue system. Most immediately, the preview renderer sets the audio codec to `NONE`, so it cannot demonstrate a finished audiovisual result.

Creative instructions that do not have an implementation belong in a sidecar directing plan until the relevant control is built. Unknown JSON keys may not produce an error, but that does not mean they affect the result.

## Proposed next work

**First: complete one small directing exercise.** Choose a scene or new premise and define its beginning-to-end change. Create a timed plan, use available controls for a rough previs, and prepare provisional sound externally if necessary. Review the full sequence before adding detail. Completion means the intended experience can be assessed, not that every asset is final.

**Then: make audio part of the repeatable preview.** Define a modest cue format and assembly path, align cues to the scene timeline, preserve intelligibility, and export audible synchronized media. Completion means a real cue can be heard at the intended beat and stays aligned after retiming. Implementation and listening checks remain future work.

**Then: add controls revealed by actual failures.** Translate specific review findings into minimal technical tasks. For example: “the important gesture falls into shadow during the move” may require revised staging or a timed lighting adjustment; “the reaction disappears after collision correction” may require improved blocking or retiming. Avoid building an unrestricted feature inventory in advance of a film's needs.

**Throughout: preserve outside input and revision time.** Seek useful feedback across artistic and technical perspectives. Keep clear decision ownership, treat suggestions as hypotheses, and make room for late discoveries. Solo production remains supported; independent voices can still improve it. Neither crew size nor cost reduction is the measure of success.

## Using the skill again

Example requests:

> Use $direct-short-films to turn this premise into a 45-second wordless short with a shot plan, motivated lighting, sound cues, and an ending that lands.

> Use $direct-short-films to review this rough cut. Prioritize story clarity, pacing, sound, and the final beat. Separate observed problems from proposed fixes.

> Use $direct-short-films to improve the moonlit balcony scene's attention and camera pacing. Inspect the current JSON and implementation before proposing edits.

The skill is portable as a folder. A verified copy was installed at `~/.agents/skills/direct-short-films` on this machine on November 6, 2026. The versioned source lives in `skills/direct-short-films` in this repository; future source edits need to be copied to the local installation and the ZIP rebuilt. The [complete ZIP package](../dist/direct-short-films.zip) is available for transfer or account upload.

Local Codex installation is separate from ChatGPT account installation. Current official documentation describes user-wide local discovery in `~/.agents/skills` and ChatGPT uploads through Plugins → Skills → Create → Upload from your computer, where available. Local installation does not establish account synchronization. Sources: [Build skills](https://learn.chatgpt.com/docs/build-skills), [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt). These product details were checked November 6, 2026.
