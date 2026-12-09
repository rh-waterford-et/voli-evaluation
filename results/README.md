# Overview

Results are grouped by cluster: `lab-cluster` (our in-office lab in Waterford) and `ocp` (the OpenShift cluster used for evaluation). Under each cluster, results are grouped per test — e.g. `ocp/tts/` holds all TTS runs, each with a short README explaining what was tested and what the numbers mean. Note that `praxis` in the `ocp` run names means a direct Praxis path that bypassed MaaS; see each test README for the exact request path.

## Results format

Each test uses the following labels for easier access and comparison.

- Test Name
  - TTS (text-to-speech)
  - ASR-B (audio transcription, batch response)
  - ASR-S (audio transcription, `stream=true`)
  - EMB (embeddings)
  - IMG-G (image generation)
  - IMG-E (image editing)
  - CHAT-C (chat via `/v1/completions`, streaming text output)
  - CHAT-T (chat, streaming text output)
  - CHAT-TA (chat, streaming text and audio output)

- API Gateway
  - Istio
  - Praxis

- EPP
  - RR (round robin)
  - TL (token load, used in the existing results)
  - SP (any scorer profile; use its actual name when testing multiple profiles)

- Load
  - L1 (`30×1`; `8×1` for IMG-G and IMG-E)
  - L2 (`60×4`; `12×2` for IMG-G and IMG-E)

`N×C` means N total requests at up to C concurrent requests. See the [test matrix](../docs/test_matrix.md) for repeats, run naming and optional L3 loads.

Newer `ocp` results also include an optional **L3** (`100×8`; `20×4` for IMG-G and IMG-E), and group runs per test under the cluster directory (e.g. `ocp/tts/tts-praxis-rr-l1/`).

## Artifacts

Each test folder contains a complete dashboard run directory (`meta.json`, `log.txt`, `profiles/` and any saved inputs). Keep the timestamped run directory's name and internal structure unchanged. Newer runs keep a self-contained HTML export named after the run folder (e.g. `tts-praxis-rr-l1.html`) instead of a screenshot — open it in a browser to view the summary, charts, pod routing and per-request details offline. A per-test README is optional for run-specific notes; shared viewing instructions are below.

Warm-up runs sent before each profile's first measured run are not kept in the repository.

## View and compare results

Viewing and comparing saved results does not require cluster access or an `oc login`.

1. Clone [voli-scorer-evaluation](https://github.com/rh-waterford-et/voli-scorer-evaluation) if needed, then follow its [dashboard setup guide](https://github.com/rh-waterford-et/voli-scorer-evaluation/blob/main/dashboard/README.md) to install the local dependencies.

2. Copy the timestamped run directories into the tool's `dashboard/data/runs/` directory. For example, from this repository's root (assuming the tool is checked out alongside it):

   ```bash
   mkdir -p ../voli-scorer-evaluation/dashboard/data/runs/
   cp -Rn results/lab-cluster/tts-istio-rr-l1/20261123-111615-76f8e0 ../voli-scorer-evaluation/dashboard/data/runs/
   cp -Rn results/ocp/tts/tts-praxis-rr-l1/20261208-205625-4418c0 ../voli-scorer-evaluation/dashboard/data/runs/
   cp -Rn results/ocp/chat-c/chat-c-praxis-rr-l1/20261208-230017-6e8cfd ../voli-scorer-evaluation/dashboard/data/runs/
   ```

   The dashboard reads the copied runs from its own directory; it does not scan this repository's `results/` directory.

3. Start the dashboard from the tool repository:

   ```bash
   cd ../voli-scorer-evaluation
   dashboard/.venv/bin/uvicorn app:app --app-dir dashboard/backend --port 8765
   ```

   Open [http://localhost:8765](http://localhost:8765).

4. In **History**, select the RR and token-load runs and click **Compare selected**. Expand suite runs to select individual profiles if needed. Choose the same load (e.g. `30×1`), then compare **TTFA** (first audio) and **E2E** (full request duration), starting with **p50**. Open individual runs for pod distribution and per-request EPP scores. Check response counts and failures alongside latency, and read any comparison warnings.
