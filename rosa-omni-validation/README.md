# ROSA vLLM / vLLM-Omni Endpoint Validation

Functional validation of OpenAI-compatible inference endpoints using
vLLM 0.32.0 and vLLM-Omni 0.32.0 on Red Hat OpenShift Service on AWS (ROSA).

## Environment

- Platform: ROSA / OpenShift
- GPU hardware: 2 × NVIDIA L40S (48 GB each)
- Deployment model: one GPU per inference workload
- Runtime: vLLM 0.32.0 and vLLM-Omni 0.32.0
- Model storage: persistent PVC-backed model caches
- Models deployed as Kubernetes Deployments, scaled to zero when idle

The manifests are reference configurations, not a fully automated
cluster installation. Environment-specific values must be reviewed before use.

## Endpoint validation

| Endpoint | Model | Result |
| --- | --- | --- |
| `/v1/completions` | Qwen3-8B | Passed |
| `/v1/embeddings` | Qwen3-Embedding-0.6B | Passed |
| `/v1/audio/transcriptions` | Qwen3-ASR-0.6B | Passed |
| `/v1/audio/speech` | Qwen3-TTS | Passed |
| `/v1/audio/voices` | Qwen3-TTS | GET validated |
| `/v1/images/generations` | FLUX.2-klein-4B | Passed |
| `/v1/images/edits` | FLUX.2-klein-4B | Passed |
| `/v1/rerank` | BGE-reranker-v2-m3 | Passed |
| `/v1/ocr` | Gemma 4 E2B IT | OCR via chat completions |
| `/v1/videos` | Wan2.1-T2V-1.3B | Passed |
| `/v1/realtime` | Voxtral Mini 4B Realtime | Passed |
| `/v1/responses` | Qwen3-8B | Passed |
| `/v1/realtime/calls` | TBD | Not yet validated |

## Known limitations

### OCR

Native `/v1/ocr` was not available through the tested runtime.
OCR was successfully demonstrated using image input through
`/v1/chat/completions` with Gemma 4 E2B IT.

### Realtime

Voxtral Mini 4B Realtime successfully accepted PCM16 audio over a WebSocket
connection and returned incremental transcription events followed by a
completed transcription.

The runtime initially failed because the container lacked the `soundfile`
Python package. A temporary startup-time dependency installation was used.
For repeated deployment, this dependency should be included in the image.

### WebRTC

`/v1/realtime/calls` remains unvalidated. A WebRTC signalling and media
integration layer may be required in front of the realtime inference backend.

### Qwen3-Omni

Earlier Qwen3-Omni configurations are retained as experimental references.
They should not be interpreted as successfully validated deployments.

## Repository layout

- `manifests/preload/` - Model preload Jobs and catalogue definitions
- `manifests/serving/` - Model-serving Deployments
- `manifests/networking/` - Service and routing examples
- `manifests/maintenance/` - Storage inspection and maintenance examples
- `evidence/` - Selected validation outputs and generated media

## Reproduction notes

Model revisions and container images are pinned where specified by the
individual manifests. Refer to the manifests for runtime arguments,
resources, and model cache mount paths.

Do not apply manifests directly to a new environment without reviewing
node selectors, namespaces, PVC names, security contexts, image availability,
and required model weights.

## Status

Twelve of the thirteen targeted capabilities have been demonstrated, with
OCR validated via an alternative API route. The remaining target is
`/v1/realtime/calls`.
