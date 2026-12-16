# Worked Example: How Does a Self-Inking Stamp Re-Ink Itself?

**Example prompt.** Make a 30-second silent (no voiceover) vertical Short explaining a reversible-plate self-inking stamp following the 6-act formula. Deliver shot breakdown and animation prompt.

**Visual answer.** A bright yellow marker on one edge of the rubber die lets viewers track it throughout the flip. At rest, the rubber face rests upside-up against the ink pad. Pressing down pushes the pin along its guide slot, rotating the die 180 degrees onto the paper in ~0.25s (a full press-and-return cycle takes ~0.5s). Releasing lets the spring lift the carriage and flip the rubber face back onto the ink pad. Verify pin-guide geometry and exact flip duration on a physical specimen before final production; the script uses a schematic representation.

| Time | HUD speed / counter | Striped card + sub-bar | Camera and mechanical action | SFX / score |
| --- | --- | --- | --- | --- |
| 0.0–2.5s | `REAL SPEED` · `PRESS 01` | **HOW DOES A STAMP RE-INK?** / `180° FLIP IN 0.25 SECONDS` | 3/4 side view over white paper; hand presses the stamp and lifts to reveal a crisp leaf imprint (~0.5s per full press). | 132 BPM groove + dry paper thump |
| 2.5–4.5s | `2x -> 8x -> 32x -> 64x SLOW` | **TOO FAST TO SEE** -> **SLOWING 64x** | Same camera axis; outer dark-blue casing turns into a translucent Fresnel X-ray exposing the internal track. | Pitch-down brake + sub thump |
| 4.5–8.0s | `64x SLOW` · `STEP 01/05` | **(1) WHERE IS THE INK?** / `RUBBER FACE RESTS ON PAD` | Fixed top ink pad with yellow-edged rubber die pressed upside-up against it (~0.05s real time); leader lines call out `INK PAD`, `YELLOW EDGE`, `DIE PLATE`. | Crisp click + lock-on beep |
| 8.0–11.5s | `2x FASTER!` -> `32x SLOW` · `02/05` | **(2) WHAT STARTS THE FLIP?** / `DOWNSTROKE PUSHES GUIDE PIN` | Tight side detail as hand compresses carriage (~0.11s real time); guide pin enters the curved slot while spring begins compressing. | `2x` chime + spring tension tick |
| 11.5–15.5s | `2x FASTER!` -> `16x SLOW` · `03/05` | **(3) HOW DOES IT TURN 180°?** / `SLOT ROTATES THE PLATE` | Orbit slightly around the guide track (~0.25s real time); yellow edge swings smoothly from top to bottom as the rubber die completes the 180° flip. | `2x` chime + mechanical gear whirl |
| 15.5–19.0s | `2x FASTER!` -> `8x SLOW` · `04/05` | **(4) WHEN DOES IT PRINT?** / `FACE MEETS PAPER AT BOTTOM` | Pull wider to frame paper sheet (~0.44s real time through contact and lift); flipped die touches down and reveals the fresh leaf imprint. | `2x` chime + crisp stamp contact |
| 19.0–22.5s | `2x FASTER!` -> `4x SLOW` · `05/05` | **(5) HOW DOES IT RESET?** / `SPRING REVERSES THE FLIP` | Hand releases (~0.88s real time covering spring return and settle); pin travels back up the slot and flips the yellow edge flush onto the ink pad. | `2x` chime + spring snap + arpeggio |
| 22.5–25.0s | `4x SLOW` · `CYCLE FULL` | **ALL TOGETHER** / `PAD \| PIN \| FLIP \| PRINT \| RESET` | Wide X-ray overview showing one complete ~0.5s press-and-return cycle in 2.0s plus settle (2.5s total at 4x slow), highlighting the closed return path. | Full groove + cycle whoosh |
| 25.0–28.0s | `4x -> 2x -> REAL SPEED` | **SPEEDING BACK TO REAL TIME** | Arcade speedometer sweeps to red as paper advances, casing solidifies back to opaque, and successive imprints accelerate to full speed. | Tempo ramp 132->158 BPM + riser |
| 28.0–30.0s | `REAL SPEED` · `PRESS 01` | **READY FOR THE NEXT ONE** / `SEAMLESS RE-INK LOOP` | Exact return to the `0.00s` framing and pose with the stamp lifted cleanly over fresh paper. | Clean 132 BPM seamless loop |

**Materials.** Custom dark-blue casing, base frame, two-tone die plate with leaf relief, fixed top ink pad, guide pin, slot track, spring, paper sheet, and stylized hand. The yellow edge stripe stays locked to the same physical edge throughout rotation.

**Animation prompt.** "Animate a single vertical self-inking stamp in side cut-away view following the 6-act retro-3D formula. Keep base, ink pad, and paper fixed in world space. Constrain the plate pivot to the guide track. Track one yellow edge stripe as the rubber face rotates from facing up to facing down across numbered steps (1)-(5), show one full ~0.5s cycle at 4x slow-motion, ramp speed back to real speed, and close on the exact `0.00s` pose."

**Bench check.** All 6 acts fit within 30.0s with physically consistent slow-motion math (`4.0s / 16 = 0.25s` flip; `2.0s / 4 = 0.50s` full press-and-return cycle). Every full press yields one imprint; every return leaves the rubber face back against the ink pad. Guide geometry, mobile text legibility, and contact timing must be verified in a test render.
