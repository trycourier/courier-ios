#!/usr/bin/env python3
"""
Smoke check for dev_token_server.py. Runs it against a local mock of the Courier API with a
dummy key, so nothing reaches Courier. Exits non-zero if any check fails.

    python3 Scripts/dev_token_server_smoke.py
"""

import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DUMMY_KEY = "dummy-key-for-smoke-check"
SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dev_token_server.py")


class MockCourier(BaseHTTPRequestHandler):
    issued = []

    def do_POST(self):
        assert self.path == "/auth/issue-token", self.path
        assert self.headers["Authorization"] == f"Bearer {DUMMY_KEY}"
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        MockCourier.issued.append(body["scope"])
        data = json.dumps({"token": "mock-jwt"}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(port, body, host="localhost", content_type="application/json"):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"Host": f"{host}:{port}"}
    if content_type:
        headers["Content-Type"] = content_type
    conn.request("POST", "/token", body=json.dumps(body), headers=headers)
    response = conn.getresponse()
    return response.status, json.loads(response.read() or b"{}")


def main():
    mock = ThreadingHTTPServer(("127.0.0.1", 0), MockCourier)
    threading.Thread(target=mock.serve_forever, daemon=True).start()
    mock_url = f"http://127.0.0.1:{mock.server_address[1]}"

    port = free_port()
    env = dict(os.environ, COURIER_API_KEY=DUMMY_KEY, COURIER_API_URL=mock_url, PORT=str(port))
    server = subprocess.Popen([sys.executable, "-I", SERVER], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)

        checks = [
            ("good request", post(port, {"user_id": "user_1"}), 200),
            ("good request via 10.0.2.2", post(port, {"user_id": "a@b.co"}, host="10.0.2.2"), 200),
            ("matching rest_url", post(port, {"user_id": "u", "rest_url": mock_url + "/"}), 200),
            ("bad Host (DNS rebinding)", post(port, {"user_id": "u"}, host="evil.example"), 403),
            ("text/plain POST", post(port, {"user_id": "u"}, content_type="text/plain"), 415),
            ("no Content-Type", post(port, {"user_id": "u"}, content_type=None), 415),
            ("user_id with spaces", post(port, {"user_id": "u write:everything"}), 400),
            ("missing user_id", post(port, {}), 400),
            ("other region's rest_url",
             post(port, {"user_id": "u", "rest_url": "https://api.eu.courier.com"}), 409),
        ]
        failed = 0
        for name, (status, body), expected in checks:
            ok = status == expected
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {name}: {status} (expected {expected})"
                  + ("" if ok else f" {body}"))
        # Only the good requests reached Courier, each with exactly one user_id scope
        scopes_ok = len(MockCourier.issued) == 3 and all(
            s.count("user_id:") == 1 for s in MockCourier.issued)
        failed += not scopes_ok
        print(f"{'PASS' if scopes_ok else 'FAIL'}  only good requests reached Courier: "
              f"{len(MockCourier.issued)} token requests")
    finally:
        server.terminate()
        server.wait()
        mock.shutdown()

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
