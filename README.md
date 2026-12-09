# Multimodal Baseline Evaluation (3.7)

## Objective

Deliver a 3.7 reference deployment for end-to-end multimodal baseline
support. This includes RR baseline routing, Load Aware EPP, GW Praxis,
and Istio passthrough with Auth and BBR, with metering as a stretch
goal.

## Serving stack and validation

These diagrams describe the **tested OpenShift AI 3.5.4 setup**, not a
completed 3.7 reference deployment. The governed endpoint tests used a local
port-forward to the namespace ingress and a preview header to select the
Praxis-to-EPP path. The examples below contain no cluster addresses or keys.

### Component overview

The request flows through the centre; dotted lines show selection and
management relationships. The response returns along the request path.

![Overview of the client request path, endpoint selection and KServe control plane](deploy/docs/images/architecture-overview.png)

### A request from start to finish

![Sequence of a successful MaaS-governed inference request](deploy/docs/images/seq-diagram.png)

The diagram shows the successful path: if MaaS denies access, it rejects the
request instead of forwarding it. The EPP selects a pod; it does not run
inference or carry the model response. Praxis forwards the request to the
selected pod.

### What KServe manages

![KServe control plane and the serving resources it reconciles](deploy/docs/images/KServe-overview.png)

KServe is a control-plane component, not a hop in each inference request. The
`LLMInferenceService` declares the serving configuration; KServe reconciles
the corresponding resources. The EPP ConfigMap is managed separately and is
referenced by the scheduler template.

### Evidence and limitations

Six endpoint checks passed through the MaaS-governed path. Audio transcription
and image editing passed through an **internal Praxis/EPP bypass**, while their
multipart requests were rejected by the tested MaaS preprocessing path. The
checks do not establish production ingress, multi-replica load balancing, or
that the same setup works on OpenShift AI 3.6 or 3.7.

- [Endpoint results and limitations](deploy/docs/validation/omni-endpoint-results-2026-12.md)
- [Sanitized test records](deploy/endpoint-validation/results/2026-12-07.json)
- [Endpoint validation kit](deploy/endpoint-validation/README.md)
- [EPP and routing findings](deploy/docs/validation/omni-epp-findings-2026-12.md)
- [3.5.4 deployment and EPP references](deploy/manifests/maas/omni-3.5-reference/README.md)
- [OpenShift AI 3.6 target plan](deploy/docs/recovery/rhoai-3.6-target.md)

## Evaluation documents

- [Evaluation outcomes and 3.7 readiness gaps](docs/evaluation_outcomes.md): validated results, limitations and remaining evidence.

- [Test matrix](docs/test_matrix.md): workloads, gateways, profiles, loads and run naming.
- [Evaluation plan](docs/evaluation_plan.md): preparation, execution, routing evidence and result interpretation.
- [Deployment references](deploy/README.md): sanitized KServe, MaaS and Praxis
  examples, redeployment guidance and functional test evidence.

## Context

This epic is based on the referenced RHAISTRAT tickets and supporting
strategy documents. It focuses on making multimodal AI workloads work
as a coherent platform across voice, vision, audio, and omni-modality.
The linked work also notes that Praxis Auth and BBR are pending for the
3.7 deliverable.

Relevant links:

- [RHAISTRAT-2446][rhaistrat-2446]: Platform Multimodal Experience
- [RHAISTRAT-2999][rhaistrat-2999]: llm-d + Praxis passthrough
  with RR + Load Aware EPP

Reference documents:

- [Omni Modality North Star][omni-modality]
- [Modality Inference Feature Strategy][modality-strategy]

## Scope

### Included

- End-to-end baseline for:
  - Voice in → text out
  - Multimodal in → text out
  - Multimodal in → multimodal out
- End-to-end passthrough for llm-d
- Load-aware routing and minimal metrics support
- A spike for batch async support, focused on audio/image/video
  multimodal input and output
- Baseline performance work for 3.7 EA and follow-up work for 3.7 GA
  based on bottlenecks
- Multimodal reference deployment for MaaS

### Not included

- Full-blown flow control
- Full productization beyond the stated 3.7 deliverable
- Work outside the referenced multimodal and llm-d baseline effort

## Success criteria

- Multimodal reference deployment is available
- Load-aware routing works with minimal EPP metrics
- End-to-end passthrough is delivered for llm-d
- Batch async spike is explored for multimodal and large audio
  transcription
- Baseline performance is established for 3.7 EA
- Bottlenecks are identified for 3.7 GA follow-up work
- Best practices documentation or article is produced

## Risks and dependencies

- Praxis Auth and BBR are pending for the 3.7 deliverable
- Stretch metering work may depend on additional time or scope
- Baseline performance findings from 3.7 EA may require further work
  before 3.7 GA
- Progress depends on the referenced RHAISTRAT tickets and supporting
  strategy documents

## Other information

- RFE reference: [RHAIRFE-3817][rhairfe-3817]
- MaaS multimodal support reference: [RHAISTRAT-2891][rhaistrat-2891]

[rhaistrat-2446]: https://redhat.atlassian.net/browse/RHAISTRAT-2446
[rhaistrat-2999]: https://redhat.atlassian.net/browse/RHAISTRAT-2999
[omni-modality]: https://docs.google.com/document/d/1jAYrchZzza6I6nioLegMqGFDQUYW4_X-lGFRtDrIV18/edit?tab=t.15m0153auojc
[modality-strategy]: https://docs.google.com/document/d/17ZJSu4o1UxSvcNVEFvYzt4YMXwBHef8BE3O64KQ6EfI/edit?tab=t.8taasm6035rx#heading=h.t8a1hn56953j
[rhairfe-3817]: https://redhat.atlassian.net/browse/RHAIRFE-3817
[rhaistrat-2891]: https://redhat.atlassian.net/browse/RHAISTRAT-2891
