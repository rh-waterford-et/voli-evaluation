# VOLI Multimodal Evaluation - Outcomes and OpenShift AI 3.7 Readiness Gaps

**Status:** Initial consolidated assessment, 9 December 2026
**Evidence baseline:** Tests recorded on OpenShift 4.22.6 / OpenShift AI 3.5.4 and separate ROSA vLLM 0.32.0 validation
**Target:** OpenShift AI 3.7 multimodal reference deployment
**Overall assessment:** Functional and routing feasibility demonstrated for selected paths; **3.7 end-to-end readiness is not yet demonstrated**.

## Executive summary

The evaluation established that several text, speech, image and ranking endpoints can be served through a KServe-managed inference stack, standalone Praxis and llm-d Endpoint Picker (EPP), with selected requests additionally passing through MaaS governance. Six endpoint checks succeeded through the tested MaaS path. Audio transcription and image editing succeeded via an **internal Praxis → EPP → model** diagnostic path, but the MaaS-governed multipart requests returned HTTP 400 at the installed payload pre-processor. These two bypass passes are not evidence of MaaS authentication or authorization for those endpoints.

Separate round-robin (RR) versus token-load (TL) benchmark runs were collected for TTS, text completions, embeddings, image generation and image editing. The EPP selected the lower-scored candidate whenever unequal scores were observed in the reported runs. However, the token-load signal was frequently tied or reflected short request-dispatch overlap rather than ongoing multimodal generation. None of the recorded single-repeat comparisons establishes a latency improvement over RR.

The recorded work is valuable **engineering validation and a baseline for follow-up**, not an OpenShift AI 3.7 reference installation, production-ready governed topology, or completed performance qualification.

## 1. Environments and scope

| Evidence set | Environment / path | What it establishes |
| --- | --- | --- |
| December integrated endpoint checks | OpenShift 4.22.6 / OpenShift AI 3.5.4; local port-forward to a namespace ingress; Praxis, MaaS and KServe-managed EPP | Functional checks and request-path correlation for the tested configuration. |
| Multipart diagnostics | Local port-forward to internal post-MaaS Praxis → EPP → model | Model-facing multipart handling without the MaaS Gateway or its access controls. |
| OCP RR/TL benchmarking | ROSA `omni-validation`; direct port-forward to model-specific Praxis/EPP routers; llm-d-router v1.1.0; KServe-managed pod plus a temporary second pod | Initial two-candidate picker and latency comparisons, **with MaaS bypassed**. |
| Earlier ROSA endpoint validation | vLLM/vLLM-Omni 0.32.0 manifests and archived responses/media | Supplementary endpoint/model compatibility evidence; not the same integrated deployment as the December MaaS tests. |

Do not combine these into a claim that one complete path, model fleet or operator version passed every test. In the 3.5.4 integrated checks, BGE reranking used vLLM; the other recorded model tests used vLLM-Omni. Version- and image-specific behaviour must be rechecked for 3.7.

## 2. Functional endpoint outcomes

| Endpoint | Recorded observation | Conclusion |
| --- | --- | --- |
| `POST /v1/completions` | HTTP 200, nonempty completion, MaaS Gateway/EPP request-ID correlation | **Validated on the tested MaaS path**. |
| `POST /v1/embeddings` | HTTP 200, 1,024-dimensional embedding, correlated routing | **Validated on the tested MaaS path**. |
| `POST /v1/audio/speech` | HTTP 200, WAV output | **Validated on the tested MaaS path**; not audio-quality certification. |
| `GET /v1/audio/voices` | HTTP 200, voice list; no-key/invalid-key checks recorded | **Validated as metadata listing**, not inference. |
| `POST /v1/images/generations` | HTTP 200; decoded image signature recognized | **Validated as functional response**; visual quality not established. |
| `POST /v1/rerank` | HTTP 200; two results with relevant document first | **Validated on the tested MaaS path**. |
| `POST /v1/images/edits` | HTTP 400 at MaaS multipart pre-processing; HTTP 200 with recognized image via internal Praxis/EPP | **Blocked on tested MaaS path; internal diagnostic passed**. |
| `POST /v1/audio/transcriptions` | HTTP 400 at MaaS multipart pre-processing; HTTP 200 with transcript via internal Praxis/EPP | **Blocked on tested MaaS path; internal diagnostic passed**. ASR-specific MaaS entitlement was not tested. |

