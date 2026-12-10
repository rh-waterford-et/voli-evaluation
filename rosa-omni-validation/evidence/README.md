# Evidence index and recovery gaps

The existing files were collected during ROSA model validation. Generated media is useful evidence of output, but does not on its own prove the entire API request lifecycle. Do not fabricate missing response metadata.

| Area | Artifacts available | What remains to recover |
| --- | --- | --- |
| Text completions / responses | `qwen3-text-endpoints/*.txt` | Original request body/params and exact model revision for the served instance |
| ASR | `asr/*response.json` | Original source audio and request params; preload catalogue pins Qwen3-ASR revision `deba00eb976b8daf9805ffd5d0fdcd7cafbb21b2` |
| Voice listing | `qwen3-tts-voices/get-response.txt` | None for the GET listing; this does not establish voice creation or inference |
| Speech | `tts/*.wav` | Exact prompts, voices, output formats, sample rates and model revisions for each sample; do not infer them from filenames |
| Image edits | `flux2-klein-edit/edited.png` and `response.json` | Original edit source and exact parameters; cache manifest pins FLUX revision `e7b7dc27f91deacad38e78976d1f2b499d76a294` |
| Image generations | No generation-specific response/image | Recover original `/v1/images/generations` output and prompt, separately from image edits |
| OCR workaround | `gemma4-ocr/` request, response, image and expected/actual text | Native `/v1/ocr` is unsupported; this is a successful chat-completions OCR test |
| Rerank | `bge-reranker/response.json` | Request payload/revision not retained |
| Video | `wan21-t2v/create-response.json` and `output.mp4` | Create response is `queued` with `progress: 0`, prompt `A small red ball rolling slowly across a wooden table`, `seconds: 4`, `fps: 8`; completed status/download response must be recovered |
| Realtime WebSocket | No client script/transcript/event log in this PR | Recover `test_realtime.py`, event log and transcript from original workspace; scrub hostnames/credentials; tested image required `soundfile` |
| Embeddings | Preload manifest and recovered serving Deployment | Original successful response and exact running Deployment not archived; model revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` |
| Qwen3-Omni experimental | `omni/` | Experimental, not successful validation |
| Qwen3-Omni INT4 Thinker-only (10 Dec 2026) | [`omni/qwen3-omni-int4-autoround-validation-2026-12-10.md`](omni/qwen3-omni-int4-autoround-validation-2026-12-10.md) | Four observed functional tests; complete raw request/response artifacts and exact checkpoint revision not archived |

**Reproducibility:** When original commands are recovered, record route, method, model/revision, input/prompt, generation parameters, response status and artifact names. If any value is unknown, record it as unknown rather than guessing.
