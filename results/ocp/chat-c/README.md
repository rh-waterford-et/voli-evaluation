# Chat (completions) results — OpenShift cluster (Praxis direct path)

Text generation via `/v1/completions` (model `qwen3-chat-8b`, streaming
text) on the model architecture team's ROSA cluster, namespace
`omni-validation`. Run on 8 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation),
immediately after the [TTS results](../tts/) on the same setup.

## What was tested

Same arrangement as TTS: two serving pods in one EPP pool — a KServe-managed
pod plus one **temporary** second pod started for testing — with requests
going through a local port-forward straight to the Praxis EPP router, so
**MaaS was bypassed**. The scheduler ran llm-d-router v1.1.0 with JSON score
logging at high verbosity.

Two EPP profiles at three load levels (`N×C` = N requests, up to C
concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Each request cycled through five prompts of very different lengths (from
"Hi." to a ~330-word passage, saved in each run's `prompts.txt`), so the two
pods could carry genuinely different estimated load. Every run used one
repeat, `max_tokens` 64, and the same prompt set across RR and TL. Each
profile was warmed up first with a small throwaway run (not kept here). See
the [test matrix](../../../docs/test_matrix.md) for the full procedure.

## Results

| Run | Load | Valid | p50 E2E (ms) | p99 E2E (ms) | p50 TTFT (ms) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|---|
| [chat-c-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/chat-c/chat-c-praxis-rr-l1/chat-c-praxis-rr-l1.html) | 30×1 | 30/30 | 1823 | 1843 | 455 | 15 / 15 | — |
| [chat-c-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/chat-c/chat-c-praxis-rr-l2/chat-c-praxis-rr-l2.html) | 60×4 | 60/60 | 1891 | 2018 | 452 | 30 / 30 | — |
| [chat-c-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/chat-c/chat-c-praxis-rr-l3/chat-c-praxis-rr-l3.html) | 100×8 | 100/100 | 1868 | 2113 | 420 | 50 / 50 | — |
| [chat-c-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/chat-c/chat-c-praxis-tl-l1/chat-c-praxis-tl-l1.html) | 30×1 | 30/30 | 1823 | 2043 | 454 | 15 / 15 | 30/30 |
| [chat-c-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/chat-c/chat-c-praxis-tl-l2/chat-c-praxis-tl-l2.html) | 60×4 | 60/60 | 1892 | 2034 | 463 | 30 / 30 | 53/60 |
| [chat-c-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/chat-c/chat-c-praxis-tl-l3/chat-c-praxis-tl-l3.html) | 100×8 | 100/100 | 1836 | 2087 | 391 | 50 / 50 | 88/100 |

All requests returned valid streaming text. Every EPP routing decision was
captured (0 partial/missing/ambiguous). RR and TL latency is
indistinguishable at every load.

## What it means

- **RR behaved as designed**: a perfect 50/50 split at every load.
- **TL also landed 50/50 overall — but that is not a null result.** In the
  decisions where the two pods' estimated loads *differed*, the picker chose
  the less-loaded pod **every time: 19 of 19** (7 at L2, 12 at L3). The
  remaining decisions tied and fell back to the same rotation RR uses, which
  is why the aggregate split came out even.
- The signal appeared exactly where overlap exists: none at concurrency 1
  (each request finishes before the next pick), 12% of decisions at
  concurrency 8. Compared with TTS — where only 4 of 190 decisions differed —
  text prompts of mixed lengths gave the scorer much more to work with.

**Summary:** the token-load mechanism works correctly whenever a load
difference exists, and mixed-length text prompts produce that difference far
more often than TTS input did. At these loads the signal is still too sparse
to beat round robin on latency — but the routing decisions themselves are
demonstrably load-aware.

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
- This cluster's chat workload is exposed through `/v1/completions` (the
  Praxis router's policy for this model allows that path), not
  `/v1/chat/completions` — hence the CHAT-C label.

## Folders

Each `chat-c-praxis-<epp>-<load>` folder holds the dashboard's timestamped
run directory (`meta.json`, `log.txt`, `profiles/`, `prompts.txt`) unchanged,
plus a self-contained HTML export of the same run
(`chat-c-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare runs
in the dashboard.