**Important boundary:** The multipart failures were observed with the installed MaaS `payload-pre-processing` service, not proved for every MaaS release. The transcription MaaS probe used a FLUX-entitled key and no ASR-specific MaaS model access was created. Retests need both a multipart-handling resolution and the correct access policy.

Evidence: [Integrated endpoint findings](../deploy/docs/validation/omni-endpoint-results-2026-12.md), [sanitized request records](../deploy/endpoint-validation/results/2026-12-07.json), [endpoint validation client](../deploy/endpoint-validation/README.md).

## 3. RR versus token-load: benchmark findings

The five newer OCP workload comparisons used RR (`noScorersProfile`) and TL (`tokenLoadProfile`, `token-load-scorer` with in-flight producer and `queueThresholdTokens: 8192`) at L1/L2/L3 loads. The benchmark path was **direct Praxis → EPP → model**, with MaaS bypassed. All these recorded comparisons used one measured repeat per configuration, despite the matrix prescribing three.

| Workload | Observed unequal-score TL decisions | Interpretation | Latency conclusion |
| --- | --- | --- | --- |
| TTS | 4 of 190 | Most decisions tied; long streaming generation was not reflected as persistent in-flight token load in these observations. | No demonstrated TL improvement. |
| Chat completions | 19 of 190 | Mixed prompt lengths produced occasional differentiated estimates; the picker chose the lower-scored candidate in all 19. | No demonstrated TL improvement. |
| Embeddings | 36 of 100 at L3 (36%; L1/L2 tied) | Overlapping short requests produced sustained-enough unequal estimates to shift the aggregate pick distribution from 50/50 to 48/52. | L3 p50: RR 337 ms, TL 347 ms; no benefit demonstrated. |
| Image generation | 1 of 40 | Estimated prompt load was briefly visible; a 15–27 s image generation did not remain visibly counted by the scorer. | No demonstrated TL improvement. |
| Image editing | 1 of 40 | Similarly, image-editing work lasting roughly 9–16 s was not persistently represented in the observed token-load scores. | No demonstrated TL improvement. |

**What is supported:** Given the **reported scores**, the picker selected the lower-scored candidate in the observed unequal-score decisions. **What is not established:** that those scores faithfully measured active GPU work, that a selected backend independently served every request, or that TL improves tail latency, throughput or capacity. An exact 50/50 split may be consistent with tie-breaking; it is not evidence that the load signal is useful.

The results point to a **request-lifecycle/load-accounting investigation**: when does EPP start, update and release its in-flight estimate, and does Praxis's response-processing configuration preserve the events required for long streaming or non-streaming multimodal operations? Earlier TTS experiments with a different response-header mode observed nonzero estimates but produced an incorrect audio Content-Type and were rolled back. That hypothesis requires tracing and controlled retesting, not an assumed fix.

Evidence: [TTS](../results/ocp/tts/README.md), [chat](../results/ocp/chat-c/README.md), [embeddings](../results/ocp/emb/README.md), [image generation](../results/ocp/img-g/README.md), [image editing](../results/ocp/img-e/README.md), [EPP observations](../deploy/docs/validation/omni-epp-findings-2026-12.md).

## 4. Outstanding 3.7 readiness gaps and acceptance evidence

