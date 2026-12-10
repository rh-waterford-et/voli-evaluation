# ASR streaming results — OpenShift cluster (Praxis direct path)

Audio transcription (`/v1/audio/transcriptions`, model `qwen3-asr-0.6b`,
multipart upload, `stream=true`) on the model architecture team's ROSA
cluster, namespace `omni-validation`. Run on 9 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation),
immediately after the [batch ASR results](../asr-b/) on the same setup —
same model, pool, input clip and arrangement.

## What was tested

Same arrangement as every workload in this series: two serving pods in one
EPP pool — a KServe-managed pod plus one **temporary** second pod started
for testing — with requests through a local port-forward straight to the
Praxis EPP router, so **MaaS was bypassed**. The scheduler ran llm-d-router
v1.1.0 with JSON score logging at high verbosity.

Two EPP profiles at three load levels (`N×C` = N requests, up to C
concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Every request uploaded the same 7-second WAV of qwen3-generated speech as
the batch runs (same hash; the tool compares it across runs). Responses
stream as server-sent events, so time-to-first-text and chunk gaps are
measured. One repeat per combination; each profile was warmed up first with
a small throwaway run (not kept here). See the
[test matrix](../../../docs/test_matrix.md) for the full procedure.

## Results

| Run | Load | Valid | p50 E2E (ms) | p50 TTFT (ms) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|
| [asr-s-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-s/asr-s-praxis-rr-l1/asr-s-praxis-rr-l1.html) | 30×1 | 30/30 | 438 | 380 | 15 / 15 | — |
| [asr-s-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-s/asr-s-praxis-rr-l2/asr-s-praxis-rr-l2.html) | 60×4 | 60/60 | 441 | 382 | 30 / 30 | — |
| [asr-s-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-s/asr-s-praxis-rr-l3/asr-s-praxis-rr-l3.html) | 100×8 | 100/100 | 520 | 457 | 50 / 50 | — |
| [asr-s-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-s/asr-s-praxis-tl-l1/asr-s-praxis-tl-l1.html) | 30×1 | 30/30 | 440 | 381 | 15 / 15 | 30/30 |
| [asr-s-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-s/asr-s-praxis-tl-l2/asr-s-praxis-tl-l2.html) | 60×4 | 60/60 | 440 | 381 | 30 / 30 | 59/60 |
| [asr-s-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/asr-s/asr-s-praxis-tl-l3/asr-s-praxis-tl-l3.html) | 100×8 | 100/100 | 524 | 465 | **51 / 49** | 87/100 |

All requests returned non-empty streaming transcripts. Every EPP routing
decision was captured (0 partial/missing/ambiguous). RR and TL latency is
indistinguishable.

## What it means

- **RR behaved as designed**: a perfect 50/50 split at every load.
- **TL showed a small but consistent load-aware signal:** 14 of 190
  decisions had differing candidate scores (1 at L2, 13 at L3), and the
  picker chose the less-loaded pod in **all 14**. At L3 the aggregate split
  moved to 51/49 — the second workload, after
  [embeddings](../emb/), where token-load shifted the distribution off
  perfect alternation.
- Streaming produced slightly more differing decisions than batch ASR
  (14/190 vs 6/100) — the reverse of the expectation that streaming
  responses release load sooner. In practice the two modes barely differ
  here: first text arrives at ~380 ms and the stream completes at ~440 ms,
  so the in-flight window is nearly identical. The extra signal at L2/L3
  is more plausibly run-to-run variation in dispatch overlap than a
  systematic streaming effect.
- Latency did not differ between RR and TL at any load.

**Summary:** streaming transcription behaves like batch transcription with
the same fast-request, uniform-estimate character — a small, correct
load-aware signal at high concurrency, enough to nudge the distribution to
51/49 but not enough to change latency at this sample size.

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
- One 7-second input clip, identical to the batch runs; duration dominates
  the token estimate. The batch-vs-streaming difference is within
  single-repeat variation.

## Folders

Each `asr-s-praxis-<epp>-<load>` folder holds the dashboard's timestamped
run directory (`meta.json`, `log.txt`, `profiles/` and the saved input
audio) unchanged, plus a self-contained HTML export of the same run
(`asr-s-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare
runs in the dashboard.
