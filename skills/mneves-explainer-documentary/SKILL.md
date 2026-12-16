---
name: mneves-explainer-documentary
description: Plan and script Vox-style journalistic explainer documentaries from a verifiable question with 2.5D archive collages, maps, diagrams, and audio pacing.
license: Apache-2.0
---

# Explainer Documentary (Editorial Journalistic Style)

Open with concrete evidence the viewer can examine and pose a question whose answer reframes that opening image. Combine **verifiable reporting**, **clear journalistic narration**, **2.5D parallax archive collages**, and **maps/diagrams integrated with primary artifacts**. See the [audited study of three editorial references](references/reference-study.md) and the [worked 90-second gear-ratio script](references/gears-example.md).

## From topic to assembly

1. **Question and scope:** Write the central question, provisional thesis, and what evidence could falsify it. Define target audience, duration, and aspect ratio (default **16:9**). Match runtime to actual evidence density.
2. **Primary-source reporting:** For every central claim, record primary source, relevant passage, date, and scope. Separate documented fact, interpretation, and hypothesis. Flag gaps as open items and label reconstructions or archival credits on screen.
3. **Choose the visual spine by subject:**
   - **History / Geopolitics:** Recurring map with an **animated timeline bar at the bottom** filling territories/borders by year; interrupt the map with archive collages and headlines to explain each turning point, then return to the map to show the consequence.
   - **Technology / Engineering:** Open on a concrete photograph or physical part with **animated graphic callouts directly over the object** (outline, arc, label with marker), transition to a **clean vector technical diagram** comparing versions on the same scale, and animate one variable at a time.
   - **Science / Data:** Present an intuitive everyday belief, contrast it with measured data (bar or scatter chart with visible source), and state the limits of the conclusion before discussing implications.
4. **Editorial graphic language:**
   - **2.5D collages:** White-bordered archival photos floating over maps or textured surfaces with subtle camera movement (parallax/Ken Burns) and depth of field.
   - **Editorial typography:** High-contrast serif paired with italics or an accent color for places, dates, and chapter cards; animated red/accent underline or strikethrough on turns; **word-by-word yellow highlighter sweeps** over real headlines and primary documents.
   - **Continuous visual cadence:** Introduce a shot change or new graphic layer every **2.5–5 seconds** — never hold a completely static photo or chart longer than 4 seconds.
5. **Voice, score, and editorial SFX:**
   - **Narration:** Calm, steady, articulate journalistic cadence (**~140–155 words/min**; prefer human voiceover or high-naturalness neural TTS). Insert **deliberate 0.5–1.2s pauses** right when a major number, new chart, or striking image enters.
   - **Layered score:** Minimalist instrumental bed (pizzicato/staccato strings, subtle bass, light percussion) starting at `0:00`, sustaining investigative tension without competing with speech (~-16 to -20 dB ducking under narration) and shifting motif at chapter turns.
   - **Subtle editorial SFX:** Crisp dry ticks/clicks as dates and labels appear, soft whooshes on map flights, and light marker swipes on highlighted quotes.
6. **Two-column script and production:** In the audio column, the voice asks and interprets; in the visual column, the viewer inspects the evidence directly. Record the guide voice before final animation, time every cut to real pauses, and when delivering video, watch the exported MP4 and verify full decoding (`ffmpeg -v error -i file.mp4 -f null -`).

## Deliverables and review criteria

Deliver title, central question, thesis, claim-by-claim source table, continuous-time two-column script, graphic shot prompts (start frame, changing variable, end frame, fixed anchors), and credit/asset list.

Run four checks before delivery:
1. **Mute pass:** Is the core change on each map, diagram, or chart readable without extra captions?
2. **Audio-only pass:** Does the story flow with journalistic rhythm and real breathing pauses?
3. **Voice + image pass:** Does narration claim only what the cited sources actually prove?
4. **Finish pass:** Are sources/credits legible, music balanced beneath speech, and all dead static holds (>4s) eliminated?
