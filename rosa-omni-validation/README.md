# ROSA vLLM / vLLM-Omni endpoint validation

This folder collects deployment references and selected evidence from functional testing on ROSA with two NVIDIA L40S (48 GB) GPU workers. Tested runtime versions were vLLM 0.32.0 and vLLM-Omni 0.32.0, with one GPU per served model.

**Validation archive, not an installer.** Do not run `oc apply -R -f manifests/` against a live cluster. These files include test-time resources, historical diagnostics and experimental configurations. Select resources individually and review namespace, worker selector placeholders, PVCs, model cache, dependency Secrets and replica counts.

## Endpoint results

These represent observations from the prior test sessions. Not all requests or terminal response records were archived. The [evidence index](evidence/README.md) distinguishes recorded evidence from missing artifacts.

| Target route | Tested model | Observation | Included evidence |
| --- | --- | --- | --- |
| `/v1/completions` | Qwen3-8B | Successful response | Saved response |
| `/v1/embeddings` | Qwen3-Embedding-0.6B | Functionally validated during testing | Preload manifest; recovered serving Deployment, response missing |
| `/v1/audio/transcriptions` | Qwen3-ASR-0.6B | Successful transcription | Saved responses |
| `/v1/audio/speech` | Qwen3-TTS and other TTS models | Audio generated | WAV outputs; exact request parameters need recovery |
| `/v1/audio/voices` | Qwen3-TTS | **GET listing only** | Saved JSON and HTTP 200 |
| `/v1/images/generations` | FLUX.2-klein-4B | Generated images during testing | Generation-specific output not retained |
| `/v1/images/edits` | FLUX.2-klein-4B | Successful edit | Edited PNG and response |
| `/v1/rerank` | BGE-reranker-v2-m3 | Successful reranking | Saved response |
| `/v1/ocr` | Gemma 4 E2B IT | **Native endpoint returned 404;** OCR worked via `/v1/chat/completions` | Test image, request, response, expected/actual text |
| `/v1/videos` | Wan2.1-T2V-1.3B | MP4 obtained during testing | MP4 and initial queued job response; terminal status missing |
| `/v1/realtime` | Voxtral Mini 4B Realtime | WebSocket transcription succeeded | Original test script, input WAV, event log and transcript recovered |
| `/v1/responses` | Qwen3-8B | Successful response | Saved response |
| `/v1/chat/completions` | Qwen3-Omni INT4 AutoRound (Thinker-only) | Text, audio-to-text, text tool calls and audio-driven tool calls succeeded on one L40S (10 Dec 2026) | [Validation record](evidence/omni/qwen3-omni-int4-autoround-validation-2026-12-10.md); reconstructed serving/preload examples |

**Capability versus route:** OCR functionality is demonstrated, but the native `/v1/ocr` endpoint was not supported. `/v1/audio/voices` GET is a listing operation, not inference. Additional transport integration work is outside this PR's current scope.

## Known limitations

- **Voxtral realtime:** The tested image needed a temporary startup installation of `soundfile` for WebSocket transcription. Build a pinned image before repeated use. The original, dependency-free Deployment is in `reference/` and should not be applied.
- **Qwen3-Omni FP8:** The earlier experimental attempts are retained as historical reference; they did not demonstrate full single-L40S functionality. **A separate Intel INT4 AutoRound Thinker-only deployment passed four functional smoke tests on one L40S on 10 December 2026.** See the [validation record](evidence/omni/qwen3-omni-int4-autoround-validation-2026-12-10.md). This does not establish full three-stage audio generation or production support.
- **Embeddings:** The original Deployment configuration was recovered directly from OpenShift, with Kubernetes-generated metadata removed and the worker hostname sanitized.
- **Secrets:** The gated Voxtral TTS preload expects an operator-provided Kubernetes Secret named `hf-voxtral-tts-read` containing key `HF_TOKEN`. Change the name to the real Secret in your environment; never commit token values.
- **Cache markers:** The FLUX.2-klein preload now writes `.rosa-revision` consistently. Historical cached content may retain `.wetlab-revision` until reprocessed; the manifests alone do not rename a marker on an existing PVC.

## Layout

- `manifests/preload/`: model preload Jobs, generally suspended
- `manifests/serving/`: serving Deployments and Kubernetes ConfigMaps
- `manifests/networking/`: networking examples
- `manifests/maintenance/`: diagnostics and storage maintenance, not safe for bulk application
- `reference/`: raw vLLM-Omni stage configuration, model inventory and obsolete Voxtral baseline
- `evidence/`: archived media and API responses, plus [evidence-index limitations](evidence/README.md)

## Status

The currently agreed endpoint validation work has been captured for review. Separate integration decisions will follow internal discussion.
