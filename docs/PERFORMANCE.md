# Production time and review evidence

## The three-stage path of v0.3.0

One measured film, 9 December 2026: 3:00.75 minutes, 22 clips in 4 scenes, RTX 5090 with 128 GB RAM, 32 stage 1 renders including 10 retries.

| Reached | Time since the start |
|---|---:|
| Plan approved, pictures made, stage 1 film accepted | 2:06 |
| 1080p master accepted | 3:22 |
| 4K film finished | 5:38 |

The clock started after the agent had read its instructions. Image making, reviews and retries are included. In stage 3, refining and decoding took about 1 h 45 on the graphics card. Putting the pieces together took about 30 minutes; the released version does that several times faster.

In one viewer's blind comparison of short sections, the 1080p stage 2 picture (8.5) was preferred to simply enlarging stage 1 (7.7) and to two video upscalers (8 and 7.5).

Why isn't it faster? [What we tried and why it isn't included](TRIED_AND_OPEN.md#why-not-faster-why-not-pi-h3-15). These times are from our computer. [Your computer](HARDWARE.md) helps to estimate yours.

## Earlier measurements

The rest of this page is about the paths of v0.2.0 and older.

A three-minute film is three minutes on screen. Producing it can take hours. The numbers below are observations from the maintainer's private workstation and agent workflows, **not a measured whole-film median or a time guarantee for the current public runner**. Reference hardware: Windows, RTX 5090 32 GB, 128 GB RAM. Agent/model availability, scene complexity, dialogue, retries, setup and GPU contention change the result.

## Quality S2 is already available without a paid node pack

Current public Quality uses the public LBH conv_v1 latent upscaler, ComfyUI's built-in `LTXVConcatAVLatent`, two-step S2 refinement, shared decode per multi-clip scene, and S1 sound for the 1080p master. It needs no paid OBVPM extension or S2 selection flag. Older private graphs used the licensed `H3StageLatent` helper. [Current setup and historical distinction](NEW_FILM.md#quality-s2-without-a-paid-extension).

“No paid node pack” does not include free hardware, a free agent/image service or transferable model authorization. Use your own authorized setup; weights and provider software are not bundled.

## Historical Quality: ten films, roughly three minutes each

These ten S2 deliveries were produced between 26 November and 1 December 2026. Timing begins at project registration, after some story/planning work, and ends at the recorded completion. The historical adjustment subtracts every gap of more than 30 min between adjacent project-ledger events:

`adjusted wall = completion - registration - sum(ledger gaps > 30 min)`

A ledger gap is not proof of an external pause: project work may be unlogged. This reproduces the older accounting rather than asserting exact active-work time. Preparation before registration is excluded. Its measured 38–39 min in two other references cannot simply be added to all ten films as a measured median.

| Reference | Actual delivery including credits, s | Gross registration-to-completion | After historical gap adjustment |
| --- | ---: | ---: | ---: |
| Q01 | 171.500 | 9:07:13 | 9:07:13 |
| Q02 | 180.708 | 7:34:31 | 4:19:17 |
| Q03 | 177.875 | 6:39:19 | 4:35:12 |
| Q04 | 176.167 | 5:50:36 | 5:50:36 |
| Q05 | 175.458 | 9:22:46 | 5:43:02 |
| Q06 | 176.875 | 11:35:02 | 4:27:59 |
| Q07 | 171.917 | 13:09:02 | 4:29:38 |
| Q08 | 162.875 | 6:55:45 | 6:21:35 |
| Q09 | 163.792 | 12:38:49 | 8:10:14 |
| Q10 | 170.708 | 7:58:15 | 7:15:41 |

Adjusted median: **5:46:49**, rounded **5 h 47 min**. This is not a full-brief-to-delivery median. The actual films are about 2:43–3:01 including credits, rather than all exactly 180 s. Dividing each adjusted wall by its actual delivery duration gives a median 118.36 production minutes per delivered minute. The underlying private ledgers and media are not distributed here; this is a published summary with explicit accounting boundaries, not an independently replayable public benchmark.

## What makes Quality take time

Quality includes story/room/shot planning, image generation and review, S1 with retries, result and continuation-input reviews, full-preview/cut review, S2, joint decode, finishing and final review. Additional private automation and registration overhead differed from this public CLI. Do not treat all historical private ticket layers as bundled features of the public runner.

A separate isolated faster-Quality pilot on 8 December used GPT 6.1 Sol with High reasoning, combined take/next-input reviews and rendered independent chains during some cloud reviews. It retained the full Quality S1/S2 recipe and final checks. Content 175.375 s; delivery 178.375 s with credits.

| Pilot measurement | Observed value |
| --- | ---: |
| Brief/preparation start to approved delivery and project closure | 4:39:22 |
| Same start through dispatch, final time review and bookkeeping | 4:49:31 |
| S1 video generation, 23 starts including 8 discarded takes | 38:21.5 |
| S2 video generation, 15 clips | 55:11.8 |
| Three shared enddecodes | 8:55.9 |
| Video/decode timer sum | 1:42:29.2 |
| Recorded production-review calls, 46 unique sessions, summed durations | 56:17.9 |
| Those production-review intervals, time union | about 43:54.2 |
| Six additional blind-control reviews, summed duration / interval union | 15:53.7 / 11:16.7 |
| Four additional calibration tasks, summed duration / approximate interval union | 8:57.8 / 5:05 |
| Cloud image generation, 11 images, summed recorded generation time | 8:41.4 |

Video/decode timers represent about 37% of the wall through delivery. The remaining wall contains planning, direction, prompt fixes, checks, repairs, CPU finishing, audits, handoffs and the agent's own waiting/context delays. It is not all GPU idleness or all removable review time. The formal production-review totals exclude the separately listed control/calibration tasks. Phase boundaries differ and work overlaps: **do not add the process sums to reconstruct wall time**. No external pause was deducted from the pilot.

The maintainer rated the film **8/10**: world-state consistency, story and music worked; body/hand movement was too static. The accepted prompts repeatedly requested still bodies and resting hands. That is a concrete direction issue, not proof that the faster scheduling or GPT model caused poorer motion. Four of the ten older adjusted Quality runs were faster than this pilot, six slower. Different stories, dialogue density, agents and S2 handoff paths prevent an isolated causal speed/quality claim.

This is one successful film, not a validated new default. Its additional audits and code preparation were included in its wall time. Three blind control points did not find a severe error unique to separate review, but both review methods missed a dialogue-timing risk before rendering. Zero live automatic immediate acceptances occurred. The current public runner has not acquired the pilot scheduler or its reduced S2 checking profile.

## The older pi-H3 mode: three complete films

For the Fast mode of today see [Fast](FAST.md#what-we-know). The older films used pi-H3 1.5 two-step DWD at 1344×768, 18 ten-second clips, and fresh Opus reviewers. They had plan, opening-image, take and master reviews plus speech checks and some retries.

| Film | Gross start-to-approved-master | Interruption/accounting | Approximate working wall | Take/master process sums | Take/master review sums |
| --- | ---: | --- | ---: | ---: | ---: |
| The Pocket Watch | 2:04:38 | about 54 min external GPU block | about 71 min | 26.5 min | 33.8 min |
| The Last Letter | 1:04:03 | none reported | 64 min | 20.2 min | 28.4 min |
| The Boathouse | 1:30:57 | none reported | 91 min | 35.0 min | about 42.5 min |

Planning took roughly 11–12 min through approval; image generation roughly 8–13 min, with some image/review work overlapping renders. Take/master process sums include some CPU or speech-wait work, not only GPU sampling. The first film also had project activity during the blocked period, so its adjusted figure remains approximate. These durations are not additive phase budgets.

The maintainer rated these films 8/8.5/8.5. The Last Letter had only two German sentences and The Boathouse five, so these are not matched dialogue-heavy Quality comparisons. The current pi-H3 mode adds character references; optional PMD uses a different four-step/context/drift-prevention path. Neither change inherits these older timings as a measured guarantee. For its standard route, recommend at most three consecutive clips per scene, then a story-motivated cut and reviewed new opening. Long seamless chains have not been reliably solved. Three maximal default-length clips currently deliver 42.75s, approximately 3×15s. The optional PMD result is narrower than a whole-film comparison: one short scene scored 7 versus 6.5, at 10.6 versus 4.6 render seconds per screen second. For three screen minutes that extrapolates to about 18 additional render minutes, not a 2.3-fold increase in the whole production. The unchanged-work projection 64–91min→82–109min is unmeasured, with loading, shot length, overlap and retries unresolved. [Calculation and route limits](PI_H3.md#what-the-pmd-time-ratio-means).

## Which reviews could be combined or reduced?

Reviewers have caught actual room, prop and state errors. **There is no controlled evidence that every additional separate pass improves the final film enough to justify its time.** Historical associations between many vetoes and low scores do not show that the reviews caused low quality: harder films can need more repairs.

| Candidate | Possible change | What must remain or be demonstrated |
| --- | --- | --- |
| Separate image-prompt review | Combine planning/risk questions before generation rather than repeat a full pass | Actual opening images and related location views must still be checked together. Historical private layers differ from public instructions. |
| Take result plus next prompt | One review session, with separately recorded result and next-input decisions based on the real end state | New or failed inputs need fresh review; bind decisions to exact unchanged files and prompts. |
| Repeated S2 semantic/object checking | Avoid rejudging an unchanged story already accepted in S1 | S2 can introduce new visual faults; retain technical/artifact and actual delivery checks. A general zero-value finding is unproved. |
| Repeated ASR of copied S1 audio | Replace with verified exact source/audio/mux binding | Check the actual finished mix for words, pauses, music and sync; changed audio requires new checking. |
| Serial independent work | Overlap cloud/CPU review or image work with a ready render of another independent chain | One GPU producer; no dependent start before approval; GPU-based checkers cannot compete with rendering. |

The full preview with cut pairs and the actual delivery remain particularly useful points for catching assembled-film problems. Reducing the number of calls is not sufficient evidence of equal coverage. Measure relevant faults found, missed faults, corrective renders and complete wall time, then compare blind viewer judgments across matched cases.

**Status:** open optimization candidates and one isolated pilot, not automatic production settings. This documentation update changes no scheduler, review gates, model or render recipe. The public runner still follows its documented job order and approvals.

## pi-H3 plus S2 is a separate open combination

A simple 1080p pixel resize is different from generative S2 refinement. The public pi-H3 scheduler currently has no S2 stage or saved Quality S1 handoff. A combined pi-H3-plus-S2 workflow needs latent/source, usable-frame, audio and continuity validation first. It is not enabled by these notes. Its whole-film quality and time remain unmeasured.

## Recording a useful new timing

Record brief receipt, setup/preparation, init/registration, render and review start/end, result/acceptance, retries and their reason, finishing and final acceptance. Include the agent's own waiting and handoffs. Separate proven external pauses from project work. Give actual content and credit durations, hardware, mode, model/agent settings and both summed and overlapping intervals. Keep failed attempts. Report a full-run measurement separately from short technical render checks in [Validation](VALIDATION.md).
