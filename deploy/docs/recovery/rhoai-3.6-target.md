# RHOAI 3.6 multimodal deployment target

Status: **target design and scheduler draft, not deployed or validated**. The
call requested a fresh RHOAI 3.6 installation. On 2 December the team authorized
proceeding on the existing OpenShift 4.22.6 / RHOAI 3.5.4 cluster, with the
version difference tracked as a limitation. This is not a 3.6 validation.
Do not install a second operator or change the cluster-wide installation on
that basis.
Confirm the available 3.6 release, support status, channel and prerequisites
with the platform owner. The supplied release notes cover Early Access; they
do not establish that a GA 3.6 build or this complete integration is supported.

## Agreed direction and known boundaries

- Standalone Praxis AI Proxy, with Envoy as L7 passthrough ingress.
- MaaS Gateway and Praxis Policy Engine for the agreed governance integration.
- Praxis `llmd-ext-proc` integration for calls to llm-d EPP; avoid the
  `praxis-extproc`/Envoy external-processing path in this target.
- OpenShift AI-managed KServe `LLMInferenceService` managing the vLLM-Omni
  workloads and the intended EPP and InferencePool.
- An EPP profile using `inflight-load-producer` with `token-load-scorer`.

The confirmed target request order is **client → Envoy L7 ingress → standalone
Praxis → MaaS Gateway → model**. The intended Praxis `llmd-ext-proc` integration
consults the EPP. The exact policy sequence and the mechanism that carries the
EPP-selected endpoint through the MaaS Gateway remain to be confirmed. In
particular, do not assume the Gateway honors an endpoint selected by Praxis or
performs a second selection: validate the chosen integration and avoid duplicate
routing. Confirm which component enforces key validation, model entitlement and
quotas, and how the Praxis Policy Engine and MaaS policies interact.

```mermaid
flowchart LR
  client[Client] --> ingress[Envoy L7 ingress]
  ingress --> praxis[Standalone Praxis proxy]
  praxis -. llmd-ext-proc asks for endpoint .-> epp[llm-d EPP]
  epp -. selects from .-> pool[InferencePool]
  praxis --> maas[MaaS Gateway]
  maas --> model[vLLM-Omni model pods]
  controller[KServe controller] -. watches .-> service[LLMInferenceService]
  service -. manages .-> epp
  service -. manages .-> pool
  service -. manages .-> model
  engine[Praxis Policy Engine] -. policy integration to confirm .-> praxis
```

