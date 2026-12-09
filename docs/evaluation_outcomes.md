# VOLI Multimodal Evaluation - Outcomes and OpenShift AI 3.7 Readiness Gaps

**Status:** Initial consolidated assessment, 9 December 2026
**Test environment:** Shared OpenShift 4.22.6 / OpenShift AI 3.5.4 cluster, with ROSA model and scorer validation
**Target:** OpenShift AI 3.7 multimodal reference deployment
**Overall assessment:** Functional inference and EPP routing demonstrated on the tested paths; a complete 3.7 deployment is not yet validated.

## 1. Results at a glance

### RR versus token-load - OCP benchmark results

These are the team's recorded **direct Praxis -> EPP -> model** benchmarks on the ROSA `omni-validation` environment, with MaaS bypassed. For each workload, a KServe-managed serving pod and a temporary second pod shared an EPP pool. RR used `noScorersProfile`; TL used `tokenLoadProfile` with the in-flight producer and `token-load-scorer` (`queueThresholdTokens: 8192`). All recorded runs used **one measured repeat per configuration**. The table shows the highest tested load (L3); each linked folder contains L1, L2 and L3 evidence for both profiles.

| Workload and evidence | L3 requests / concurrency | Valid RR / TL | L3 p50 E2E RR / TL | TL unequal-score decisions | Outcome |
| --- | --- | --- | --- | --- | --- |
| [TTS](../results/ocp/tts/) | 100 / 8 | 100/100 / 100/100 | 1,157 / 1,132 ms | 4 / 190 across L1-L3 | Nearly all scores tied; no TL latency benefit established. |
| [Chat completions](../results/ocp/chat-c/) | 100 / 8 | 100/100 / 100/100 | 1,868 / 1,836 ms | 19 / 190 across L1-L3 | Some differentiated prompt-load estimates; no established latency benefit. |
| [Embeddings](../results/ocp/emb/) | 100 / 8 | 100/100 / 100/100 | 337 / 347 ms | 36 / 100 at L3 | Most visible differentiated load signal; TL picks shifted to 48/52, without faster responses. |
| [Image generation](../results/ocp/img-g/) | 20 / 4 | 20/20 / 20/20 | ~26 / ~26 s | 1 / 40 across L1-L3 | Long generation was not persistently represented in token-load scores. |
| [Image editing](../results/ocp/img-e/) | 20 / 4 | 20/20 / 20/20 | ~16 / ~16 s | 1 / 40 across L1-L3 | Same load-accounting limitation as image generation. |
| [ASR batch](../results/ocp/asr-b/) | 100 / 8 | 100/100 / 100/100 | 532 / 517 ms | 6 / 100 at L3 | Small signal at highest concurrency; no meaningful latency difference established. |
| [ASR streaming](../results/ocp/asr-s/) | 100 / 8 | 100/100 / 100/100 | 520 / 524 ms | 14 / 190 across L1-L3 | Small signal; L3 TL picks shifted to 51/49, without latency improvement. |

**How to read this table:** The differing-score counts span all loads except where marked L3. In the recorded cases with unequal candidate scores, the picker chose the lower-scored candidate. This verifies selection against the **reported scores**, not that those scores measured actual GPU work or that TL improved performance. L3 latency values are descriptive single-run observations, not statistically conclusive comparisons. For ASR, both modes used the same seven-second WAV input; streaming here means `stream=true` in the transcription **response**, not live microphone streaming.

### Functional endpoint results - tested MaaS path versus internal diagnostic

These are separate **7 December 2026 functional checks** on the OpenShift AI 3.5.4 integration. They must not be conflated with the direct Praxis RR/TL benchmarks above.

