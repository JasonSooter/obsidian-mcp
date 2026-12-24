"""Check a freshly started image through its real login and MCP endpoint.

Runs inside the container, with only the standard library:

    docker exec -i <container> python - < scripts/smoke_image.py

It writes a note, so point it only at a container with a throwaway vault.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import struct
import time
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

BASE = f"http://localhost:{os.environ.get('OBSIDIAN_MCP_PORT', '8780')}"
REDIRECT = "http://localhost:9999/callback"
session_id = None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


opener = urllib.request.build_opener(NoRedirect)


def check(ok, message):
    # Not `assert`: that disappears under PYTHONOPTIMIZE.
    if not ok:
        raise SystemExit(f"FAIL: {message}")
    print(f"ok: {message}")


def request(url, data=None, headers=None):
    """Return (status, headers, body) without raising or following redirects."""
    try:
        response = opener.open(
            urllib.request.Request(url, data, headers or {}), timeout=30
        )
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read().decode()


def wait_until_healthy(seconds=60):
    deadline = time.monotonic() + seconds
    while True:
        try:
            status, _, body = request(f"{BASE}/healthz")
            if status == 200:
                return
            problem = f"{status} {body}"
        except OSError as error:
            problem = error
        if time.monotonic() > deadline:
            raise SystemExit(f"FAIL: not healthy after {seconds}s: {problem}")
        time.sleep(1)


def totp(secret):
    key = base64.b32decode(secret)
    mac = hmac.new(key, struct.pack(">Q", int(time.time() // 30)), "sha1").digest()
    offset = mac[-1] & 0x0F
    number = struct.unpack(">I", mac[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{number % 1_000_000:06d}"


def log_in():
    """Register a client, pass the login page, and return an access token."""
    status, _, body = request(
        f"{BASE}/register",
        json.dumps(
            {
                "redirect_uris": [REDIRECT],
                "token_endpoint_auth_method": "none",
                "grant_types": ["authorization_code", "refresh_token"],
                "response_types": ["code"],
            }
        ).encode(),
        {"Content-Type": "application/json"},
    )
    check(status == 201, f"client registration succeeds (got {status})")
    client_id = json.loads(body)["client_id"]

    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    query = urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": REDIRECT,
            "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
            "code_challenge_method": "S256",
            "state": "smoke",
            "scope": "obsidian",
        }
    )
    status, headers, _ = request(f"{BASE}/authorize?{query}")
    login_url = urljoin(BASE, headers.get("Location") or "")
    check("/login?login_id=" in login_url, f"authorize leads to login (got {status})")

    password = os.environ["OBSIDIAN_MCP_LOGIN_PASSWORD"]
    code = totp(os.environ["OBSIDIAN_MCP_TOTP_SECRET"])
    form = urlencode({"password": "wrong-" + password, "totp": code}).encode()
    _, headers, _ = request(login_url, form)
    check(headers.get("Location") is None, "a wrong password is refused")

    form = urlencode({"password": password, "totp": code}).encode()
    status, headers, _ = request(login_url, form)
    granted = parse_qs(urlparse(headers.get("Location") or "").query).get("code")
    check(granted, f"password and TOTP log in (got {status})")

    form = urlencode(
        {
            "grant_type": "authorization_code",
            "code": granted[0],
            "redirect_uri": REDIRECT,
            "client_id": client_id,
            "code_verifier": verifier,
        }
    ).encode()
    status, _, body = request(f"{BASE}/token", form)
    check(status == 200, f"the code buys an access token (got {status})")
    return json.loads(body)["access_token"]


def post(message, token=None):
    """Send one JSON-RPC message; return (status, reply)."""
    global session_id
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-06-18",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    data = json.dumps({"jsonrpc": "2.0", **message}).encode()
    status, reply_headers, body = request(f"{BASE}/mcp", data, headers)
    session_id = reply_headers.get("Mcp-Session-Id") or session_id
    if status >= 400:
        return status, {}
    # The reply is plain JSON or a server-sent event stream.
    events = [
        line[5:]
        for line in body.splitlines()
        if line.startswith("data:") and line[5:].strip()
    ]
    text = events[-1] if events else body
    return status, json.loads(text) if text.strip() else {}


def main():
    wait_until_healthy()
    check(True, "healthy")
    status, _ = post({"id": 1, "method": "tools/list"})
    check(status == 401, f"a request without a token gets 401 (got {status})")

    token = log_in()
    status, reply = post(
        {
            "id": 2,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "ci-smoke", "version": "0"},
            },
        },
        token,
    )
    check("result" in reply, f"initialize succeeds (got {status})")
    post({"method": "notifications/initialized"}, token)

    def call(number, name, arguments):
        status, reply = post(
            {
                "id": number,
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            },
            token,
        )
        result = reply.get("result")
        # isError is optional in MCP; leaving it out means success.
        check(result is not None and not result.get("isError"), f"{name} succeeds (got {status})")
        return json.dumps(result)

    word = "smoke" + secrets.token_hex(4)
    call(3, "vault_write", {"path": "Smoke.md", "content": f"Hello {word}.\n"})
    check(word in call(4, "vault_read", {"path": "Smoke.md"}), "the note reads back")
    # Search shells out to ripgrep, which only the image provides.
    found = call(5, "search_simple", {"query": word})
    check("Smoke.md" in found, "search finds the note")


main()
