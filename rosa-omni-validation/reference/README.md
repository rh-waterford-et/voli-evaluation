# Non-deployable reference files

These were moved outside `manifests/` because they are either non-Kubernetes configuration/inventory data or obsolete deployment baselines.

- `model-inventory.json`: cache inventory, not a Kubernetes resource.
- `qwen3-omni-int4-thinker-l40s.yaml`: raw one-stage INT4 validation configuration; the ConfigMap equivalent is in `manifests/serving/config/`.
- `qwen3-omni-single-l40s.yaml` and `qwen3-omni-thinker-l40s.yaml`: raw vLLM-Omni stage configs, not Kubernetes manifests. Their ConfigMap equivalents remain in `manifests/serving/config/`.
- `voxtral-realtime-v032-baseline.yaml`: obsolete, unsuccessful Deployment without the `soundfile` dependency. It declares the **same Kubernetes Deployment name** as the working manifest; never apply both.

The folder is historical reference only.
