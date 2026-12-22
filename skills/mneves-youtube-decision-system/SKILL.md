---
name: mneves-youtube-decision-system
description: "Research, package, script, direct and diagnose YouTube videos: long-form, journalistic explainer documentaries and vertical Shorts, including 2D-in-3D stories and inside-the-mechanism explainers."
license: Apache-2.0
---

# YouTube as a Series System

Treat every YouTube video as a **series reliability system**: **Research -> Idea -> Packaging -> Hook -> Delivery/Editing -> Post-Publish Diagnosis**. Each stage is a **single point of failure (SPOF)**. Five decisions that are each "90% right" drop end-to-end odds to roughly 59% (`0.9^5`). What wins on YouTube is **decision quality**, not excess effects or gear.

Read [`references/reference-and-diagnostics.md`](references/reference-and-diagnostics.md) on demand for:
- dissected reference cases (Instantly/Hormozi demand stacking, Gary Vee packaging, 842k-view training);
- adaptation table comparing **Long-Form (16:9)** and **YouTube Shorts (9:16)**;
- post-publish diagnostic matrix and pre-publish SPOF audit checklist.

## Choose the production format

Once the topic is settled, pick the format that fits it and read its file before scripting. The
format file owns structure, direction, audio and delivery checks. The six stages below own topic,
packaging, hook and diagnosis. Where the two disagree, the format file wins.

| Format | Fits | Read | Worked examples |
|---|---|---|---|
| Standard long-form or Short | A lesson, demonstration, opinion or interview | The stages below | [Reference cases](references/reference-and-diagnostics.md) |
| Explainer documentary (16:9) | A verifiable question answered with primary sources, maps and archive material | [format-explainer-documentary.md](references/format-explainer-documentary.md) | [90-second gear script](references/explainer-gears-example.md), [study of three references](references/explainer-reference-study.md) |
| 2D characters in a 3D world (9:16, 50–62s) | A curiosity, paradox or true micro-story carried by characters | [format-shorts-2d-in-3d.md](references/format-shorts-2d-in-3d.md) | [Three.js prompt and 52-second script](references/shorts-2d-in-3d-example.md) |
| Inside the mechanism (9:16, 28–32s) | How a machine or software system works inside, without voiceover by default | [format-shorts-mechanism-inside.md](references/format-shorts-mechanism-inside.md) | [Self-inking stamp](references/shorts-mechanism-stamp-example.md), [language model](references/shorts-mechanism-llm-example.md) |

When the user brings a settled topic and asks only for a script, direction or a generation prompt,
start at stage 4 and say that stages 1 to 3 were not run. A product launch film belongs to
`mneves-motion-film` when it is installed.

## Required workflow (6 stages)

Run the stages in order. Do not advance to the next stage until the exit criterion is met with observable evidence. Label unverified figures `[TO CONFIRM]` and preserve all approval gates before publishing or editing live channel assets.

### 1. Research the live platform first (counter bounded rationality)

Decisions stay trapped in **bounded rationality** when they rely on intuition, what the creator thinks the audience "should" learn, or generic AI brainstorms. Observe the real platform before proposing topics or titles.

1. Search YouTube for the exact terms the target viewer types to solve their real pain point.
2. Collect 5 to 10 real videos from the niche and adjacent niches (title, thumbnail, views, upload age, channel size).
3. Record recurring framing patterns winning right now.

**Exit criterion:** a list of verified platform videos grounding stages 2 and 3.

### 2. Validate the idea by revealed preference (floor, ceiling, demand stacking)

Choose topics from **revealed preference** (what viewers actually click and watch), not stated preference.

1. **Floor:** estimate the median views of decent videos on the topic.
2. **Ceiling:** identify the top reach achieved by standout videos on the topic.
3. **Authenticity:** verify peaks come from genuine organic demand (filter out paid traffic, bots, or artificial spikes).
4. **Active demand:** confirm the topic still attracts recent views and search interest today rather than a dead past trend.
5. **Viability and demand stacking:** approve only topics whose floor already justifies production. Then evaluate whether connecting the problem to a higher-attention entity, milestone, case study, or phenomenon expands the addressable audience and lifts the ceiling without losing core viewer fit.

**Exit criterion:** approved topic thesis with observed floor/ceiling, active-demand evidence, and an explicit demand-stacking decision.

### 3. Package title + thumbnail to win the click without overfitting

In the feed, the video competes for a single click against dozens of alternatives. Title and thumbnail must earn the click **and** make a promise the video can genuinely fulfill.

