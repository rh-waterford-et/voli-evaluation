# Embeddings results — OpenShift cluster (Praxis direct path)

Text embeddings (`/v1/embeddings`, model `qwen3-embedding-0.6b`,
non-streaming) on the model architecture team's ROSA cluster, namespace
`omni-validation`. Run on 9 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation),
after the [TTS](../tts/), [chat](../chat-c/) and
[image generation](../img-g/) results on the same setup.

## What was tested

Same arrangement as the other workloads: two serving pods in one EPP pool —
a KServe-managed pod plus one **temporary** second pod started for testing —
with requests through a local port-forward straight to the Praxis EPP
router, so **MaaS was bypassed**. The scheduler ran llm-d-router v1.1.0 with
JSON score logging at high verbosity.

Two EPP profiles at three load levels (`N×C` = N requests, up to C
concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Each request cycled through the same five mixed-length prompts as the chat
runs (saved in each run's `prompts.txt`; estimated at roughly 1, 13, 19, 41
and 436 tokens). Embedding responses are fast (~330–350 ms) and
non-streaming. One repeat per combination; each profile was warmed up first
with a small throwaway run (not kept here). See the
[test matrix](../../../docs/test_matrix.md) for the full procedure.

## Results

| Run | Load | Valid | p50 E2E (ms) | p99 E2E (ms) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|
| [emb-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/emb/emb-praxis-rr-l1/emb-praxis-rr-l1.html) | 30×1 | 30/30 | 330 | 411 | 15 / 15 | — |
| [emb-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/emb/emb-praxis-rr-l2/emb-praxis-rr-l2.html) | 60×4 | 60/60 | 328 | 643 | 30 / 30 | — |
| [emb-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/emb/emb-praxis-rr-l3/emb-praxis-rr-l3.html) | 100×8 | 100/100 | 337 | 666 | 50 / 50 | — |
| [emb-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/emb/emb-praxis-tl-l1/emb-praxis-tl-l1.html) | 30×1 | 30/30 | 333 | 414 | 15 / 15 | 30/30 |
| [emb-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/emb/emb-praxis-tl-l2/emb-praxis-tl-l2.html) | 60×4 | 60/60 | 330 | 625 | 30 / 30 | 60/60 |
| [emb-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/emb/emb-praxis-tl-l3/emb-praxis-tl-l3.html) | 100×8 | 100/100 | 347 | 733 | **48 / 52** | 64/100 |

All responses returned non-empty vectors with consistent dimensions. Every
EPP routing decision was captured (0 partial/missing/ambiguous).

## What it means

- **RR behaved as designed**: a perfect 50/50 split at every load.
- **TL at L1 and L2 behaved like RR** — all decisions tied, even split.
- **TL at L3 is the first run in this series where token-load visibly
  changed the routing distribution**: 36 of 100 decisions had differing
  candidate scores, the picker chose the less-loaded pod in **all 36**, and
  the aggregate split moved to 48/52 — the first deviation from a perfect
  alternation across all four workloads.
- The score records show why: unlike image generation (where scores cycled
  with prompt length and never accumulated), embeddings scores show
  **in-flight load from earlier requests layered on top of the current
  prompt's estimate** — a pod that had just taken the ~436-token long
  prompt was still carrying it when the next requests were scored. Fast
  (~350 ms) non-streaming requests at concurrency 8 are dispatched while
  earlier requests' load is still counted, so the overlap window spans
  several requests rather than milliseconds.
- Latency did not improve (p50 347 ms vs RR's 337 ms; p99 733 vs 666) — the
  distribution changed, not the performance, at this sample size.

**Summary:** embeddings is the strongest token-load result so far: the
scorer's load-aware choices were correct in 36 of 36 opportunities and
frequent enough (36% of decisions at the highest load) to shift the request
distribution away from round robin. The signal still tracks dispatch
overlap rather than long generation work, but here that overlap is
sustained enough to matter.

## Caveats

- Single repeat per combination — an initial result, not a thorough
  performance comparison. The [test matrix](../../../docs/test_matrix.md)
  asks for three alternating repeats; more testing welcome.
- The second serving pod was temporary and not KServe-managed; a durable
  two-replica deployment is still unproven.
- Serving-pod attribution is from EPP selection records (the intended
  target), not independent gateway logs.
- MaaS was bypassed; latency covers only the direct Praxis → EPP → model
  path.
- Why L2 (concurrency 4) showed no differing decisions while L3
  (concurrency 8) showed 36 is not established; the exact in-flight load
  release mechanism on this path (response events vs a reaper timeout) is
  an open question for follow-up.

## Folders

Each `emb-praxis-<epp>-<load>` folder holds the dashboard's timestamped run
directory (`meta.json`, `log.txt`, `profiles/`, `prompts.txt`) unchanged,
plus a self-contained HTML export of the same run
(`emb-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare
runs in the dashboard.
