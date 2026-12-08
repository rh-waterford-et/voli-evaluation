# Sanitized OpenShift AI 3.5 serving references

These are **review-only examples**, reconstructed from saved 3.5.4 validation
configuration. They are not a validated installer or proof of the desired
fresh 3.6 topology. Review every resource with the cluster owner; rendering
does not apply anything. The current cluster could not be rechecked when
these files were prepared, so they are not a fresh live export.

| Files | Purpose |
| --- | --- |
| `models/*.json` | Six model-specific `LLMInferenceService` references, including managed EPP, InferencePool and HTTPRoute configuration. The FLUX reference includes generation and edit routes. |
| `routers/*.json` | Model-specific post-MaaS Praxis policies, TLS bridge, Service and NetworkPolicies; TTS and FLUX edit have separate references. |
| `frontend.json`, `ingress.json` | Namespace-owned Praxis frontend, internal ingress Gateway and endpoint rewrites. |
| `maas-access.json` | A parameterized MaaS model reference, subscription and authorization policy **example**. The subscription and policy target a MaaS access namespace and can cause shared policy reconciliation. |
| `render.py` | Replaces explicit placeholders in one JSON file, writes a new file and never applies it. |

The TTS reference is reconstructed from saved workload, managed router,
preview-route, EPP and voice-route changes. It has not been verified as a
complete redeployment or against the latest live configuration. The ASR MaaS
access example was not deployed during testing. The rerank reference proposes
a 300m EPP CPU request: this was later set in the live 3.5.4 scheduler template
and the replacement became ready, but the reference itself has not been
redeployed or load-tested. Its suitability for another cluster is unverified.

Later 3.5.4 scheduler changes enabled the experimental header-profile handler
and file-based EPP configuration; those changes are **not included** in these
reference manifests and do not establish profile switching or load balancing.
Neither those settings nor these references have been verified on OpenShift AI
3.6. Older platform manifests are not a new-cluster installation or a
replacement for platform-owner review.

## Before using a reference

1. Establish the target OpenShift AI version, installed CRDs, GatewayClass,
   MaaS prerequisites, trust, image availability and approved storage. Cluster
   operator, MaaS and Gateway changes may affect other namespaces and need
   platform-owner coordination; these files do not install those prerequisites.
2. Provide an approved already-cached model on the chosen node and a read-only
   PVC. The examples disable model downloads and disable the storage
   initializer. Cache layout, node scheduling, images, GPU availability,
   OpenShift security context, TLS names and NetworkPolicies must be reviewed.
3. Configure and verify MaaS model access. In the observed environment the
   access objects lived in a shared MaaS namespace; do not create or alter
   them without the relevant authorization. Never put keys or passwords in
   a values file or commit rendered cluster-specific output.
4. Models default to **zero replicas**, but KServe may still start the EPP,
   router and other resources. Inspect server-side dry-run results, generated
   routes and network effects before applying anything. Start one cached model
   only when capacity and the owner's operating rules permit.

The references include explicit node selectors, `imagePullPolicy` settings,
dedicated network policies and a narrow HEAD pool-registration rule observed
in the test setup. They may not suit another cluster.

## Network and security checklist

Before applying the examples, review these requirements with the target
cluster owner. The reference policies alone do not prove connectivity or
isolation on another cluster.

- Confirm NetworkPolicy enforcement and review all policies selecting the
  involved pods; Kubernetes NetworkPolicies are additive. Verify the namespace
  and pod selectors against the target Gateway, Praxis, EPP and model labels.
- Permit only the intended ingress and egress for the target request path:
  Gateway to the authorized Praxis router, router to the model and EPP, and
  EPP to model metrics. Verify DNS, API-server access and any other required
  control-plane traffic against target policies. Review the actual ports in
  each rendered manifest rather than assuming every cluster uses the same ones.
- Check the EPP service and InferencePool references, TLS CA and service names,
  and test Praxis-to-EPP gRPC plus EPP-to-model metrics connectivity. Confirm
  the Gateway can reach the intended backend and that the pool selects the
  intended healthy model pods.
- The Praxis examples set `allow_private_endpoints` and
  `allow_private_upstreams` to permit private network addresses. These options
  weaken protections against reaching internal services if routing targets can
  be influenced. Review the threat model and use approved route restrictions,
  least-privilege network policies and access controls before enabling them;
  neither option supplies authentication or authorization by itself.

## Render a reference

Create a **local, uncommitted** JSON values file. All fields are placeholders
below; use the actual approved target values. Only the values required by the
chosen reference are needed. `MODEL_CACHE_SUBPATH` is relative to the PVC.

```json
{
  "NAMESPACE": "replace-namespace",
  "MODEL_NODE": "replace-model-node",
  "EPP_NODE": "replace-epp-node",
  "ROUTER_NODE": "replace-router-node",
  "FRONTEND_NODE": "replace-frontend-node",
  "INGRESS_NODE": "replace-ingress-node",
  "MODEL_CACHE_CLAIM": "replace-pvc",
  "MODEL_CACHE_SUBPATH": "replace/model/path",
  "MAAS_HOST": "replace-maas-host.example.invalid",
  "PRAXIS_IMAGE": "replace-approved-praxis-image",
  "MAAS_ACCESS_NAMESPACE": "replace-approved-maas-access-namespace",
  "MODEL_NAME": "replace-model-alias",
  "LLMISVC_NAME": "replace-llminferenceservice-name",
  "ENDPOINT_PATH": "/v1/completions",
  "SUBSCRIPTION_NAME": "replace-subscription-name",
  "MACHINE_OR_USER_ID": "replace-approved-identity"
}
```

From the repository root, render a single example to a new temporary file:

```sh
python3 deploy/manifests/maas/omni-3.5-reference/render.py \
  deploy/manifests/maas/omni-3.5-reference/models/completions.json \
  --values /tmp/voli-values.json --output /tmp/voli-completions.json
```

The command fails if a needed placeholder is missing and refuses to overwrite
the output. It does not validate Kubernetes admission, start a model or
establish that a route is safe. Render and review the matching model, router,
frontend, ingress and access resources together; do not bulk-apply this folder.
The [endpoint findings](../../../docs/validation/omni-endpoint-results-2026-12.md)
and [test instructions](../../../endpoint-validation/README.md) describe what
was and was not verified.
