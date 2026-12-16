---
name: mneves-shorts-mechanism-inside
description: Direct 28-32s retro-3D arcade-style vertical engineering Shorts with stepped slow-motion, numbered cards, X-ray views, speed ramp, and seamless loop.
license: Apache-2.0
---

# The Mechanism Inside (Retro 3D Engineering Formula)

Turn an everyday action that happens too fast to see into a **28–32 second vertical Short (9:16)** with retro 3D video-game aesthetics (PS1/arcade crisp), nonstop motion, and a **seamless loop**. The explanation is **visual-first**: viewers follow the physical or signal path inside the machine in stepped slow-motion, then watch it ramp exponentially back to real speed.

See worked templates in [`references/stamp-example.md`](references/stamp-example.md) (physical mechanism) and [`references/llm-engine-example.md`](references/llm-engine-example.md) (software/AI system).

## Mandatory 6-act script structure (~32s)

1. **0.0–2.5s — Hook at `REAL SPEED`:** Object or interface running in everyday use at real speed. Top striped card with a crisp question (`HOW DOES [X] WORK?`) + impact banner with a real or scale metric (`15,360 RPM`, `128 MOVES/SEC`, `80 TOKENS/SEC`).
2. **2.5–4.5s — Dive and stepped slow-down:** Card `TOO FAST TO SEE`. The speed bar drops in visible steps (`8x -> 64x -> 256x/1024x SLOW`) synced to a pitch-down brake SFX. Camera dives into the object while the outer shell turns into a **translucent Fresnel-edge X-ray**.
3. **4.5–24.5s — Numbered tour `(1)` to `(5)` or `(6)` (3–4s per stage):** Follow the real causal flow (input -> transform -> core mechanism -> processing -> output):
   - Striped card with red circular badge `(N)` and direct question (`HOW DOES IT READ TEXT?`, `WHAT SPINS THE SHAFT?`).
   - **+0.8 to 1.2s later**, reveal a short answer sub-bar (`SPLITS INTO TOKENS`, `COILS PULL THE MAGNET`).
   - Camera orbits or glides continuously around the moving 3D assembly.
   - **Leader lines** projected from true 3D coordinates call out 2–3 active parts per shot.
   - **Live mini-meters** (`REAL TIME: 0.2 MS`, force/focus/layer bars) reinforce cause and effect.
   - On each transition, flash `2x FASTER!` on the HUD as the segmented progress bar climbs one notch.
4. **24.5–26.8s — `ALL TOGETHER` in full X-ray:** Camera pulls back to show the full machine running in unison inside its translucent shell, with a color-coded pipeline strip (`A | B | C | D | E`), overview labels, and the **return loop path**.
5. **26.8–30.0s — Exponential speed-ramp climax:** Speed doubles every ~0.85s (`8x -> 4x -> 2x -> REAL SPEED`), paired with an **animated arcade speedometer** sweeping into the red, rising music BPM, particle burst, and the outer shell solidifying back to opaque.
6. **30.0–32.0s — Seamless loop:** Return to the exact framing and pose of frame `0.00s` at `REAL SPEED`, confirming the explanation as the Short replays automatically.

## Art direction, 3D rendering, and HUD (9:16)

- **Retro-game 3D look:** Render the 3D scene crisp at low native resolution (`360x640`) and upscale `3x` with `NEAREST` to `1080x1920` (or equivalent pixel-crisp shader). Use hybrid cel-shaded + specular lighting over a deep studio navy background, high-contrast saturated materials (industrial yellow, electric cyan, coral, PCB green, cream), and a separate alpha-blended Fresnel X-ray pass.
- **Always-live top HUD:** Left = speed multiplier (`REAL SPEED` / `Nx SLOW` / `2x FASTER!` flash); center = 8-block segmented bar; right = digital odometer (`RPM`, `STEP 01/05`, `TOKENS/S`). Keep cards below top safe margins and bottom tickers above mobile player UI.
- **Zero occlusion and zero clipping:** Keep pillars, brackets, and arms behind or beside focal parts so nothing blocks camera sightlines. Preserve side margins so every module and bar stays 100% inside the vertical frame.
- **Typography and glyphs:** Heavy condensed ALL-CAPS display font with the key word highlighted in red. Avoid glyphs missing from the font (replace symbols like `↔` with `+` or `and`).

## Audio direction

- **Default: NO spoken voiceover.** Storytelling is 100% visual (cards + callouts + HUD) powered by a **driving synth-funk / chiptune track** reacting to timeline speed: full groove at `REAL SPEED` (~132 BPM), vinyl/synth pitch-down brake during slow-down (`2.5–4.5s`), tight groove through numbered stages (`116–124 BPM`), and accelerating riser into the climax (`26.8–30.0s`).
- **Frame-accurate SFX:** Key/trigger clicks, mechanical impacts, lock-on beeps, confirmation arpeggios, and a `2x FASTER!` chime on every gear shift. Normalize final master to `-14 LUFS`.
- **Optional voiceover:** Add concise natural narration only if explicitly requested; keep lines ultra-short (3–6 words) locked to card cadence without extending runtime.

## Production and acceptance criteria

1. Freeze the shared timeline (exact seconds at 30 fps) before generating audio and 3D passes.
2. Render and **inspect the exported MP4 frame by frame** to catch clipped framing, occluded parts, callout/card collisions, and broken glyphs — never deliver without visual review.
3. Verify clean decode (`ffmpeg -v error -i file.mp4 -f null -`) and confirm the Short reads cleanly both with audio and muted.