| Endpoint | Model | MaaS-governed result | Internal diagnostic / limitation |
| --- | --- | --- | --- |
| `POST /v1/completions` | Qwen3-8B | **Pass**, HTTP 200; nonempty text | [Endpoint evidence](../deploy/docs/validation/omni-endpoint-results-2026-12.md) |
| `POST /v1/embeddings` | Qwen3-Embedding-0.6B | **Pass**, HTTP 200; 1,024-dimensional vector | [Endpoint evidence](../deploy/docs/validation/omni-endpoint-results-2026-12.md) |
| `POST /v1/audio/speech` | Qwen3-TTS | **Pass**, HTTP 200; WAV output | Functional format check, not audio-quality certification. |
| `GET /v1/audio/voices` | Qwen3-TTS | **Pass**, HTTP 200; voice list | Metadata endpoint; missing and invalid credentials were also checked. |
| `POST /v1/images/generations` | FLUX.2-klein-4B | **Pass**, HTTP 200; recognized image signature | Output was not retained for visual-quality review. |
| `POST /v1/rerank` | BGE-reranker-v2-m3 | **Pass**, HTTP 200; relevant document ranked first | Used vLLM; other integrated model tests used vLLM-Omni. |
| `POST /v1/audio/transcriptions` | Qwen3-ASR-0.6B | **Blocked**, HTTP 400 at MaaS multipart pre-processing | **Pass internally:** Praxis/EPP returned 200 with transcript. MaaS test did not use an ASR-entitled key. See [ASR findings](../deploy/docs/validation/asr-multipart-findings.md) and [ASR benchmark folders](../results/ocp/asr-b/). |
| `POST /v1/images/edits` | FLUX.2-klein-4B | **Blocked**, HTTP 400 at MaaS multipart pre-processing | **Pass internally:** Praxis/EPP returned 200 with recognized image. See [image-edit benchmarks](../results/ocp/img-e/). |

Source: [Functional endpoint findings](../deploy/docs/validation/omni-endpoint-results-2026-12.md) and [sanitized request records](../deploy/endpoint-validation/results/2026-12-07.json). The direct ASR benchmark successes **do not** resolve the MaaS-governed multipart failure, because MaaS, its authentication, subscriptions and payload processors were not on the benchmark path.

## 2. Why we tested on OpenShift AI 3.5.4 rather than 3.6

The original request was to validate on **OpenShift AI 3.6**. The available environment was a **multi-tenant OpenShift 4.22.6 cluster running OpenShift AI 3.5.4**, shared with other teams. We did not have the authority to upgrade its OpenShift AI installation or change cluster-wide operators independently; doing so could affect other teams' deployments and ongoing work. Rather than introduce that risk, the team proceeded with the existing 3.5.4 environment after agreement to use it for initial validation, explicitly carrying the version difference as a limitation.

This let us validate model endpoints, Praxis/MaaS/KServe integration and EPP scorer behaviour using the infrastructure available, without representing those observations as a successful 3.6 installation. **The 3.6 request was not fulfilled as a version-specific validation**, and neither 3.6 nor the eventual **3.7 target** inherits the results automatically. Version-specific component support, configuration and end-to-end behaviour must be checked on the actual target deployment.

See the [historical 3.6 target plan](../deploy/docs/recovery/rhoai-3.6-target.md) and [administrator handover](../deploy/docs/recovery/admin-handover.md) for the original deployment constraints and design decisions.

## 3. What we demonstrated and what remains uncertain

### Demonstrated on the tested paths

- KServe-managed inference endpoints were reachable through the recorded 3.5.4 integrated routing configuration for the six successful MaaS-governed checks.
- Direct internal Praxis/EPP diagnostic requests succeeded for multipart ASR and image editing even where the installed MaaS pre-processor rejected the corresponding governed requests.
- Direct Praxis/EPP RR and TL benchmarks completed across **seven** OCP workload variants: TTS, chat completions, embeddings, image generation, image editing, ASR batch and ASR streaming.
- EPP decision records captured candidate scoring and intended selection; the picker consistently chose the lower-scored candidate when reported token-load scores differed.
- Preserved benchmark runs include request counts, latencies, profile records, logs and offline HTML exports. See the [results index](../results/README.md).

### Important limitations

- **No consistent TL performance advantage over RR was demonstrated.** The token-load signal was frequently tied or tracked short dispatch overlap rather than ongoing multimodal generation. Embeddings showed the clearest differentiation, but not faster measured latency.
- **A picker decision is not independent serving-pod attribution.** The detailed benchmarks principally establish the EPP's intended target, not independent proof of which backend served each request.
- **Only one measured repeat per configuration** is archived for the newer OCP comparisons. The [test matrix](test_matrix.md) requests three alternating repeats; current figures remain an initial baseline.
- **Two-pod tests were not a fully managed two-replica deployment.** They used a KServe-managed pod paired with a temporary second pod.
- **MaaS was bypassed in the RR/TL benchmarks.** Benchmark outcomes cannot be presented as governed, full-stack performance results.
- **Multipart support is still blocked on the tested MaaS path.** ASR requires a retest with appropriate model-specific MaaS entitlement as well as a supported multipart handling path.
- **An earlier TTS response-header experiment was rolled back** after an incorrect audio Content-Type; the exact relationship between response lifecycle signals and in-flight estimate release remains unconfirmed. See [EPP observations](../deploy/docs/validation/omni-epp-findings-2026-12.md).

