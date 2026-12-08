#!/usr/bin/env python3
"""Run endpoint checks through MaaS, or an explicitly selected local Praxis bypass."""
import argparse
import base64
import binascii
import datetime
import http.client
import json
import os
from pathlib import Path
import socket
import ssl
import sys
import time
import urllib.parse
import uuid

HERE = Path(__file__).resolve().parent
MAX_RESPONSE = 16 * 1024 * 1024
MAX_FIXTURE = 4 * 1024 * 1024

def load_config(path):
    data = json.loads(Path(path).read_text())
    if data.get("schema_version") != 1 or not isinstance(data.get("cases"), list):
        raise ValueError("unsupported case configuration")
    cases = data["cases"]
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("duplicate case ID")
    return cases

def fixture(path, kind):
    if not path:
        raise ValueError(f"{kind} fixture is required")
    data = Path(path).read_bytes()
    if len(data) > MAX_FIXTURE:
        raise ValueError("fixture exceeds 4 MiB")
    if kind == "audio" and not (data.startswith(b"RIFF") and data[8:12] == b"WAVE"):
        raise ValueError("audio fixture must be a WAV")
    if kind == "image" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("image fixture must be a PNG")
    return data

def build_body(case, args):
    form = case["format"]
    if form == "none":
        return None, None
    payload = dict(case.get("payload", {}))
    payload["model"] = case["model"]
    if form == "json":
        return json.dumps(payload).encode(), "application/json"
    if form not in ("audio-file", "image-file"):
        raise ValueError("unsupported request format")
    is_audio = form == "audio-file"
    data = fixture(args.audio if is_audio else args.image, "audio" if is_audio else "image")
    boundary = "voli-" + uuid.uuid4().hex
    parts = []
    for key, value in payload.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    name, filename, mime = ("file", "sample.wav", "audio/wav") if is_audio else ("image", "sample.png", "image/png")
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), "multipart/form-data; boundary=" + boundary

def check_response(case, content_type, body):
    media = content_type.split(";", 1)[0].strip().lower()
    kind = case["check"]
    if kind == "speech":
        return media in ("audio/wav", "audio/x-wav", "audio/wave") and body[:4] == b"RIFF" and body[8:12] == b"WAVE"
    if kind == "images" and media.startswith("image/"):
        return body.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"))
    if media != "application/json":
        return False
    try:
        obj = json.loads(body)
        if not isinstance(obj, dict):
            return False
        if kind == "completions":
            return bool(obj.get("choices")) and isinstance(obj["choices"][0].get("text"), str) and bool(obj["choices"][0]["text"].strip())
        if kind == "embeddings":
            data = obj.get("data")
            dimensions = case.get("expected", {}).get("embedding_dimensions")
            if not isinstance(data, list) or not data or not isinstance(data[0], dict) or type(dimensions) is not int or dimensions <= 0:
                return False
            embedding = data[0].get("embedding")
            return isinstance(embedding, list) and len(embedding) == dimensions and all(type(value) in (int, float) for value in embedding)
        if kind == "transcriptions":
            return isinstance(obj.get("text"), str) and bool(obj["text"].strip())
        if kind == "voices":
            return isinstance(obj.get("voices"), list)
        if kind == "rerank":
            results = obj.get("results")
            expected = case.get("expected", {})
            count, first_index = expected.get("result_count"), expected.get("first_result_index")
            return (type(count) is int and count > 0 and type(first_index) is int and first_index >= 0
                    and isinstance(results, list) and len(results) == count
                    and isinstance(results[0], dict) and type(results[0].get("index")) is int
                    and results[0]["index"] == first_index)
        if kind == "images":
            images = obj.get("data")
            if not isinstance(images, list) or not images or not isinstance(images[0], dict):
                return False
            data = base64.b64decode(images[0].get("b64_json", ""), validate=True)
            return data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"RIFF"))
    except (ValueError, KeyError, TypeError, IndexError, binascii.Error):
        return False
    return False

