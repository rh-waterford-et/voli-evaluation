# TTS results — OpenShift cluster (Praxis direct path)

Text-to-speech (`/v1/audio/speech`, model `bm-003`, streaming audio) on the
model architecture team's ROSA cluster, namespace `omni-validation`. Run on
8 December 2026 with the [scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation).

## What was tested

Two serving pods shared one EPP pool: a KServe-managed pod and one
**temporary** second pod started just for this test (its model was copied to
a separate cache). Requests went through a local port-forward straight to the
Praxis EPP router, so **MaaS was bypassed** — no authentication, entitlement
or rate limiting was in the path. The scheduler ran llm-d-router v1.1.0 with
JSON score logging at high verbosity.

Two EPP profiles were compared at three load levels (`N×C` = N requests, up
to C concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Each profile was warmed up with a small throwaway run first (not kept here).
Every run used the same single short prompt, voice `vivian`, format `pcm`,
one repeat per combination. See the [test matrix](../../../docs/test_matrix.md)
for the full procedure these runs follow.

## Results

| Run | Load | Valid | p50 E2E (ms) | p99 E2E (ms) | p50 TTFA (ms) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|---|
| [tts-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/tts/tts-praxis-rr-l1/tts-praxis-rr-l1.html) | 30×1 | 30/30 | 1095 | 1761 | 447 | 15 / 15 | — |
| [tts-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/tts/tts-praxis-rr-l2/tts-praxis-rr-l2.html) | 60×4 | 60/60 | 1043 | 1375 | 360 | 30 / 30 | — |
| [tts-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/tts/tts-praxis-rr-l3/tts-praxis-rr-l3.html) | 100×8 | 100/100 | 1157 | 1461 | 379 | 50 / 50 | — |
| [tts-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/tts/tts-praxis-tl-l1/tts-praxis-tl-l1.html) | 30×1 | 30/30 | 1052 | 1499 | 450 | 15 / 15 | 30/30 |
| [tts-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/tts/tts-praxis-tl-l2/tts-praxis-tl-l2.html) | 60×4 | 60/60 | 1033 | 1277 | 371 | 30 / 30 | 59/60 |
| [tts-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/tts/tts-praxis-tl-l3/tts-praxis-tl-l3.html) | 100×8 | 100/100 | 1132 | 1741 | 375 | 50 / 50 | 97/100 |

All requests returned valid streaming audio. Every EPP routing decision was
captured (0 partial/missing/ambiguous), so the picks and score ties above are
complete. Latency differences between RR and TL at the same load are within
run-to-run noise for a single repeat.

## What it means

- **RR behaved exactly as designed**: a perfect 50/50 split at every load,
  from the picker's deterministic tie-breaking.
- **TL also came out 50/50 — because the two pods scored as equally loaded on
    almost every request** (186 of 190 TL decisions were ties). When scores
    tie, the picker falls back to the same rotation as RR, so an even split
    here is not evidence of load-aware routing.
- In the 4 decisions where scores *did* differ, the picker chose the
  less-loaded pod each time — the mechanism works when a difference exists.
- With one short prompt and a warm pair of pods, equal scores may well be
  correct rather than broken: both pods genuinely carried similar load.

**Honest summary:** under these loads, token-load and round robin produced an
identical request distribution and comparable latency. The in-flight token
signal was largely absent while requests streamed audio (earlier diagnostics
on the same path showed the same: staggered probes during a long streaming
request still scored both pods as equal). This comparison does **not**
demonstrate an advantage of token-load over round robin on this path; it
bounds where the signal currently shows up — occasional burst-time
differences, not sustained generation load.

## Caveats

- Single repeat per combination, single short prompt — an initial result, not
  a thorough performance comparison. The [test matrix](../../../docs/test_matrix.md)
  asks for three alternating repeats; more testing welcome.
- The second serving pod was temporary and not KServe-managed; a durable
  two-replica deployment is still unproven.
- Serving-pod attribution is from EPP selection records (the intended
  target), not independent gateway logs; on this path the dashboard cannot
  confirm which pod actually served each request.
- MaaS was bypassed (see above); latency includes only the direct Praxis →
  EPP → model path.

## Folders

Each `tts-praxis-<epp>-<load>` folder holds the dashboard's timestamped run
directory (`meta.json`, `log.txt`, `profiles/`) unchanged, plus a
self-contained HTML export of the same run (`tts-praxis-<epp>-<load>.html`).
See the [top-level results README](../../README.md) for how to view and
compare runs in the dashboard.