The arrows show the agreed high-level order, not a tested request trace or a
verified mechanism for propagating the EPP's chosen endpoint. The Praxis upstream
[examples](https://github.com/redhat-et/praxis-ai/blob/main/examples/README.md)
describe an `llmd-ext-proc` routing example, but the exact Praxis image,
version, policy integration and configuration for this deployment are not yet
confirmed. Check whether model discovery requires a KServe-managed HTTPRoute,
which Gateway owns it, and whether that route is in the request path; avoid
duplicate endpoint selection or changing shared TLS configuration.

## Routing compatibility research — 2 December 2026

**Conclusion: the agreed order is plausible as proxy chaining, but Praxis-owned
EPP selection followed by a separate MaaS Gateway is not established by the
references reviewed.** Do not represent the entire architecture as validated.

The upstream [Praxis EPP example](https://github.com/redhat-et/praxis-ai/blob/main/examples/configs/llmd-ext-proc-routing.yaml)
uses a generic Praxis `ext_proc` filter, then `endpoint_selector`. The example
says the selector consumes and strips the trusted
`x-gateway-destination-endpoint` header and routes to the selected backend.
Consequently, when the EPP selects a model pod and this selector is used in
Praxis, Praxis forwards to that pod; the example does not show the request
passing through a separate MaaS Gateway afterwards. This is an inference from
the example, not proof that all configurations or the planned
`llmd-ext-proc` build behave identically. Confirm the exact image and config.

The [EPP protocol](https://github.com/kubernetes-sigs/gateway-api-inference-extension/blob/main/docs/proposals/004-endpoint-picker-protocol/README.md)
supports communicating the chosen endpoint to the proxy as a header and/or
dynamic metadata. It does not by itself establish that an independently
configured downstream MaaS Gateway accepts and enforces a selection made by
Praxis. Crossing proxy boundaries introduces a trust question: a client must
not be able to forge an endpoint or identity and bypass model authorization.

**Possible paths to evaluate, not approved alternatives:**

1. Keep `client → Envoy → Praxis → MaaS Gateway → model`, with Praxis as a
   forwarding proxy and the MaaS Gateway consulting the EPP. This resembles
   the historical Wetlab TTS test; it does not demonstrate the meeting's
   requirement that standalone Praxis own the EPP interaction. It would also
   need revalidation on 3.6.
2. Try `client → Envoy → MaaS Gateway → Praxis → selected model`, with Praxis
   consulting the EPP and using its endpoint selector. Confirm whether MaaS
   model discovery, route ownership, authentication, entitlement and usage
   accounting can be configured for this order, without a second EPP pick or
   bypassing policies. No source reviewed establishes that it works on 3.6.
3. If the owner provides a supported authenticated handoff through the MaaS
   Gateway, test the agreed order with Praxis EPP selection and that exact
   mechanism. Do not trust an ordinary client-supplied endpoint header.

An EnMaaS/Praxis-managed governance path with Praxis selecting the pod directly
is another architecture, but it does not demonstrate use of a separate RHOAI
MaaS Gateway in the request path. Red Hat's [EnMaaS overview](https://www.redhat.com/en/blog/EnMaaS-Red-Hat-pilot-for-open-source-inference)
describes Praxis as its gateway; it does not prove equivalence to the chosen
RHOAI MaaS deployment or its API-key and quota features.

**Decision/test required:** ask the Praxis and MaaS owners for a 3.6 reference
configuration and identify the single component responsible for selecting the
pod. In an isolated test, correlate Praxis EPP decision, downstream Gateway
logs and model-pod receipt with one request ID; deliberately test denied keys,
forged endpoint/identity headers, an unavailable picker and streaming lifecycle.
Confirm a denied request never reaches a model, and verify that the picker
receives response/completion events needed for in-flight token accounting.
Use the existing caches and do not alter the shared Gateway for this experiment.

## Scheduler draft

The [review-only EPP configuration](../../manifests/maas/rhoai-3.6/drafts/epp-token-load-config.yaml)
replaces the historical queue and KV-cache scorers with the requested producer
and scorer. It is an `EndpointPickerConfig` **fragment**, not a Kubernetes
resource or complete `LLMInferenceService`; do not run `oc apply` on it. Its
API version, plugin names, defaults and required dependencies must be verified
against the exact 3.6-provided EPP image. Embed a verified version in
`spec.router.scheduler.config.inline` in the future workload manifest.

The old Wetlab TTS configuration used `passthrough-parser`. That helped the
audio endpoint pass through, but does not establish that the EPP receives the
tokens needed for meaningful token-load scoring. Determine which parser and
token producer support the chosen TTS/ASR request and exact EPP version;
verify the request lifecycle, token estimates, release timing and endpoint
scores under overlapping requests. Do not assume audio duration is token load,
or that a running EPP means the score is useful. Any tokenizer dependency or
image pull must follow the cluster owner's approved model and bandwidth policy.
In the current 3.5.4 environment, the inspected Red Hat scheduler preset
advertised version `0.10.0`. Upstream [omni-serving guidance](https://llm-d.ai/docs/dev/well-lit-paths/foundations/serve-omni-models)
states that `/v1/audio/speech` parsing landed after upstream v0.10.0. This is a
specific compatibility risk for the requested token-load profile; it does not
prove the Red Hat build lacks a backport. Verify the pinned image and actual
TTS token estimation before using it. Do not silently substitute another scorer.
See the [evaluation plan](../../../docs/evaluation_plan.md) for controlled
comparisons, and the upstream [in-flight producer](https://github.com/llm-d/llm-d-router/blob/v0.10.0/pkg/epp/framework/plugins/requestcontrol/dataproducer/inflightload/README.md)
and [token-load scorer](https://github.com/llm-d/llm-d-router/blob/v0.10.0/pkg/epp/framework/plugins/scheduling/scorer/tokenload/README.md)
documentation for examples; those upstream versions are not proof of the
components shipped in 3.6.

## Before deployment

1. Owner confirms KServe, MaaS, Gateway, dependencies, database if required,
   permissions and support status on 3.5.4. Separately arrange a fresh 3.6
   environment when needed; do not treat 3.5.4 results as 3.6 verification.
2. Confirm the Praxis/Envoy/MaaS wiring, policy enforcement and how the EPP
   selection reaches the model through the MaaS Gateway; obtain the approved
   Praxis image and configuration. Establish TLS trust and route ownership.
3. Inventory the actual GPU workers, cached vLLM-Omni image, model paths and
   two per-worker PVCs. The existing cache is reported validated on the current
   cluster; a fresh environment must be checked independently. Do not assume
   model or image caches follow an installation to another environment.
4. Adapt and review an `LLMInferenceService` for those assets, pool selector,
   route and verified EPP profile. Validate per-worker cache placement and that
   the pool selects both intended replicas; do not assume one PVC spans nodes.
5. Test direct model, Praxis-to-EPP selection and the complete governed request
   path independently. Record request IDs and selected pods; test valid,
   missing, invalid and revoked credentials and quotas, plus overlapping
   requests that show meaningful token-load scores and selection.
6. Retest TTS audio and ASR multipart through the agreed path. The historical
   [ASR failure](../validation/asr-multipart-findings.md) belongs to Wetlab 3.5.4;
   it does not prove how a different 3.6 build or path will behave.

The [3.5 Wetlab guide](maas-kserve-multimodal.md) and its manifests preserve the
previous test configuration and evidence; they do not implement this target.
No changes to a live cluster are implied by this plan.

## References

- [RHOAI 3.6 Early Access release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/3.6_early_access_release_notes/release-notes-3-6-ea_release-notes-3-6-ea)
- [RHOAI supported configurations](https://access.redhat.com/kb/rhoai-supported-configs)
- [Praxis configuration examples](https://github.com/redhat-et/praxis-ai/blob/main/examples/README.md)
