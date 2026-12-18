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

It only answers JSON POSTs addressed to localhost, 127.0.0.1 or 10.0.2.2 (the Android
emulator's alias for this computer), so a web page you visit can't use it through DNS
rebinding or a simple cross-site form post.

Options (environment variables):
    COURIER_API_KEY   required. A Courier API key from Settings > API Keys.
    COURIER_API_URL   optional. Defaults to https://api.courier.com. Set it to
                      https://api.eu.courier.com for an EU workspace. It has to match the REST
                      URL the app signs in with; the server refuses a mismatch.
    HOST              optional. Defaults to 127.0.0.1, reachable from the iOS simulator and the
                      Android emulator (as 10.0.2.2). Use 0.0.0.0 to reach it from a physical
                      device on your network, and only on a network you trust.
    ALLOWED_HOSTS     optional. Extra host names or addresses, comma-separated, that requests
                      may be addressed to. Add this computer's address when HOST is 0.0.0.0.
    PORT              optional. Defaults to 8080.
"""

import json
import os
import re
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

# The user ID goes into the token's scope string, so anything that could end the user_id
# scope and start another (a space, for one) is refused.
USER_ID = re.compile(r"[A-Za-z0-9_.@+-]{1,256}")

API_KEY = os.environ.get("COURIER_API_KEY", "")
API_URL = os.environ.get("COURIER_API_URL", "https://api.courier.com").rstrip("/")
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8080"))
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "10.0.2.2"} | {
    h.strip().lower() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()
}


def host_allowed(header):
    """True when the Host header names an allowed host, with or without a port."""
    if not header:
        return False
    host = header.strip().lower()
    if host.startswith("["):  # [::1]:8080
        host = host[1:].split("]", 1)[0]
    elif host.count(":") == 1:
        host = host.split(":", 1)[0]
    return host in ALLOWED_HOSTS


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

    def do_GET(self):
        self.reply(405, {"error": "POST /token"})

    def do_POST(self):
        if not host_allowed(self.headers.get("Host")):
            return self.reply(403, {"error": "Requests must be addressed to localhost, "
                                             "127.0.0.1, 10.0.2.2 or ALLOWED_HOSTS"})
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if content_type != "application/json":
            return self.reply(415, {"error": "Send Content-Type: application/json"})
        if self.path.rstrip("/") != "/token":
            return self.reply(404, {"error": "POST /token"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            user_id = body.get("user_id")
            rest_url = body.get("rest_url")
        except (ValueError, AttributeError):
            return self.reply(400, {"error": "Send a JSON body: {\"user_id\": \"...\"}"})
        if not isinstance(user_id, str) or not USER_ID.fullmatch(user_id):
            return self.reply(400, {"error": "user_id is required and may only contain "
                                             "letters, digits and _ . @ + -"})
        # A token only works against the environment that issued it, so a mismatch would sign
        # in and then fail on every call. Say so now instead.
        if isinstance(rest_url, str) and rest_url.rstrip("/") != API_URL:
            return self.reply(409, {"error": f"This token server mints tokens for {API_URL}, "
                                             f"but the app uses {rest_url}. Restart it with "
                                             f"COURIER_API_URL={rest_url.rstrip('/')}."})
        try:
            token = issue_token(user_id)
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
    print(f"LOCAL DEVELOPMENT ONLY. Minting Courier tokens via {API_URL}", flush=True)
    print(f"POST http://{HOST}:{PORT}/token  {{\"user_id\": \"...\"}}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