| Priority | Gap / current status | Evidence required to close |
| --- | --- | --- |
| **P0** | **Target-platform compatibility - not validated.** Recorded integrated tests used 3.5.4; the repo does not contain a verified 3.7 installation. | Approved 3.7 component versions and supported image digests; installation prerequisites; clean-cluster deploy and successful test record. |
| **P0** | **Governed request ownership and EPP selection - incomplete.** The proposed ingress/Praxis/MaaS/EPP order and handoff remain version-specific design questions. | One agreed request path with exactly one endpoint selection; trace an authorized request from ingress through governance and EPP to the actual model pod; verify the selected target cannot be forged. |
| **P0** | **Multipart MaaS support - blocked in tested 3.5.4 path.** ASR and image edits returned pre-processing 400. | Authorized ASR and image-edit requests with correct model-specific keys succeed through the full chosen 3.7 governed path; negative entitlement checks also pass. |
| **P0** | **Governance and security coverage - partial.** Selected key-denial checks exist, but revoked keys, wrong-model access, rate limits/quotas, request-header trust, production TLS/ingress and policy failure handling are not comprehensively demonstrated. | Reproducible positive and negative authorization matrix, quota/rate-limit tests, trusted identity propagation and end-to-end TLS evidence; denial must not reach a model. |
| **P1** | **Durable multi-replica deployment - not validated.** Benchmark pools paired a managed pod with a temporary second pod. | Two KServe-managed healthy model replicas in an InferencePool; stable scheduling, recovery and endpoint attribution throughout repeated tests. |
| **P1** | **Meaningful token-load accounting - partial.** Picker decisions matched observed score ordering, but multimodal generation load was largely invisible. | Correlated EPP score/request lifecycle and actual in-flight work during overlapping requests; validate start, updates, completion and failures for TTS, image, chat and embeddings. |
| **P1** | **Repeatable benchmark comparisons - initial data only.** One measured repeat per combination, direct Praxis path and limited loads. | Three alternating matched RR/TL repeats per required matrix cell; comparable inputs/pools; p50/p99, throughput and failure-rate variation; both gateways or a documented reason each path is blocked. |
| **P1** | **Streaming, response integrity and failure recovery - incomplete.** Particular TTS and text flows passed; experimental header handling caused incorrect Content-Type. | Verify response types, partial/final events, cancellation, timeout, backend failure and EPP failure for supported text/audio flows without header corruption or stale in-flight counts. |
| **P2** | **Broader 3.7 scope - not established by this evaluation.** Batch/async multimodal handling, metering, BBR, multimodal in/out quality, and production-scale behaviour remain scope-dependent. | Owners decide release criteria; create bounded scenarios and archived results for each accepted feature, or explicitly defer it. |

Priorities here are proposed **engineering sequencing**, not an assertion of formal release blockers. Platform and feature owners should decide which items gate 3.7 EA versus GA.

## 5. Recommended sequence

1. **Agree the supported 3.7 architecture.** Identify Gateway and policy ownership, the single EPP selection point, and the trusted routing/identity handoff. Confirm version compatibility before reusing 3.5.4 examples.
2. **Demonstrate the smallest fully governed flow.** Trace one authorized and one denied request with correlated ingress, MaaS, Praxis, EPP and model evidence. Then extend to multipart ASR and image editing using valid subscriptions.
3. **Fix or characterize load-accounting lifecycle.** Compare EPP estimates against real overlapping requests, active work and completion signals. Do not equate prompt tokens alone with multimodal processing cost.
4. **Replace temporary second pods with managed replicas.** Confirm selection, readiness, failover and actual backend attribution.
5. **Repeat the matrix under controlled conditions.** Retain matched runs and uncertainty, then publish performance conclusions only where supported.
6. **Record target-specific closure.** For each accepted 3.7 criterion, link to deployment revision, test commands, correlated evidence, observed result and remaining limitation.

## 6. Decision / handover

**Current decision:** Preserve the 3.5.4 and ROSA results as a validated *experimental baseline* for the paths they exercised, but do **not** classify the integrated architecture, MaaS multipart support, multimodal load-aware performance or OpenShift AI 3.7 deployment as complete.

This document is a snapshot of repository evidence through **9 December 2026**. It is not a substitute for cluster inspection or a release sign-off. Update each gap with a linked 3.7 validation record as work progresses; avoid overwriting the earlier observations with an unqualified “pass.”

### Related documentation

- [Project objective and 3.7 scope](../README.md)
- [Evaluation plan](evaluation_plan.md)
- [Test matrix](test_matrix.md)
- [Results index](../results/README.md)
- [3.5.4 serving references and operational safeguards](../deploy/manifests/maas/omni-3.5-reference/README.md)
- [Historical 3.6 target architecture and open integration questions](../deploy/docs/recovery/rhoai-3.6-target.md)
- [Prior ROSA model and endpoint validation](../rosa-omni-validation/README.md)
