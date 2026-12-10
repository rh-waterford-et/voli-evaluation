# Chat, audio-in with tool calls — OpenShift cluster (Praxis direct path)

Audio-driven tool calling (`/v1/chat/completions`, model `qwen3-omni-int4`,
audio clip in, streamed text and structured text tool calls out) on the
model architecture team's ROSA cluster, namespace `omni-validation`. Run on
10 December 2026 with the
[scorer evaluation tool](https://github.com/rh-waterford-et/voli-scorer-evaluation).
This is the non-realtime voice-agent path: a recorded clip rides inline in
the chat request, the model understands it natively (no separate ASR call)
and returns JSON tool calls for the application to execute.

## What was tested

The serving spine for this model was new: a `qwen3-omni-int4-kserve`
LLMInferenceService (Qwen3-Omni 30B INT4 AutoRound, Thinker-only pipeline,
Marlin backend, tool parsing enabled — deployed and functionally validated
by a colleague as a standalone pod, wrapped here in KServe following the
same patterns as the other workloads) plus a dedicated `voli-omni-epp-router`
Praxis router. Same arrangement as the rest of the series: two serving pods
in one EPP pool — the KServe-managed pod plus one **temporary** second pod —
with requests through a local port-forward, **MaaS bypassed**. The scheduler
ran llm-d-router v1.1.0 with JSON score logging at high verbosity.

Two EPP profiles at three load levels (`N×C` = N requests, up to C
concurrent):

- **RR** — `noScorersProfile`: round robin baseline, no scorers.
- **TL** — `tokenLoadProfile`: `token-load-scorer` with the in-flight load
  producer (`queueThresholdTokens: 8192`).

Every request carried the same 7-second WAV asking for one of the two
declared tools (`get_weather`, `book_table`) plus the same fixed text
instruction, `max_tokens` 256, streaming. One repeat per combination; each
profile was warmed up first with a small throwaway run (not kept here). See
the [test matrix](../../../docs/test_matrix.md) for the procedure.

**Serving-config note:** the deployment uses the colleague's functional
bring-up configuration — `max_num_seqs: 1` and `enforce_eager: true`, one
in-flight sequence per pod. All latency numbers below reflect that
single-stream configuration, not the model's throughput potential.

## Results

| Run | Load | Valid | Tool-call responses | p50 E2E (s) | p99 E2E (s) | p50 TTFT (s) | Picks per pod | TL score ties |
|---|---|---|---|---|---|---|---|---|
| chat-ai-praxis-rr-l1 | 30×1 | 30/30 | 30/30 | 6.0 | 6.3 | 0.9 | 15 / 15 | — |
| chat-ai-praxis-rr-l2 | 60×4 | 60/60 | 60/60 | 10.0 | 14.4 | 5.3 | 30 / 30 | — |
| chat-ai-praxis-rr-l3 | 100×8 | 100/100 | 100/100 | 17.8 | 27.1 | 13.4 | 50 / 50 | — |
| chat-ai-praxis-tl-l1 | 30×1 | 30/30 | 30/30 | 5.8 | 6.4 | 0.9 | 15 / 15 | 30/30 |
| chat-ai-praxis-tl-l2 | 60×4 | 60/60 | 60/60 | 10.6 | 14.6 | 5.5 | 30 / 30 | 60/60 |
| chat-ai-praxis-tl-l3 | 100×8 | 100/100 | 100/100 | 19.3 | 32.1 | 14.0 | 50 / 50 | 100/100 |

Every EPP routing decision was captured (0 partial/missing/ambiguous).
RR and TL latency is indistinguishable. The rising TTFT with concurrency is
server-side queueing from the single-stream serving config, not routing.

## What it means

- **Functionally, this closes the voice-agent path end to end:** all 380
  requests across both profiles finished with `finish_reason: tool_calls`
  and 100% valid tool-call responses — the model heard the clip, understood
  the request, and emitted parseable JSON tool calls (1–2 per request) on
  the plain batch chat endpoint, no realtime/duplex session involved.
- **Routing-wise, this is the lowest-signal workload of the series — and the
  most informative one.** TL tied on **all 190 decisions**: every score was
  the same 0.9718, meaning each request saw only its own estimate (~236
  tokens from the 7-second clip — confirmed: inline audio does feed the
  token estimate) and never any load from another request.
- That refutes the expectation that this workload would show the *best*
  load visibility — it had the largest per-request estimate (236 tokens) and
  the longest generations (6–19 s) of the sweep. The explanation completes
  the picture built across the series: on this path, in-flight load is
  visible only during the brief dispatch phase, and this workload's
  refill pattern never overlaps it — with the single-stream server, a
  completion every ~6–18 s triggers exactly one lone new dispatch, so no
  request ever shares the window with a sibling. Embeddings showed the
  opposite extreme (rapid refills, 36% differing decisions at L3) because
  new requests arrive while predecessors are still inside the window.
- Combined with the earlier probes (a pod mid-image-generation or
  mid-audio-stream shows no load), the release mechanism on this
  Praxis ext-proc path behaves as effectively immediate — load is not
  counted for generation duration, and no response event ever reaches
  the producer.

**Summary:** the audio-in tool-calling path works perfectly (380/380 valid
tool calls); token-load on this path sees only each request's own estimate,
so TL was exactly round robin here — the sharpest evidence in the series
that the current in-flight accounting tracks dispatch, not work.

## Caveats

- Single repeat per combination — an initial result. The
  [test matrix](../../../docs/test_matrix.md) asks for three alternating
  repeats; more testing welcome.
- The second serving pod was temporary; a durable two-replica deployment
  remains unproven. The KServe service and router created for this test are
  new and follow the reference-architecture patterns — whether they become
  the durable serving path for this model is an open team decision.
- Latency reflects the single-stream `max_num_seqs: 1` configuration; a
  throughput-tuned variant (more concurrent sequences, CUDA graphs) is a
  follow-up and would change every latency number here.
- Serving-pod attribution is from EPP selection records, not independent
  gateway logs. MaaS was bypassed; one fixed 7-second clip and one fixed
  instruction, recorded by hash with each run.

## Folders

Each `chat-ai-praxis-<epp>-<load>` folder holds the dashboard's timestamped
run directory (`meta.json`, `log.txt`, `profiles/` and the saved input
audio) unchanged, plus a self-contained HTML export of the same run
(`chat-ai-praxis-<epp>-<load>.html`). See the
[top-level results README](../../README.md) for how to view and compare
runs in the dashboard.
