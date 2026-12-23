# Three.js Prompt Template & Worked Example (2D in 3D)

## Reusable generation prompt

Create an original vertical Three.js scene (9:16, 30 fps, ~52–60s) about **[topic]** for **[audience]**. Central visual paradox: **[visual question]**. First deliver the narrated script (~155–175 words/min) and shot table; then deliver runnable code, exact Three.js version, and execution steps. Use original art, characters, and audio only.

Required direction rules:
- **0–3s:** Open mid-gesture and cut within 1.5s to the consequence at another scale.
- **2D characters in a 3D world:** Large light face with thick black outline, 3+ instant-swap comedic/dramatic expressions, solid-color capsule body per role, and real contact shadows on the textured 3D floor.
- **Fast cuts (1.5–3s):** Alternate reaction close-ups, diegetic screens/signs in the set, and at least one **side cross-section slice** revealing the hidden cause.
- **Word-by-word captions:** 1–2 words at a time, heavy bold white with thick black outline, centered near ~65% height, timed to final voice timestamps.
- **Audio:** Score shifting mood across setup, escalation, and reveal + synchronized physical SFX and a brief silence beat before the twist.
- **Deterministic timeline `t`:** Every camera pose, animation, and caption depends purely on `t` in seconds for reproducible inspection and clean 30 fps export.

## Worked original example — The Upside-Down Tree (52s)

Topic: pinhole camera (camera obscura). Paradox: why does an outside tree appear upside down inside a closed box?

| Time | Brisk narration | 2D-in-3D action, camera, and lighting | Caption (1–2 words) & audio |
| --- | --- | --- | --- |
| 00–04s | "Poke one tiny hole in this box, and the whole world flips upside down." | Close-up of a hand sliding open a tiny flap; cut at 1.5s to the inverted treetop glowing on the rear interior screen. 2D face widens eyes in shock. | Highlight: `world` / `flips!`. Crisp click + curiosity chord. |
| 04–12s | "Lia swore the box was inverted. She slapped red tape on the top and checked again: still upside down!" | Medium side shot on checkerboard floor; Lia sticks red tape on the top edge, tilts head with sweat drop, peers back inside. | Highlight: `red tape` / `top!`. Tape rip SFX + playful bed. |
| 12–21s | "She plugged the pinhole with her finger. The tree vanished instantly. Lifted it: right back!" | 3/4 detail preserving window axis; finger covers and uncovers hole, interior image blacks out and returns in exact sync. | Highlight: `gone!` / `back!`. Two dry pops + 0.3s hard silence. |
| 21–33s | "Look inside: light from every point on the tree can only squeeze through this one pinhole. Follow light from the crown..." | **Side cross-section slice** revealing outside tree, pinhole, and rear wall. A golden ray travels straight through the hole down to the bottom of the screen. | Highlight: `only` / `here`. Luminous whoosh + suspense layer. |
| 33–44s | "...now follow light from the trunk. It crosses the exact same point and climbs straight to the top wall!" | Locked camera on cross-section; a cyan ray crosses the golden ray forming a crisp `X` at the pinhole and illuminating the top of the screen. | Highlight: `crosses` / `in X!`. Two bright chimes on impact. |
| 44–52s | "The box never flipped. Straight-line light turned the whole scene over without a single lens!" | Return to opening close-up: red tape intact on top, inverted tree on screen, Lia grins pointing at the pinhole. | Highlight: `straight` / `no lens!`. Resolving final chord. |

**Post-render verification checklist:** inspect `t = 16s` (covered pinhole turns screen dark), `t = 39s` (`X` ray crossing legible in cross-section), `t = 50s` (red tape still on the same top face as shot 1), word-by-word caption sync, and zero-error MP4 decode.
