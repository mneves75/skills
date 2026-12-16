---
name: mneves-shorts-2d-in-3d
description: Direct 50-62s vertical 9:16 micro-stories with expressive 2D characters in textured 3D worlds, word-by-word captions, and cross-section reveals.
license: Apache-2.0
---

# From Gesture to Twist (2D Characters in 3D Worlds)

Tell a curiosity, paradox, or true micro-story in **50–62 vertical seconds (9:16)** combining expressive 2D cutout/billboard characters (bold outlines, instant facial swaps) inside textured 3D environments, driven by brisk narration, visual humor, and a **spatial cross-section or scale-shift reveal**. See the [Three.js prompt template and worked 52-second example](references/threejs-prompt-and-example.md).

## Narrative structure (5 beats, fast pacing)

1. **0–3s — Absurd-consequence hook:** Open mid-gesture already stating the surprising outcome (*"If you do X, you never come back..."* / *"He dug a tunnel that led nowhere outside..."*). Cut within 1.5s from the gesture to the macro scale of the consequence.
2. **3–15s — The rule or paradox:** Establish who forbids it or why the attempt seems impossible. Use diegetic displays inside the 3D scene (control monitor, warning sign, phone screen, wall map) to reinforce the conflict without walls of text.
3. **15–32s — Forbidden action and escalation:** The protagonist persists or breaks the rule. Mark time shifts with clear lighting changes (for example cool blue-violet night with a warm ground pool). Intercut sharp reaction close-ups of bystanders, coworkers, or guards.
4. **32–48s — Mechanical or logical twist (`cross-section`):** Answer *"how/why?"* by slicing the 3D environment open in **cross-section** (soil layers, exterior pipes, conveyor X-ray, box interior) or zooming into a microscopic detail (crystals, particles, light rays).
5. **48–62s — Ironic closure / clean payoff:** Return to the opening consequence now fully understood, closing on a high-impact frame and clean visual resolution.

## Art direction, camera, and captions

- **2D x 3D contrast:** Characters have a large light head with thick black outlines, miniature-legible eyes/brows/mouth, a distinct solid-color capsule body per role (e.g., yellow rookie, orange inmate), and thin black limbs with **real contact shadows on the 3D floor**. Swap expressions abruptly for comedic timing (sweat drop, shock, smug grin, glasses, simple lip-sync on short exclamations).
- **Lived-in 3D world:** Reserve perspective, painted textures, geometric floors (checkerboard, grates, soil strata), and directional lighting for the set. Embed legible diegetic interfaces inside the scene.
- **Cut rhythm:** Cut or change framing every **1.5–3.0s**, locked to the keyword introducing new information. Alternate tight reaction close-ups, cross-section slices, and wider spatial shots.
- **Word-by-word captions:** Show **1 to 2 words at a time** in heavy bold white type with thick black stroke and drop shadow, centered in the lower-middle band (~65% height), always clear of character faces and Shorts/Reels UI overlays.

## Audio and narration

- **Voice:** Energetic, conversational, fluid narration (**~155–175 words/min**; prefer human voiceover or expressive neural TTS, never flat robotic speech). Weave brief theatrical character micro-lines into the narration rhythm.
- **Act-driven score:** Light/mischievous motif in the opening, tense/stealthy layer during the forbidden act, and an energy shift or **0.3s hard silence cut** right before a punchline or reveal.
- **Dense comic SFX:** Pair every physical action with a tight sound effect (flush, radio static, shovel scrape, metallic slam, alert beep, notification pop, sparkle) while keeping speech clearly dominant in the mix.

## Implementation and acceptance criteria

- Drive camera, 2D poses, cross-section cuts, word-by-word captions, and SFX from a single deterministic timeline `t` in seconds (30 fps), whether rendered in **Three.js** or an equivalent deterministic renderer (e.g., ModernGL + FFmpeg).
- **Acceptance criteria:**
  1. Muted: gesture -> consequence -> spatial reveal remains unmistakable.
  2. With audio: captions lock to exact spoken word timestamps, voice stays 100% intelligible over score/SFX, and no limb clips through props.
  3. On final MP4 delivery: inspect sampled frames across every beat and verify clean decoding (`ffmpeg -v error -i file.mp4 -f null -`).