def run_case(case, args, base, context, token):
    result = {"id": case["id"], "endpoint": case["endpoint"], "model": case["model"]}
    path = case["endpoint"] if args.bypass_maas else case.get("client_path")
    if path is None:
        return {**result, "status": "blocked", "reason": "integrated client path not configured"}
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//") or "\r" in path or "\n" in path:
        return {**result, "status": "blocked", "reason": "invalid configured client path"}
    try:
        body, content_type = build_body(case, args)
    except (ValueError, OSError) as exc:
        return {**result, "status": "blocked", "reason": str(exc)}
    headers = {"Host": base.hostname, "Connection": "close", "x-request-id": "voli-" + uuid.uuid4().hex}
    if not args.bypass_maas:
        headers["Authorization"] = "Bearer " + token
    for name, value in case.get("headers", {}).items():
        if name.lower() in ("authorization", "host", "content-length"):
            return {**result, "status": "blocked", "reason": "reserved header in case configuration"}
        headers[name] = value
    if content_type:
        headers["Content-Type"] = content_type
    port = args.connect_port or base.port or 443
    host = args.connect_host or base.hostname
    conn = (http.client.HTTPConnection(host, port, timeout=args.timeout) if args.bypass_maas
            else http.client.HTTPSConnection(host, port, timeout=args.timeout, context=context))
    started = time.monotonic()
    try:
        if not args.bypass_maas:
            conn.sock = context.wrap_socket(socket.create_connection((host, port), timeout=args.timeout), server_hostname=base.hostname)
            conn.sock.settimeout(args.timeout)
        conn.request(case["method"], path, body=body, headers=headers)
        response = conn.getresponse()
        payload = response.read(MAX_RESPONSE + 1)
        elapsed = round(time.monotonic() - started, 3)
        response_type = response.getheader("Content-Type", "")
        result.update({"http_status": response.status, "content_type": response_type[:200], "response_bytes": len(payload), "duration_seconds": elapsed, "client_request_id": headers["x-request-id"]})
        if len(payload) > MAX_RESPONSE:
            return {**result, "status": "fail", "reason": "response exceeds 16 MiB limit"}
        if response.status != 200:
            return {**result, "status": "fail", "reason": "non-200 response; body withheld"}
        if not check_response(case, response_type, payload):
            return {**result, "status": "fail", "reason": "unexpected response type or shape; body withheld"}
        return {**result, "status": "pass"}
    except (OSError, ssl.SSLError, http.client.HTTPException, ValueError):
        return {**result, "status": "error", "reason": "connection or TLS failure; details withheld"}
    finally:
        conn.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(HERE / "cases.json"))
    parser.add_argument("--list", action="store_true", help="list cases without making requests")
    parser.add_argument("--case", action="append", help="case ID to run; repeat to run multiple")
    parser.add_argument("--all", action="store_true", help="run all configured cases; report others blocked")
    parser.add_argument("--bypass-maas", action="store_true", help="diagnostic: use a local HTTP port-forward to a model-specific Praxis router; no MaaS key")
    parser.add_argument("--base-url", help="HTTPS URL whose hostname matches the gateway certificate")
    parser.add_argument("--connect-host", help="TCP host to connect to, e.g. 127.0.0.1 for port-forward")
    parser.add_argument("--connect-port", type=int, help="TCP port to connect to")
    parser.add_argument("--ca-file", help="CA bundle for the HTTPS gateway")
    parser.add_argument("--audio", help="small local WAV fixture for transcription")
    parser.add_argument("--image", help="small local PNG fixture for image editing")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--output", help="create a new sanitized JSON result file; refuses overwrite")
    args = parser.parse_args()
    try:
        cases = load_config(args.config)
        if args.list:
            for case in cases:
                print(f'{case["id"]:20} {case["method"]:4} {case["endpoint"]:25} {"configured" if case.get("client_path") else "not configured"}')
            return 0
        if args.all == bool(args.case):
            parser.error("choose --all or one or more --case values")
        ids = set(args.case or [])
        if ids - {c["id"] for c in cases}:
            parser.error("unknown case ID")
        base = urllib.parse.urlsplit(args.base_url or "")
        if not base.hostname or base.path not in ("", "/") or base.query or base.fragment or base.username:
            parser.error("--base-url must be an origin without a path or credentials")
        if args.bypass_maas:
            if base.scheme != "http" or not args.connect_port or args.connect_host not in ("127.0.0.1", "::1"):
                parser.error("--bypass-maas requires an HTTP origin and an explicit loopback --connect-host and --connect-port")
            if args.all or len(args.case or []) != 1:
                parser.error("--bypass-maas requires exactly one --case for its model-specific router")
        elif base.scheme != "https":
            parser.error("--base-url must use HTTPS for MaaS tests")
        token = os.environ.get("MAAS_API_KEY", "")
        if not args.bypass_maas and not token:
            parser.error("set MAAS_API_KEY in the environment")
        context = None if args.bypass_maas else ssl.create_default_context(cafile=args.ca_file)
        if args.output and Path(args.output).exists():
            raise FileExistsError("result file already exists")
        selected = [c for c in cases if args.all or c["id"] in ids]
        results = [run_case(case, args, base, context, token) for case in selected]
        output = {"timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  "path": "internal Praxis bypass; no MaaS authentication" if args.bypass_maas else "MaaS gateway", "results": results}
        rendered = json.dumps(output, indent=2) + "\n"
        if args.output:
            with open(args.output, "x", encoding="utf-8") as file:
                file.write(rendered)
        print(rendered, end="")
        if any(r["status"] in ("fail", "error") for r in results):
            return 1
        return 2 if any(r["status"] == "blocked" for r in results) else 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"Cannot run checks: {type(exc).__name__}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
