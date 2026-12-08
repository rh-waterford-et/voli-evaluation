# Multimodal endpoint validation: December 2026

On 7 December 2026 we tested eight endpoints on a shared OpenShift 4.22.6
cluster using OpenShift AI 3.5.4, KServe `LLMInferenceService`, standalone
Praxis, MaaS and llm-d. Six passed through the MaaS-governed path. Image
editing and audio transcription passed through an internal Praxis → EPP →
model diagnostic, but the MaaS Gateway rejected their multipart requests.
This is not validation of the planned fresh OpenShift AI 3.6 deployment.

## Request paths

The six successful governed tests used a local port-forward to a namespace
ingress, then Praxis frontend → MaaS Gateway/auth → post-MaaS Praxis →
KServe-managed EPP selection → model. A preview header selected this path.
The client used a model-specific MaaS key. Gateway and EPP request IDs were
correlated in the logs. KServe manages the serving resources; its controller
is not in the request path. See the [KServe LLMInferenceService control-plane
architecture](https://kserve.github.io/website/docs/concepts/architecture/control-plane-llmisvc).

For the two multipart diagnostics, a local `oc port-forward` connected to the
internal post-MaaS Praxis router → EPP → model. Those tests bypassed the
frontend Gateway and MaaS, including authentication, entitlement and rate
limits. They are **not governed end-to-end passes** or public unauthenticated
endpoints.

## Results

| Endpoint | Model | Observation |
| --- | --- | --- |
| `POST /v1/completions` | Qwen3-8B | MaaS path: 200 and a non-empty text choice. |
| `POST /v1/embeddings` | Qwen3-Embedding-0.6B | MaaS path: 200 and a 1,024-dimensional vector. |
| `POST /v1/audio/transcriptions` | Qwen3-ASR-0.6B | MaaS probe: 400 at multipart pre-processing. Praxis/EPP bypass: 200 and a non-empty transcript containing the expected word. The MaaS probe key was for FLUX, not entitled to ASR. |
| `POST /v1/audio/speech` | Qwen3-TTS | MaaS path: 200 and WAV audio. |
| `GET /v1/audio/voices` | Qwen3-TTS | MaaS path: 200 and a voice list. This is metadata, not generated inference. No key returned 401; an invalid key returned 403. |
| `POST /v1/images/generations` | FLUX.2-klein-4B | MaaS path: 200 and an image with a recognized file signature. |
| `POST /v1/images/edits` | FLUX.2-klein-4B | MaaS path: 400 at multipart pre-processing. Praxis/EPP bypass: 200 and an image with a recognized signature. |
| `POST /v1/rerank` | BGE-reranker-v2-m3 | MaaS path: 200, with two results and the relevant document first. This workload used vLLM; the other model tests used vLLM-Omni. |

The [sanitized test records](../../endpoint-validation/results/2026-12-07.json)
include response checks, request IDs and limitations. The input/output image
was not retained or visually inspected. A separate direct-model control also
passed for both multipart endpoints; that control bypassed Praxis and EPP.

## Multipart and ASR access limits

The model-specific image-edit route was selected by the Gateway, and its
request used the existing FLUX subscription. The transcription probe selected
the ASR route but used an existing FLUX key: no ASR-specific MaaS model
registration, subscription or authorization policy was created. Both failed
before reaching their EPPs. The installed MaaS `payload-pre-processing`
service logged the same Gateway request IDs and a JSON parse error on the
multipart bodies. The observed processor revision was `a8bbe6a6a75a`; the
finding does not establish the behavior of all MaaS releases.

In both successful bypass checks the EPP reported that model rewriting was
skipped; the request and target model names matched. A different alias was
not validated. [Earlier ASR findings](asr-multipart-findings.md) contain
additional background. An authorized ASR end-to-end retest needs both
appropriate MaaS access and a supported resolution for multipart handling.

## What the checks do not prove

- These are small functional smoke tests, not quality evaluation, performance
  benchmarks, or validation of streaming, large files or all audio formats.
- Successful requests used one serving replica at a time. They do not prove
  load-aware multi-replica balancing, stable non-zero token scoring or behavior
  under sustained load.
- Apart from the voices no-key and invalid-key checks, the endpoint runs did
  not systematically test denial, revoked keys, wrong-model entitlement or
  quota enforcement. Test keys requested a 15-minute expiry; expiry was not
  independently verified.
- The TTS EPP used an upstream image to investigate token estimation; its
  support status with the OpenShift AI 3.5.4 deployment was not established.
  A two-replica experiment observed non-zero in-flight estimates, but used a
  temporary second pod and an experimental Praxis response-header setting
  that was rolled back after an incorrect audio content type. It did not
  establish durable, correct load-aware balancing. See the [EPP notes](omni-epp-findings-2026-12.md).
- The BGE scheduler pod's CPU request was reduced in place for the test. That
  live change was not in its LLMInferenceService template, so a replacement
  could remain pending. The reference proposes an explicit request; that
  proposed redeployment adjustment has not been validated on the cluster.

Use the [endpoint validation kit](../../endpoint-validation/README.md) to
repeat checks and the [sanitized configuration references](../../manifests/maas/omni-3.5-reference/README.md)
to review deployment requirements. Neither is a validated installer.
