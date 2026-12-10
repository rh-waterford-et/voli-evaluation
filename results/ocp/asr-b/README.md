# ASR batch results — OpenShift cluster (Praxis direct path)

Audio transcription (`/v1/audio/transcriptions`, model `qwen3-asr-0.6b`,
multipart upload, batch response) on the model architecture team's ROSA
cluster, namespace `omni-validation`. Run on 9 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation),
after the TTS, chat, image generation, embeddings and image editing results
on the same setup.

## What was tested

Same arrangement as the other workloads: two serving pods in one EPP pool —
a KServe-managed pod plus one **temporary** second pod started for testing —
with requests through a local port-forward straight to the Praxis EPP
router, so **MaaS was bypassed** (the internal path on which multipart
transcription was previously validated). The scheduler ran llm-d-router
v1.1.0 with JSON score logging at high verbosity.

Two EPP profiles at three load levels (`N×C` = N requests, up to C
concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Every request uploaded the same 7-second WAV of qwen3-generated speech
(recorded by hash and duration in each run). The token estimate for this
endpoint is duration-based, so every request carries a similar estimate —
unlike the mixed-length prompt sets used for chat and embeddings. One
repeat per combination; each profile was warmed up first with a small
throwaway run (not kept here). See the
[test matrix](../../../docs/test_matrix.md) for the full procedure.

## Results

| Run | Load | Valid | p50 E2E (ms) | p99 E2E (ms) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|
| [asr-b-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-b/asr-b-praxis-rr-l1/asr-b-praxis-rr-l1.html) | 30×1 | 30/30 | 436 | 641 | 15 / 15 | — |
| [asr-b-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-b/asr-b-praxis-rr-l2/asr-b-praxis-rr-l2.html) | 60×4 | 60/60 | 444 | 865 | 30 / 30 | — |
| [asr-b-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-b/asr-b-praxis-rr-l3/asr-b-praxis-rr-l3.html) | 100×8 | 100/100 | 532 | 1015 | 50 / 50 | — |
| [asr-b-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-b/asr-b-praxis-tl-l1/asr-b-praxis-tl-l1.html) | 30×1 | 30/30 | 442 | 646 | 15 / 15 | 30/30 |
| [asr-b-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-b/asr-b-praxis-tl-l2/asr-b-praxis-tl-l2.html) | 60×4 | 60/60 | 442 | 893 | 30 / 30 | 60/60 |
| [asr-b-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-b/asr-b-praxis-tl-l3/asr-b-praxis-tl-l3.html) | 100×8 | 100/100 | 517 | 1077 | 50 / 50 | 94/100 |

All requests returned non-empty transcripts. Every EPP routing decision was
captured (0 partial/missing/ambiguous). RR and TL latency is
indistinguishable.

## What it means

- **RR behaved as designed**: a perfect 50/50 split at every load.
- **TL tied everywhere at L1/L2.** At L3, 6 of 100 decisions had differing
  candidate scores, and the picker chose the less-loaded pod in **all 6** —
  extending the sweep-wide streak (every differing decision across all
  workloads has picked the less-loaded pod).
- The pattern matches embeddings (fast, non-streaming requests at
  concurrency 8 produce visible in-flight load) but with fewer differing
  decisions (6 vs embeddings' 36). The likely reason: every ASR request
  carries a similar duration-based estimate, so a pod holding one in-flight
  request differs from its peer by a single request's worth of tokens —
  where embeddings' ~436-token long prompt amplified the gap considerably.
- Latency did not differ between RR and TL at any load.

**Summary:** batch transcription sits between the generation workloads
(invisible load, pure RR behavior) and embeddings (sustained dispatch
overlap): a small, correct load-aware signal appears at the highest
concurrency, too sparse to change the aggregate 50/50 distribution.

## Caveats

- Single repeat per combination — an initial result, not a thorough
  performance comparison. The [test matrix](../../../docs/test_matrix.md)
  asks for three alternating repeats; more testing welcome.
- The second serving pod was temporary and not KServe-managed; a durable
  two-replica deployment is still unproven.
- Serving-pod attribution is from EPP selection records (the intended
  target), not independent gateway logs.
- MaaS was bypassed; latency covers only the direct Praxis → EPP → model
  path (including the multipart upload).
- One 7-second input clip; duration dominates the token estimate, and the
  exact release mechanism behind the L2-vs-L3 difference remains an open
  question (see the embeddings README).

## Folders

Each `asr-b-praxis-<epp>-<load>` folder holds the dashboard's timestamped
run directory (`meta.json`, `log.txt`, `profiles/` and the saved input
audio) unchanged, plus a self-contained HTML export of the same run
(`asr-b-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare
runs in the dashboard.
