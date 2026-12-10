# Qwen3-Omni INT4 AutoRound — ROSA functional validation (2026-12-10)

## Identity and environment

- Model: `Intel/Qwen3-Omni-30B-A3B-Instruct-int4-AutoRound` (exact upstream checkpoint revision **not recovered**).
- Model cache: `/models/approved/qwen3-omni-int4-autoround` on PVC `omni-model-cache-a`.
- Deployment: `qwen3-omni-int4-v032`; ConfigMap: `qwen3-omni-int4-thinker`; namespace: `omni-validation`.
- Tested on one NVIDIA L40S, node `ip-10-0-1-254.ec2.internal`. Repo manifests sanitize node hostnames to placeholders.
- Runtime/image: vLLM/vLLM-Omni 0.32.0; image pinned in serving manifest.
- Pipeline: `qwen3_omni_moe_thinker_only`, `max_seq_len=4096`, `moe_backend='marlin'`.
- Tool parser: Hermes, with `--enable-auto-tool-choice`.

## Functional evidence (observed terminal responses)

| Test | Result | Limits |
| --- | --- | --- |
| `GET /v1/models` | Returned `qwen3-omni-int4`, `max_model_len: 4096` | API reachable through `oc port-forward`, not necessarily a publicly routed Service |
| Text chat | `12 * 7` returned `84`, `finish_reason: stop` | One request, not benchmarked |
| OGG audio URL → text | `mary_had_lamb.ogg` sample generated the recognizable spoken transcript, `finish_reason: stop`; 237 prompt tokens, 45 completion tokens | Functional content recognition, not accuracy/ASR benchmark |
| Text chat → function call | `get_weather` with `{"city":"Dublin"}`, `finish_reason: tool_calls` | Generated a tool call; **no external tool executed** |
| WAV audio → function call | macOS `say` generated "What's the current weather in Dublin? Please use the weather lookup tool." Converted with `afconvert -f WAVE -d LEI16@16000`; sent as base64 `audio_url` with text "Listen to the spoken request and use the appropriate tool." | Returned `get_weather` with `{"city":"Dublin"}`, `finish_reason: tool_calls`; no external tool executed |

**Startup evidence:** 13/13 safetensors shards loaded, 1,567 Thinker weights, `Using MarlinExperts`, 18.32 GiB model loading allocation, engine running, `Application startup complete`. Model loading allocation is **not** peak or steady-state VRAM. A previous 3-stage configuration and a 300-second timeout caused failures; restoring a one-stage pipeline and `--stage-init-timeout 900` allowed startup. `HOME` and cache directories under `/tmp` avoided arbitrary-UID cache permission errors.

## Exact tested API payloads (small reproducible examples)

Text:

```bash
curl -sS http://localhost:8000/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"qwen3-omni-int4","messages":[{"role":"user","content":"What is 12 multiplied by 7? Answer with only the number."}],"max_tokens":64,"temperature":0}'
```

Text tool calling (requires startup tool parser flags):

```json
{
  "model": "qwen3-omni-int4",
  "messages": [{"role": "user", "content": "What is the current weather in Dublin? Use the weather lookup tool."}],
  "tools": [{"type": "function", "function": {"name": "get_weather", "description": "Retrieve current weather for a specified city", "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}}],
  "tool_choice": "auto", "max_tokens": 128, "temperature": 0
}
```

For audio chat, send a user content array with `{"type":"audio_url","audio_url":{"url":"https://vllm-public-assets.s3.us-west-2.amazonaws.com/multimodal_asset/mary_had_lamb.ogg"}}`, followed by text directing transcription and `"modalities":["text"]`. The audio-to-tool test instead used an inline `data:audio/wav;base64,...` URL, with the same tool schema.

## Scope and reproducibility cautions

- Validation achieved text generation, audio understanding, text tool-call generation and audio-triggered tool-call generation. No end-to-end execution of the weather tool, throughput or latency benchmark, multi-request stability, Praxis/EPP integration, or model-produced speech validated.
- The deployment YAML was reconstructed from recorded working commands/configuration; the operator saved the full Deployment/ConfigMap snapshots locally. For exact live-state preservation, compare those exports before applying repository manifests.
- No Hugging Face model commit SHA for this successful INT4 preload was captured; the optional preload Job is suspended and deliberately fails fast until a verified revision is supplied.
