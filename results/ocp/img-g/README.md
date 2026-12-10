# Image generation results — OpenShift cluster (Praxis direct path)

Image generation (`/v1/images/generations`, model `flux2-klein-4b`,
non-streaming) on the model architecture team's ROSA cluster, namespace
`omni-validation`. Run on 9 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation),
after the [TTS](../tts/) and [chat](../chat-c/) results on the same setup.

## What was tested

Same arrangement as the other workloads: two serving pods in one EPP pool —
a KServe-managed pod plus one **temporary** second pod started for testing —
with requests through a local port-forward straight to the Praxis EPP
router, so **MaaS was bypassed**. The scheduler ran llm-d-router v1.1.0 with
JSON score logging at high verbosity.

Two EPP profiles at the matrix's image loads (`N×C` = N requests, up to C
concurrent; image loads are smaller because each generation takes 14–27 s):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Each request cycled through three prompts of different lengths (saved in
each run's `prompts.txt`), since prompt text is the only token signal the
estimator reads for this endpoint. One repeat per combination; each profile
was warmed up first with a small throwaway run (not kept here). See the
[test matrix](../../../docs/test_matrix.md) for the full procedure.

## Results

| Run | Load | Validated | p50 E2E (s) | p99 E2E (s) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|
| [img-g-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-g/img-g-praxis-rr-l1/img-g-praxis-rr-l1.html) | 8×1 | 8/8 | 14 | 14 | 4 / 4 | — |
| [img-g-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-g/img-g-praxis-rr-l2/img-g-praxis-rr-l2.html) | 12×2 | 12/12 | 15 | 15 | 6 / 6 | — |
| [img-g-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-g/img-g-praxis-rr-l3/img-g-praxis-rr-l3.html) | 20×4 | 20/20 | 26 | 27 | 10 / 10 | — |
| [img-g-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-g/img-g-praxis-tl-l1/img-g-praxis-tl-l1.html) | 8×1 | 8/8 | 14 | 15 | 4 / 4 | 8/8 |
| [img-g-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-g/img-g-praxis-tl-l2/img-g-praxis-tl-l2.html) | 12×2 | 12/12 | 15 | 15 | 6 / 6 | 12/12 |
| [img-g-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-g/img-g-praxis-tl-l3/img-g-praxis-tl-l3.html) | 20×4 | 20/20 | 26 | 27 | 10 / 10 | 19/20 |

All responses were valid images (PNG signature and header checked; zero
unverified). Every EPP routing decision was captured (0
partial/missing/ambiguous). RR and TL latency is indistinguishable.

## What it means

- **RR behaved as designed**: a perfect 50/50 split at every load.
- **TL tied on 39 of 40 decisions**, so the aggregate split is again 50/50
  from tie-break rotation. In the single decision where scores differed, the
  picker chose the less-loaded pod.
- **The important finding is in the score values, not the split.** Every
  request's token-load score reflects only its *own* prompt length (the
  three prompts estimate to roughly 8, 22 and 66 tokens, and the scores
  cycle exactly with them). A pod serving a 15–27 s generation contributes
  **no visible load** to the next request's scoring — the scores never
  accumulate during a run, even though requests heavily overlap in time.
- The one differing decision came from two requests dispatched 8 ms apart
  at a burst start: the second saw the first's prompt estimate still
  counted.

**Summary:** image generation confirmed what TTS and chat suggested — on
this Praxis ext-proc path, the in-flight token signal reflects
request-dispatch overlap, not generation work. Image generations are the
longest-running requests of the three workloads, yet their load is
invisible to the scorer. The scoring *mechanism* remains correct (it picked
the less-loaded pod whenever a difference existed), but with output
accounting off and generation load untracked, token-load behaves like round
robin here.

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
- Image size was left at the server default (identical on both pods);
  output dimensions and diffusion steps are not part of the token estimate.

## Folders

Each `img-g-praxis-<epp>-<load>` folder holds the dashboard's timestamped
run directory (`meta.json`, `log.txt`, `profiles/`, `prompts.txt`)
unchanged, plus a self-contained HTML export of the same run
(`img-g-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare
runs in the dashboard.
