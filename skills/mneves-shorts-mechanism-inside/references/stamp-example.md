# Worked Example: How Does a Self-Inking Stamp Re-Ink Itself?

**Example prompt.** Make a 30-second silent (no voiceover) vertical Short explaining a reversible-plate self-inking stamp following the 6-act formula. Deliver shot breakdown and animation prompt.

**Visual answer.** A bright yellow marker on one edge of the rubber die lets viewers track it throughout the flip. At rest, the rubber face rests upside-up against the ink pad. Pressing down pushes the pin along its guide slot, rotating the die 180 degrees onto the paper. Releasing lets the spring lift the carriage and flip the rubber face back onto the ink pad. Verify pin-guide geometry and exact flip angle on a physical specimen before final production; the script uses a schematic representation.

| Time | HUD speed / counter | Striped card + sub-bar | Camera and mechanical action | SFX / score |
| --- | --- | --- | --- | --- |
| 0.0–2.5s | `REAL SPEED` · `PRESS 01` | **HOW DOES A STAMP RE-INK?** / `180° FLIP IN 0.2 SECONDS` | 3/4 side view over white paper; hand presses the stamp and lifts to reveal a crisp leaf imprint. | 132 BPM groove + dry paper thump |
| 2.5–4.5s | `8x -> 64x -> 256x -> 512x SLOW` | **TOO FAST TO SEE** -> **SLOWING 512x** | Same camera axis; outer dark-blue casing turns into a translucent Fresnel X-ray exposing the internal track. | Pitch-down brake + sub thump |
| 4.5–8.0s | `512x SLOW` · `STEP 01/05` | **(1) WHERE IS THE INK?** / `RUBBER FACE RESTS ON PAD` | Fixed top ink pad with yellow-edged rubber die pressed upside-up against it; leader lines call out `INK PAD`, `YELLOW EDGE`, `DIE PLATE`. | Crisp click + lock-on beep |
| 8.0–11.5s | `2x FASTER!` -> `256x SLOW` · `02/05` | **(2) WHAT STARTS THE FLIP?** / `DOWNSTROKE PUSHES GUIDE PIN` | Tight side detail as hand compresses carriage; guide pin enters the curved slot while spring begins compressing. | `2x` chime + spring tension tick |
| 11.5–15.5s | `2x FASTER!` -> `128x SLOW` · `03/05` | **(3) HOW DOES IT TURN 180°?** / `SLOT ROTATES THE PLATE` | Orbit slightly around the guide track; yellow edge swings from top to bottom as the rubber die flips face-down. | `2x` chime + mechanical gear whirl |
| 15.5–19.0s | `2x FASTER!` -> `64x SLOW` · `04/05` | **(4) WHEN DOES IT PRINT?** / `FACE MEETS PAPER AT BOTTOM` | Pull wider to frame paper sheet; flipped die touches down and lifts to reveal the fresh leaf imprint. | `2x` chime + crisp stamp contact |
| 19.0–22.5s | `2x FASTER!` -> `32x SLOW` · `05/05` | **(5) HOW DOES IT RESET?** / `SPRING REVERSES THE FLIP` | Hand releases; spring expands upward, pulling the pin back along the slot so the yellow edge flips back onto the ink pad. | `2x` chime + spring snap + arpeggio |
| 22.5–25.0s | `16x SLOW` · `CYCLE FULL` | **ALL TOGETHER** / `PAD \| PIN \| FLIP \| PRINT \| RESET` | Wide X-ray overview of the entire stamp cycling smoothly in unison, highlighting the closed return path to the pad. | Full groove + cycle whoosh |
| 25.0–28.0s | `8x -> 4x -> 2x -> REAL SPEED` | **SPEEDING BACK TO REAL TIME** | Arcade speedometer sweeps to red as paper advances, casing solidifies back to opaque, and successive imprints accelerate. | Tempo ramp 132->158 BPM + riser |
| 28.0–30.0s | `REAL SPEED` · `PRESS 01` | **READY FOR THE NEXT ONE** / `SEAMLESS RE-INK LOOP` | Exact return to the `0.00s` framing and pose with the stamp lifted cleanly over fresh paper. | Clean 132 BPM seamless loop |

**Materials.** Custom dark-blue casing, base frame, two-tone die plate with leaf relief, fixed top ink pad, guide pin, slot track, spring, paper sheet, and stylized hand. The yellow edge stripe stays locked to the same physical edge throughout rotation.

**Animation prompt.** "Animate a single vertical self-inking stamp in side cut-away view following the 6-act retro-3D formula. Keep base, ink pad, and paper fixed in world space. Constrain the plate pivot to the guide track. Track one yellow edge stripe as the rubber face rotates from facing up to facing down across numbered steps (1)-(5), show the full X-ray cycle, ramp speed exponentially back to real speed, and close on the exact `0.00s` pose."

**Bench check.** All 6 acts fit within 30.0s with exact 2x speed-halving steps (`512x -> 256x -> 128x -> 64x -> 32x -> 16x -> 8x -> 4x -> 2x -> REAL SPEED`). Every full press yields one imprint; every return leaves the rubber face back against the ink pad. Guide geometry, mobile text legibility, and contact timing must be verified in a test render.
