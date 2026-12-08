# Administrator handover: KServe, MaaS and Praxis

> **Historical snapshot:** The status below is from 2 December. Subsequent
> 3.5.4 work tested KServe-managed pools/EPPs, Praxis and MaaS. See the
> [later endpoint findings](../validation/omni-endpoint-results-2026-12.md)
> and [serving references](../../manifests/maas/omni-3.5-reference/README.md).
> Those later results do not establish a fresh 3.6 installation.

Status as observed on 2 December 2026. This is a handover and review guide,
not an automated installation procedure. The model namespace, node names and
PVC paths are sanitized in public examples; obtain target values from the
cluster owner. Do not put credentials, private addresses or model data in Git.

## Safety and scope

The cluster is shared and other teams run demos. The deployment team must not
inspect or modify shared resources, disrupt other workloads, or delete anything
on the cluster. The platform owner should assess any shared changes and their
effects through the cluster's normal coordination process. The owner may run
the read-only checks below as appropriate; they do not authorize any change.
No model weights should be downloaded or copied without owner approval. Limit
image pulls and agree on bandwidth impact before installing components.

## Current state

- The owner supplied OpenShift **4.22.6** and OpenShift AI **3.5.4** operator
  output (`Succeeded`). The team authorized initial work on 3.5.4; the earlier
  fresh 3.6 request remains a target, not a result demonstrated on 3.5.4.
- In the model project, `LLMInferenceService/qwen3-tts-kserve` was created
  with **zero model replicas** and no explicit router. The 3.5.4 KServe
  controller created `Deployment/qwen3-tts-kserve-kserve`,
  `Service/qwen3-tts-kserve-kserve-workload-svc` and a self-signed TLS Secret.
  The workload condition was ready at zero replicas; overall `Ready=False`
  with `GatewayPreconditionNotMet`: the controller reports the Kuadrant
  `AuthPolicy` CRD is unavailable. No KServe-managed TTS pod has been run.
- The observed preset used an emptyDir called `model-cache`, which conflicted
  with an initial PVC volume of the same name. The manifest now uses
  `qwen-tts-model-weights`. The preset's HTTPS liveness probe was explicitly
  changed to HTTP to match this test model command. **HTTP on this model
  listener is a test configuration**, not a confirmed final security design.
  Inspect all generated settings and establish the backend TLS design before
  starting or exposing a model.
- The `qwen3-tts-kserve` resource is workload-only. It does **not** implement
  the target KServe-managed pool/EPP, standalone Praxis, MaaS access or
  end-to-end routing. The inline token-load scheduler fragment has not been
  deployed or runtime-validated.
- Existing team-provided caches and model deployments are separate from this
  resource. Ask the owner for the exact cache mapping, images, GPU availability
  and access permissions; do not assume a model is present on both workers.

## Target and unresolved decisions

The intended high-level order is `client → Envoy L7 ingress → standalone
Praxis → MaaS Gateway → model`, with Praxis policy and `llmd-ext-proc` and a
KServe-managed EPP and InferencePool. The [target plan](rhoai-3.6-target.md)
explains an unresolved compatibility issue: Praxis's documented endpoint
selector routes to the EPP-selected pod, whereas this order puts a separate
MaaS Gateway after Praxis. Confirm with the component owners how the selected
endpoint is safely carried through the Gateway, which component performs
authorization, and whether an alternative order is required. Do not configure
duplicate endpoint selection or trust a client-supplied destination header.

The intended EPP uses `inflight-load-producer` and `token-load-scorer`. The
[scheduler fragment](../../manifests/maas/rhoai-3.6/drafts/epp-token-load-config.yaml)
is **review only**, not a Kubernetes resource. The 3.5.4 EPP preset advertises
version 0.10.0; upstream describes TTS parsing as arriving after upstream
0.10.0. Determine whether the exact Red Hat image contains a backport and
whether the parser supplies meaningful token counts for the selected API.
Admission of the inline YAML is not proof of working token-load scoring.

## Platform owner actions

