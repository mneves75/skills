# Worked Example: How Does a Self-Inking Stamp Re-Ink Itself?

**Example prompt.** Make a 30-second silent (no voiceover) vertical Short explaining a reversible-plate self-inking stamp. Deliver shot breakdown and animation prompt.

**Visual answer.** A bright yellow marker on one edge of the rubber die lets viewers track it throughout the flip. At rest, the rubber face rests upside-up against the ink pad. Pressing down pushes the pin along its guide slot, rotating the die 180 degrees onto the paper. Releasing lets the spring lift the carriage and flip the rubber face back onto the ink pad. Verify pin-guide geometry and exact flip angle on a physical specimen before final production; the script uses a schematic representation.

| Time | Camera and mechanical action | Proposed text and SFX |
| --- | --- | --- |
| 00–04s | 3/4 side view over white paper; hand presses the stamp and lifts to reveal a clean leaf imprint. | "WHERE DOES THE NEXT STAMP'S INK COME FROM?" Dry contact thump on paper. |
| 04–08s | Same axis; outer housing fades to translucent X-ray. Ink pad stays fixed at top. Yellow edge mark highlights the die pressed against the pad. | "AT REST, THE FACE TOUCHES INK." HUD: `REST`. |
| 08–15s | Tight side detail in slow motion. Carriage descends; pin follows guide slot and flips the plate. Hold the frame where the rubber face turns from up to down. | "THE GUIDE FLIPS THE PLATE." HUD: `DOWNSTROKE`. |
| 15–19s | Pull slightly wider to include the paper. Plate finishes descent and meets the sheet; reveal the crisp imprint as rubber lifts. | "NOW IT PRINTS." Crisp click on contact frame. |
| 19–25s | Keep base and paper anchored in frame. Hand releases, spring expands, plate reverses its flip and returns flush against the ink pad. | "ON RELEASE, IT RETURNS TO INK." HUD: `RETURN -> REST`. |
| 25–30s | Housing solidifies, paper shifts sideways, gesture repeats at real speed, reframing lifted stamp identically to frame `0.00s`. | "READY FOR THE NEXT ONE." Second contact thump + seamless loop. |

**Materials.** Custom dark-blue casing, base frame, two-tone die plate with leaf relief, fixed top ink pad, guide pin, slot track, spring, paper sheet, and stylized hand. The yellow edge stripe stays locked to the same physical edge throughout rotation.

**Animation prompt.** "Animate a single vertical self-inking stamp in side cut-away view. Keep base, ink pad, and paper fixed in world space. Constrain the plate pivot to the guide track. Track one yellow edge stripe as the rubber face rotates from facing up to facing down. Reveal the stamped mark only after contact and lift-off. On release, return the face flush against the ink pad. Preserve camera axis across slow-motion and real-speed passes."

**Bench check.** Six shots cover 30 seconds. Every full press yields one imprint; every return leaves the rubber face back against the ink pad. Guide geometry, mobile text legibility, and contact timing must be verified in a test render.