## 4. Outstanding 3.7 readiness gaps and acceptance evidence

These are proposed engineering priorities, **not formally agreed 3.7 EA or GA release blockers**. The team and component owners should confirm which are required for each milestone.

| Priority | Gap / current state | Evidence required to close |
| --- | --- | --- |
| **P0** | **Target-version validation.** Integrated evidence was gathered on 3.5.4, not a supported 3.6 or 3.7 reference installation. | Confirm target-version prerequisites, component/image compatibility, approved configuration and successful deployment with archived results. |
| **P0** | **Governed routing and endpoint ownership.** The target order and handoff among ingress, Praxis, MaaS and EPP are not fully proven. | Agree one supported request path and exactly one endpoint-selection owner; correlate an end-to-end request through governance, EPP and the serving pod, including trust-boundary checks. |
| **P0** | **MaaS multipart ASR and image editing.** The tested MaaS payload processor rejected both. | Correctly entitled multipart requests succeed through the full chosen governed path; invalid credentials and wrong-model access remain denied. |
| **P0** | **Governance and security coverage.** Key-denial checks exist, but revoked keys, quota/rate limits, production TLS/ingress and policy failure paths have not been comprehensively shown. | Repeatable positive/negative authorization tests, trusted identity propagation, TLS and governance enforcement; denied requests must not reach models. |
| **P1** | **Durable model replicas and attribution.** The benchmark's second serving pod was temporary. | Two KServe-managed replicas in one healthy pool, with scheduling/recovery tests and independent backend-attribution evidence. |
| **P1** | **Meaningful token-load accounting.** Picker order matched reported scores, but long-running multimodal work was often not visible in scores. | Correlate candidate scores with actual in-flight work and start/completion/failure/cancellation signals across representative workloads, including ASR. |
| **P1** | **Performance repeatability.** New OCP results comprise single measured repeats via direct Praxis. | Matched, alternating RR/TL repetitions with latency and throughput variation; add other requested gateway paths or document why unavailable. |
| **P1** | **Streaming integrity and failure recovery.** Basic text/audio and ASR response streaming were observed, but lifecycle/error/header cases are incomplete. | Validate headers, response events, timeouts, cancellation and error handling without corrupting outputs or leaving stale EPP load. |

## 5. Recommended next steps

1. **Agree the supported 3.7 topology** with the Gateway, Praxis, MaaS and KServe owners, including routing selection, identity trust and access policy boundaries.
2. **Demonstrate one complete governed request** with independent backend attribution, then extend that path to entitled ASR and image-edit multipart requests.
3. **Investigate token-load lifecycle** under overlapping multimodal work, distinguishing prompt/duration estimates from actual active processing.
4. **Validate two managed serving replicas** and their recovery, pool membership and EPP selection.
5. **Repeat matched comparisons** and report variation before making performance claims for TL versus RR.
6. **Record each 3.7 closure** against an accepted criterion with linked deployment version, configuration, commands, results and any remaining caveats.

## 6. Handover conclusion

The work provides a concrete experimental baseline for functional multimodal inference, governed endpoint checks and direct Praxis/EPP scorer comparisons. It also identifies specific issues for the 3.7 reference: MaaS multipart handling, governed request handoff, durable replica management, scorer accounting and reliable performance comparison.

**Do not represent the evaluation as completion of the requested 3.6 installation, a validated 3.7 reference deployment, or a production-ready governed topology.** Keep the successful 3.5.4 and ROSA evidence as version- and path-specific results, and update readiness statuses only when target-version tests provide new proof.

### Related documentation

- [Project objective and 3.7 scope](../README.md)
- [Evaluation plan](evaluation_plan.md)
- [Test matrix](test_matrix.md)
- [Results index](../results/README.md)
- [3.5.4 serving references](../deploy/manifests/maas/omni-3.5-reference/README.md)
- [Historical 3.6 target design and constraints](../deploy/docs/recovery/rhoai-3.6-target.md)
- [Prior ROSA endpoint validation](../rosa-omni-validation/README.md)
