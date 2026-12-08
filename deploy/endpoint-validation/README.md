# Endpoint validation kit

This kit contains the eight request definitions, a small HTTPS test client
and [sanitized results](results/2026-12-07.json). The
[findings](../docs/validation/omni-endpoint-results-2026-12.md) distinguish
the six MaaS-path passes from the two multipart Praxis/EPP bypass passes.
The client does not install or modify cluster resources and does not issue
MaaS keys. It reads a key from `MAAS_API_KEY`, keeps response bodies in memory
and writes only status and response metadata when `--output` is supplied.
It does not include the gateway hostname in generated results. Review results
before sharing them: case IDs, model names, endpoint paths and request IDs are
still included.

The model names and preview header in `cases.json` reflect the test setup.
Adjust them in a local copy for your deployment. `client_path: null` means
the MaaS case is disabled in this client; it is not a claim that no route
exists. Image editing and transcription are disabled for normal MaaS checks
because the observed pre-processor rejected multipart. Use one case at a time:
models have separate MaaS subscriptions, and a key for one model does not
establish entitlement to another.

The bundled embeddings case checks for a 1,024-element vector; the bundled
rerank case checks for two results with document index 0 first. These
expectations are in `cases.json` and must be adjusted when changing the model
or test documents. They validate response shape and the selected ranking, not
overall model quality. These stricter checks have been tested locally, not
rerun against a cluster.

## List or run a MaaS-path case

```sh
python3 deploy/endpoint-validation/run.py --list
```

Start an authorized local port-forward to your namespace's Praxis ingress
Service. Obtain its CA through your normal approved process and set
`MAAS_API_KEY` in your environment without putting the value in shell history,
source control or result files. Set `PRAXIS_HOST` to the Service hostname
and `PRAXIS_LOCAL_PORT` to the local forwarded port. With the appropriate model
running:

For a deployment using the reference Service name, set `MODEL_NAMESPACE` and
run the following in a separate terminal:

```sh
oc -n "${MODEL_NAMESPACE}" port-forward service/voli-praxis-ingress-data-science-gateway-class 18768:443
```

The corresponding `PRAXIS_LOCAL_PORT` is `18768`; obtain the Service CA as
approved for the target cluster. The Service hostname must match its certificate.
For that reference Service, the following values can be used after setting
`MODEL_NAMESPACE`:

```sh
PRAXIS_HOST="voli-praxis-ingress-data-science-gateway-class.${MODEL_NAMESPACE}.svc"
PRAXIS_LOCAL_PORT=18768
```

```sh
python3 deploy/endpoint-validation/run.py --case speech \
  --base-url "https://${PRAXIS_HOST}" \
  --connect-host 127.0.0.1 --connect-port "${PRAXIS_LOCAL_PORT}" \
  --ca-file /tmp/praxis-service-ca.crt --output /tmp/speech-result.json
```

Use the Service hostname that matches its certificate. The output path must
not already exist. `--case` can be repeated or replaced with `--all`, but a
single run uses one key for every selected case; use a model-appropriate key
and avoid `--all` when the selected models use different subscriptions.
Requests use small synthetic prompts. `--timeout` defaults to 120 seconds.
HTTP 200 and a valid response shape do not prove model quality, correct
entitlement, load balancing or where a request was handled; correlate logs
and test denial separately.

## Internal multipart diagnostic without MaaS

Only use this mode for an authorized local `oc port-forward` to the
**model-specific internal post-MaaS Praxis router**. It sends no MaaS key and
does not test the ingress Gateway, authentication, entitlement or rate limits.
It requires an explicit loopback `--connect-host` and port and exactly one
case. Do not expose the router as a public unauthenticated service.

Set `ASR_ROUTER_PORT` and `IMAGE_EDIT_ROUTER_PORT` to the local ports of the
corresponding authorized port-forwards before using these examples.
For the names in the reference templates, start the appropriate forward in a
separate terminal after setting `MODEL_NAMESPACE`:

```sh
oc -n "${MODEL_NAMESPACE}" port-forward service/voli-asr-epp-router 18771:8080
```

```sh
oc -n "${MODEL_NAMESPACE}" port-forward service/voli-flux-edit-epp-router 18772:8080
```

The local ports are `18771` and `18772`, respectively; the corresponding
model must be running. Stop the local forwards after testing.

```sh
ASR_ROUTER_PORT=18771
IMAGE_EDIT_ROUTER_PORT=18772
```

```sh
python3 deploy/endpoint-validation/run.py --case transcriptions --bypass-maas \
  --base-url http://localhost --connect-host 127.0.0.1 \
  --connect-port "${ASR_ROUTER_PORT}" --audio /tmp/sample.wav

python3 deploy/endpoint-validation/run.py --case image-edits --bypass-maas \
  --base-url http://localhost --connect-host 127.0.0.1 \
  --connect-port "${IMAGE_EDIT_ROUTER_PORT}" --image /tmp/sample.png
```

Supply a small local WAV containing speech or a PNG, respectively. Fixtures
are limited to 4 MiB; responses to 16 MiB. The client checks file signatures
and response shape, not audio transcription quality or the visual result. It
does not download fixtures or save response bodies.