1. Review the existing installation and other teams' dependencies before
   changing any cluster-wide component. Check KServe, MaaS and Gateway
   configuration and conditions. The workload error specifically identifies
   a missing `AuthPolicy` API; discovery also showed no `cert-manager.io` API.
   A missing API is not proof that no operator package is installed.
2. Assess the supported OpenShift AI 3.5 prerequisites: cert-manager, Red Hat
   Connectivity Link and Leader Worker Set for distributed inference. Confirm
   MaaS prerequisites including its Gateway, policy services, TLS and database
   as appropriate to the selected configuration. These may add cluster-scoped
   APIs, controllers, workloads and image pulls and may affect shared routing;
   plan and coordinate their installation or reuse. Do not restart, replace or
   delete existing resources as part of this handover without separate
   authorization. See [Red Hat's component requirements](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/installing_and_uninstalling_openshift_ai_self-managed/installing-and-deploying-openshift-ai_install).
3. Confirm who owns the Gateway and which namespace may attach routes. Provide
   least-privilege model-namespace access to read InferencePools, create/manage
   MaaSModelRefs and, if delegated, test policies/subscriptions. Grant direct
   Gateway or InferencePool write access only if those resources will be
   manually managed; separately verify KServe's controller permissions.
4. Provide an approved Praxis image/build reference and configuration, and
   agree on TLS trust, API-key ownership, entitlement and accounting. Confirm
   the request path and intended EPP caller before deploying any routing.
5. Confirm the model PVC, subdirectory, worker, GPU and cached image, without
   changing other teams' resources. Plan how two independently cached workers
   will join the same pool. No model or image is bundled in this repository.

### Optional read-only checks for the owner

Choose the correct project name and inspect the existing service; do not
re-create it if it already exists:

```sh
MODEL_NAMESPACE='<model-namespace>'
oc get clusterversion version
oc get csv -n redhat-ods-operator
oc get datasciencecluster
oc get crd authpolicies.kuadrant.io certificates.cert-manager.io
oc -n "$MODEL_NAMESPACE" get llminferenceservice qwen3-tts-kserve -o yaml
oc -n "$MODEL_NAMESPACE" get deployment qwen3-tts-kserve-kserve
oc -n "$MODEL_NAMESPACE" get events --field-selector involvedObject.name=qwen3-tts-kserve
```

These commands are diagnostics, not a complete dependency audit. Do not print
Secret values, credentials or sensitive model data in reports.

## Files and redeployment

| File | Purpose and limit |
| --- | --- |
| [Qwen TTS 3.5 workload example](../../manifests/kserve/qwen-tts-3.5-workload-example.yaml) | Sanitized shape of the current zero-replica workload; replace every placeholder and review on the target. It is not a full MaaS deployment. |
| [Target plan and routing research](rhoai-3.6-target.md) | Desired architecture, unresolved ownership and EPP compatibility research. |
| [EPP token-load draft](../../manifests/maas/rhoai-3.6/drafts/epp-token-load-config.yaml) | Proposed inline scheduler fragment; not standalone deployable YAML. |
| [Wetlab MaaS deployment guide](maas-kserve-multimodal.md) | Previous 3.5 proof of concept; different Praxis/EPP topology and sanitized values. |
| [Wetlab functional results](../validation/maas-kserve-multimodal-2026-11.md) | Evidence for the previous tests, not validation of the current cluster. |
| [Multipart ASR findings](../validation/asr-multipart-findings.md) | Wetlab MaaS payload-processing failure; retest in the chosen version/path. |

Before creating anything on another cluster, adapt the namespace, PVC, model
subdirectory, image digest, GPU node, TLS, security, service and Gateway
settings. Use server-side dry run and review the **actual** controller-created
resources. Even zero model replicas can generate a scheduler, routing, Secret
or other resources. A successful dry run or `Ready=True` at zero replicas does
not prove model inference, endpoint selection or security.

The repository does not yet contain a complete, validated installer for the
new target architecture. The platform owner must supply and review platform,
Praxis, MaaS and image configurations, then validate the selected route. Test
valid, missing, invalid and revoked credentials and limits; TTS audio; ASR
multipart; two-replica selection; token-load metrics; streaming; and TLS.
Preserve results and limitations in the repository after validation.