1. **Identify a real pattern:** choose framing patterns that won repeatedly across distinct topics or audiences (a single isolated outlier is not a pattern).
2. **First-principles test (anti-overfitting):** state *why* the framing creates psychological urgency or curiosity and verify that the same premise holds in your niche today. If it does not hold, discard the template.
3. **Design the thumbnail for one glance:** ensure two functions on mobile and desktop:
   - visually stand out in the feed;
   - communicate in under one second with minimal anchors (subject/authority, instant audience signal, and short curiosity-gap text).
4. **Thumbnail <-> title synergy:** use the thumbnail to open curiosity or tension and the title to supply enough context to trigger the click without repeating the same words.
5. **Fulfillable-promise check:** confirm the video can deliver 100% of what the title promises, ideally exceeding expectation.

**Exit criterion:** title + thumbnail concept backed by a first-principles check and fulfillable-promise confirmation. For Shorts without a feed thumbnail, apply the same logic to frame 0–1s + opening caption + title.

### 4. Write the hook with the 4 Ps (remove doubt)

Every viewer arrives with **an expectation** and **a doubt**. The hook removes doubt immediately; the body exceeds expectation. Answer four mental questions right away:

1. **Promise** — *"Is this really what I clicked for?"* Confirm the topic and promised outcome immediately.
2. **Proof** — *"Why should I listen to you?"* Show verifiable credentials, a concrete demonstration, or a primary source in the opening.
3. **Plan** — *"How will you get me there?"* State the roadmap in one sentence so the delivery feels credible.
4. **Persona** — *"Is this actually for me?"* Clarify who benefits, especially when the title attracts mixed skill levels.

*For YouTube Shorts (15–60s):* compress Promise + a fast Proof/Persona cue into the first 2–3 seconds and let the pacing imply the Plan (no spoken intro or greeting).

**Exit criterion:** drafted opening where all 4 Ps are explicitly verifiable with zero delay entering the core topic.

### 5. Script and edit by acceptance criteria (satisfaction > raw retention)

The goal is **viewer satisfaction** (actual delivery exceeding click expectation), which drives YouTube's recommendation loop. Isolated average-percentage-viewed tricks backfire when they trade real value for hollow curiosity.

1. **Immediate value:** deliver the first concrete win right after the hook.
2. **Acceptance-criteria decomposition:** treat the title like a software specification. Ask: *"What must be literally true by the end of the video for the title to be fulfilled with no gaps?"*
3. **Atomic subcomponents:** break each answer into concrete, verifiable steps. That tree becomes the script outline.
4. **Completion gate:** every acceptance criterion is a SPOF. Review the script so **every** criterion passes and cut tangents that do not serve the promise.
5. **Promise-aligned editing:** match pacing, framing, cuts, B-roll, and graphics to click expectation. If the packaging promises raw proof, candor, or technical depth, favor clarity and real demonstrations over flashy effects.

**Exit criterion:** outline/script mapped 1-to-1 to the title's acceptance criteria plus editing direction aligned to click expectation.

### 6. Audit post-publish ("metrics tell you where to look, not what to do")

Read post-publish analytics together to diagnose **satisfaction** and feed the next cycle:

1. **Leading satisfaction signals:** inspect **positive comment ratio and qualitative comments** (specific praise of value delivered) first, supported by **likes/views**, **new subscribers/views**, and the **view velocity curve** versus channel average.
2. **Contextualize before changing:** treat low CTR as a pointer to inspect packaging and traffic source, never an automatic trigger to swap the thumbnail (broad-audience browse distribution can scale strongly at 2–3% CTR).
3. **Inspect sharp retention drops:** jump to the exact timestamp of any steep drop, identify the rejection cause (such as a premature CTA, pacing stall, or broken promise), and propose a post-publish trim (with approval) or a fix for the next script.
4. **Feedback loop:** record in 3 lines which decision worked, where the SPOF occurred, and what changes next video.

**Exit criterion:** concise diagnosis naming observed evidence, causal hypothesis, and next-video adjustment (never alter live channel videos without explicit approval).

## Pre-delivery verification

Before presenting a topic pitch, script, edit, or channel review:
- Confirm all applicable stages (1–5 pre-production; 6 post-publish) cite verified evidence or `[TO CONFIRM]`.
- Check every acceptance criterion against the chosen title (no unfulfilled promises).
- Confirm format compliance with the target channel's rules (duration, language, voice, branding, and publish approval gates).
