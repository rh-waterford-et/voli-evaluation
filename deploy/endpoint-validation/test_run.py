"""Offline checks for response validation, redaction and request handling."""
import http.server
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
import run as runner

HERE = Path(__file__).resolve().parent
RUN = HERE / "run.py"

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append((self.path, self.headers.get("Authorization"), b""))
        body = b'{"voices":["Vivian"]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.server.requests.append((self.path, self.headers.get("Authorization"), self.rfile.read(int(self.headers.get("Content-Length", 0)))))
        is_transcription = self.path == "/v1/audio/transcriptions"
        body = b'{"text":"synthetic transcript"}' if is_transcription else b"RIFF" + (4).to_bytes(4, "little") + b"WAVE"
        self.send_response(200)
        self.send_header("Content-Type", "application/json" if is_transcription else "audio/wav")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass

class RunnerTests(unittest.TestCase):
    def test_embedding_requires_expected_vector_dimensions(self):
        case = next(c for c in runner.load_config(HERE / "cases.json") if c["id"] == "embeddings")
        def response(vector):
            return json.dumps({"data": [{"embedding": vector}]}).encode()
        self.assertTrue(runner.check_response(case, "application/json", response([0.1] * 1024)))
        self.assertFalse(runner.check_response(case, "application/json", response([0.1] * 1023)))
        self.assertFalse(runner.check_response(case, "application/json", response([0.1] * 1023 + ["x"])))
        self.assertFalse(runner.check_response({"check": "embeddings"}, "application/json", response([0.1] * 1024)))

    def test_rerank_requires_expected_count_and_first_document(self):
        case = next(c for c in runner.load_config(HERE / "cases.json") if c["id"] == "rerank")
        def response(results):
            return json.dumps({"results": results}).encode()
        self.assertTrue(runner.check_response(case, "application/json", response([{"index": 0}, {"index": 1}])))
        self.assertFalse(runner.check_response(case, "application/json", response([{"index": 0}])))
        self.assertFalse(runner.check_response(case, "application/json", response([{"index": 1}, {"index": 0}])))
        self.assertFalse(runner.check_response(case, "application/json", response([{"index": True}, {"index": 1}])))
        self.assertFalse(runner.check_response({"check": "rerank"}, "application/json", response([{"index": 0}, {"index": 1}])))

    def test_list_does_not_require_credentials(self):
        run = subprocess.run([sys.executable, str(RUN), "--list"], text=True, capture_output=True)
        self.assertEqual(run.returncode, 0)
        self.assertIn("speech", run.stdout)
        self.assertIn("not configured", run.stdout)

    def test_unconfigured_case_is_blocked_without_request(self):
        env = dict(os.environ, MAAS_API_KEY="synthetic-test-key")
        run = subprocess.run([sys.executable, str(RUN), "--case", "transcriptions", "--base-url", "https://localhost"], text=True, capture_output=True, env=env)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stdout)["results"][0]["status"], "blocked")
        self.assertNotIn("synthetic-test-key", run.stdout + run.stderr)

    def test_tls_speech_and_redacted_results(self):
        with tempfile.TemporaryDirectory() as temp:
            cert = Path(temp) / "cert.pem"
            key = Path(temp) / "key.pem"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key), "-out", str(cert), "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            server.requests = []
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(cert, key)
            server.socket = context.wrap_socket(server.socket, server_side=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                result_file = Path(temp) / "result.json"
                env = dict(os.environ, MAAS_API_KEY="synthetic-test-key")
                cmd = [sys.executable, str(RUN), "--case", "speech", "--base-url", "https://localhost", "--connect-host", "127.0.0.1", "--connect-port", str(server.server_port), "--ca-file", str(cert), "--output", str(result_file)]
                run = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=15)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(json.loads(run.stdout)["results"][0]["status"], "pass")
                self.assertEqual(server.requests[0][0], "/v1/audio/speech")
                self.assertEqual(server.requests[0][1], "Bearer synthetic-test-key")
                self.assertNotIn("synthetic-test-key", run.stdout + result_file.read_text())
                self.assertNotIn("localhost", run.stdout + result_file.read_text())
                self.assertNotIn("gateway_host", json.loads(result_file.read_text()))
                again = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=15)
                self.assertEqual(again.returncode, 2)
                self.assertEqual(len(server.requests), 1)
                config = json.loads((HERE / "cases.json").read_text())
                next(c for c in config["cases"] if c["id"] == "transcriptions")["client_path"] = "/v1/audio/transcriptions"
                config_file = Path(temp) / "cases.json"
                config_file.write_text(json.dumps(config))
                audio = Path(temp) / "sample.wav"
                audio.write_bytes(b"RIFF" + (4).to_bytes(4, "little") + b"WAVE")
                cmd = [sys.executable, str(RUN), "--config", str(config_file), "--case", "transcriptions", "--base-url", "https://localhost", "--connect-host", "127.0.0.1", "--connect-port", str(server.server_port), "--ca-file", str(cert), "--audio", str(audio)]
                transcribe = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=15)
                self.assertEqual(transcribe.returncode, 0, transcribe.stderr)
                self.assertEqual(json.loads(transcribe.stdout)["results"][0]["status"], "pass")
                self.assertIn(b'name="file"; filename="sample.wav"', server.requests[1][2])
                self.assertIn(b"qwen3-asr-0.6b", server.requests[1][2])
                self.assertNotIn("synthetic transcript", transcribe.stdout)
                voice_cmd = [sys.executable, str(RUN), "--case", "voices", "--base-url", "https://localhost", "--connect-host", "127.0.0.1", "--connect-port", str(server.server_port), "--ca-file", str(cert)]
                voices = subprocess.run(voice_cmd, text=True, capture_output=True, env=env, timeout=15)
                self.assertEqual(voices.returncode, 0, voices.stderr)
                self.assertEqual(json.loads(voices.stdout)["results"][0]["status"], "pass")
                self.assertEqual(server.requests[2][0], "/v1/audio/voices")
                self.assertNotIn("Vivian", voices.stdout)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

    def test_praxis_bypass_uses_local_http_without_authorization(self):
        with tempfile.TemporaryDirectory() as temp:
            audio = Path(temp) / "sample.wav"
            audio.write_bytes(b"RIFF" + (4).to_bytes(4, "little") + b"WAVE")
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            server.requests = []
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                env = dict(os.environ, MAAS_API_KEY="synthetic-test-key")
                cmd = [sys.executable, str(RUN), "--case", "transcriptions", "--bypass-maas",
                       "--base-url", "http://localhost", "--connect-host", "127.0.0.1",
                       "--connect-port", str(server.server_port), "--audio", str(audio)]
                run = subprocess.run(cmd, text=True, capture_output=True, env=env, timeout=15)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(json.loads(run.stdout)["results"][0]["status"], "pass")
                self.assertEqual(server.requests[0][0], "/v1/audio/transcriptions")
                self.assertIsNone(server.requests[0][1])
                self.assertIn(b'name="file"; filename="sample.wav"', server.requests[0][2])
                self.assertNotIn("synthetic-test-key", run.stdout + run.stderr)
                unsafe = cmd.copy()
                unsafe[unsafe.index("127.0.0.1")] = "192.0.2.1"
                rejected = subprocess.run(unsafe, text=True, capture_output=True, env=env, timeout=15)
                self.assertEqual(rejected.returncode, 2)
                self.assertEqual(len(server.requests), 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

if __name__ == "__main__":
    unittest.main()
