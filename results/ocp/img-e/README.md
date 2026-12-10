# Image editing results — OpenShift cluster (Praxis direct path)

Image editing (`/v1/images/edits`, model `flux2-klein-4b`, multipart upload,
non-streaming) on the model architecture team's ROSA cluster, namespace
`omni-validation`. Run on 9 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation),
after the [TTS](../tts/), [chat](../chat-c/),
[image generation](../img-g/) and [embeddings](../emb/) results on the same
setup. This workload reuses the same model, EPP pool and two-pod arrangement
as image generation; only the Praxis router differs
(`voli-flux-edit-epp-router`, whose policy allows only
`POST /v1/images/edits`).

## What was tested

Same arrangement as the other workloads: two serving pods in one EPP pool —
a KServe-managed pod plus one **temporary** second pod started for testing —
with requests through a local port-forward straight to the edits Praxis
router, so **MaaS was bypassed**. This is the internal path on which
multipart editing was previously validated (the MaaS pre-processor rejects
multipart bodies). The scheduler ran llm-d-router v1.1.0 with JSON score
logging at high verbosity.

Two EPP profiles at the matrix's image loads (`N×C` = N requests, up to C
concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Every request uploaded the same 512×512 PNG (a dark silhouette on a light
background, recorded by hash in each run) and cycled through five
mixed-length edit instructions (saved in each run's `prompts.txt`). One
repeat per combination; each profile was warmed up first with a small
throwaway run (not kept here). See the
[test matrix](../../../docs/test_matrix.md) for the full procedure.

## Results

| Run | Load | Validated | p50 E2E (s) | p99 E2E (s) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|
| [img-e-praxis-rr-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-e/img-e-praxis-rr-l1/img-e-praxis-rr-l1.html) | 8×1 | 8/8 | 9 | 9 | 4 / 4 | — |
| [img-e-praxis-rr-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-e/img-e-praxis-rr-l2/img-e-praxis-rr-l2.html) | 12×2 | 12/12 | 9 | 9 | 6 / 6 | — |
| [img-e-praxis-rr-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-e/img-e-praxis-rr-l3/img-e-praxis-rr-l3.html) | 20×4 | 20/20 | 16 | 17 | 10 / 10 | — |
| [img-e-praxis-tl-l1](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-e/img-e-praxis-tl-l1/img-e-praxis-tl-l1.html) | 8×1 | 8/8 | 9 | 9 | 4 / 4 | 8/8 |
| [img-e-praxis-tl-l2](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-e/img-e-praxis-tl-l2/img-e-praxis-tl-l2.html) | 12×2 | 12/12 | 9 | 9 | 6 / 6 | 12/12 |
| [img-e-praxis-tl-l3](https://htmlpreview.github.io/?https://github.com/rh-waterford-et/voli-evaluation/blob/main/results/ocp/img-e/img-e-praxis-tl-l3/img-e-praxis-tl-l3.html) | 20×4 | 20/20 | 16 | 17 | 10 / 10 | 19/20 |

All responses were valid images (PNG signature and header checked; zero
unverified). Every EPP routing decision was captured (0
partial/missing/ambiguous). RR and TL latency is indistinguishable.

## What it means

Image editing behaves like image generation on this path:

- **RR behaved as designed**: a perfect 50/50 split at every load.
- **TL tied on 39 of 40 decisions**, so the aggregate split is 50/50 from
  tie-break rotation. In the single decision where scores differed, the
  picker chose the less-loaded pod — keeping the sweep-wide streak intact
  (every differing decision across all five workloads has picked the
  less-loaded pod).
- As with generations, a pod serving a 9–16 s edit contributes no visible
  load to later scorings: scores track the current request's prompt length
  and do not accumulate, even though requests overlap in time. The token
  estimate for this endpoint covers the prompt text; the uploaded image
  contributes metadata, not tokens, and output-generation cost is omitted.

**Summary:** editing confirms the image-generation finding with a second
endpoint on the same model — the scoring mechanism is correct when a
difference exists, but generation-time load is invisible to the scorer on
this path, so token-load behaves like round robin here. Contrast
[embeddings](../emb/), where fast non-streaming requests at high
concurrency produced sustained dispatch overlap and a visibly load-aware
distribution.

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
- Image size was left at the server default; the input image is recorded by
  hash and was identical across all runs.

## Folders

Each `img-e-praxis-<epp>-<load>` folder holds the dashboard's timestamped
run directory (`meta.json`, `log.txt`, `profiles/`, `prompts.txt`)
unchanged, plus a self-contained HTML export of the same run
(`img-e-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare
runs in the dashboard.
