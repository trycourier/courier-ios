#!/usr/bin/env python3
"""
LOCAL DEVELOPMENT ONLY. Mints Courier client JWTs for the example app.

The example app never holds your Courier API key. It asks this server for a JWT instead, the
same way a production app asks its own backend. The key stays in this process's environment.

    COURIER_API_KEY=<your key> python3 Scripts/dev_token_server.py

Then sign in from the example app. The app's default token URL points here.

This server mints a token for whatever user_id it is sent, with no authentication of the caller.
That is fine on your machine and wrong anywhere else. A real backend must authenticate the
request first and only mint a token for the user who is signed in to your app.

Options (environment variables):
    COURIER_API_KEY   required. A Courier API key from Settings > API Keys.
    COURIER_API_URL   optional. Defaults to https://api.courier.com. Set it to
                      https://api.eu.courier.com for an EU workspace.
    HOST              optional. Defaults to 127.0.0.1, reachable from the iOS simulator and the
                      Android emulator (as 10.0.2.2). Use 0.0.0.0 to reach it from a physical
                      device on your network, and only on a network you trust.
    PORT              optional. Defaults to 8080.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# The scopes the example app uses: inbox, preferences, brands, and push token sync.
SCOPES = (
    "write:user-tokens inbox:read:messages inbox:write:events "
    "read:preferences write:preferences read:brands"
)
EXPIRES_IN = "2 days"

API_KEY = os.environ.get("COURIER_API_KEY", "")
API_URL = os.environ.get("COURIER_API_URL", "https://api.courier.com").rstrip("/")
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8080"))


def issue_token(user_id: str) -> str:
    body = json.dumps({
        "scope": f"user_id:{user_id} {SCOPES}",
        "expires_in": EXPIRES_IN,
    }).encode()
    request = urllib.request.Request(
        f"{API_URL}/auth/issue-token",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)["token"]


class Handler(BaseHTTPRequestHandler):

    def do_POST(self):
        if self.path.rstrip("/") != "/token":
            return self.reply(404, {"error": "POST /token"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            user_id = json.loads(self.rfile.read(length) or b"{}").get("user_id", "")
        except (ValueError, AttributeError):
            return self.reply(400, {"error": "Send a JSON body: {\"user_id\": \"...\"}"})
        if not isinstance(user_id, str) or not user_id.strip():
            return self.reply(400, {"error": "user_id is required"})
        try:
            token = issue_token(user_id.strip())
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:500]
            return self.reply(502, {"error": f"Courier returned {error.code}", "detail": detail})
        except (urllib.error.URLError, KeyError, ValueError) as error:
            return self.reply(502, {"error": f"Could not issue a token: {error}"})
        self.reply(200, {"token": token})

    def reply(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        # Log the request line and status only, never the token.
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


def main():
    if not API_KEY:
        sys.exit("Set COURIER_API_KEY in this shell. The example app never sees it.")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"LOCAL DEVELOPMENT ONLY. Minting Courier tokens via {API_URL}")
    print(f"POST http://{HOST}:{PORT}/token  {{\"user_id\": \"...\"}}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
