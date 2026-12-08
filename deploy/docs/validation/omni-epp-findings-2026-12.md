# Praxis and llm-d EPP observations

These observations were made on the OpenShift AI 3.5.4 validation setup;
they do not establish support or behavior for a fresh 3.6 deployment.

- The original TTS EPP parser did not extract a speech prompt for token
  estimation. An upstream `llm-d-router` v1.1.0 image accepted speech parsing
  and produced estimates in targeted tests. Red Hat support for that upstream
  image in this environment was not established.
- With the normal Praxis `response_header_mode: skip`, overlapping TTS
  requests were sent to separate replicas, but the sampled in-flight states
  remained zero. An experiment using `response_header_mode: send` showed
  non-zero estimates with overlapping requests, but produced an incorrect
  audio Content-Type and was rolled back. Scorer values were not captured,
  and the second replica was a temporary standalone pod. These observations
  do not prove correct load-aware scheduling or a durable two-replica
  KServe deployment.
- A synthetic exchange with the running EPP showed response headers returned
  as mutations without explicit append fields. The [Envoy ext_proc header
  semantics](https://github.com/envoyproxy/envoy/blob/main/api/envoy/config/core/v3/base.proto)
  and [Praxis llm-d mutation adapter](https://github.com/praxis-proxy/ai/blob/main/integrations/llmd/ext-proc/src/mutations.rs)
  suggest a possible explanation for duplicate headers. The deployed Praxis
  image's exact source commit was not established, so this is a hypothesis,
  not a confirmed root cause.
- The running Praxis binary rejected `mutation_rules` as unsupported. A
  production fix needs validation with successful and error responses,
  audio formats, multi-value headers and streaming lifetime. It was not
  applied during these checks.

The [EPP configuration draft](../../manifests/maas/rhoai-3.6/drafts/epp-token-load-config.yaml)
is a review-only fragment. Check the actual image, parser, metrics and token
producer compatibility before using it. The threshold is a candidate for
benchmarking, not a proven production value.
