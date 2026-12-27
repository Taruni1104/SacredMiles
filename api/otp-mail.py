"""Vercel HTTPS function: delivers only signed, fresh SacredMiles OTP messages.

The public verification key authorizes the Railway backend, not browsers.
Existing SMTP credentials remain on the Vercel project and are never returned.
"""

import base64
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from cmail import EmailDeliveryError, OTP_SUBJECT, _signing_message, otp_body, send_mail, valid_otp_request


MAX_BODY_BYTES = 1024
MAX_CLOCK_SKEW_SECONDS = 60


def relay_request(body, timestamp, signature):
    """Return only status and an unsensitive fixed JSON result."""
    if not isinstance(body, bytes) or len(body) > MAX_BODY_BYTES:
        return 413, {"ok": False}
    try:
        public_key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(os.environ.get("EMAIL_RELAY_PUBLIC_KEY", ""), validate=True)
        )
    except (ValueError, TypeError):
        return 503, {"ok": False}
    if not isinstance(timestamp, str) or not re.fullmatch(r"[0-9]{10}", timestamp):
        return 401, {"ok": False}
    if abs(int(time.time()) - int(timestamp)) > MAX_CLOCK_SKEW_SECONDS:
        return 401, {"ok": False}
    if not isinstance(signature, str) or len(signature) != 88:
        return 401, {"ok": False}
    try:
        public_key.verify(
            base64.b64decode(signature, validate=True),
            _signing_message(timestamp, body),
        )
    except (InvalidSignature, ValueError, TypeError):
        return 401, {"ok": False}
    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, ValueError):
        return 400, {"ok": False}
    if (
        not isinstance(payload, dict)
        or set(payload) != {"email", "code"}
        or not valid_otp_request(payload["email"], payload["code"])
    ):
        return 400, {"ok": False}
    try:
        send_mail(payload["email"], OTP_SUBJECT, otp_body(payload["code"]))
    except (EmailDeliveryError, ValueError):
        return 502, {"ok": False}
    return 200, {"ok": True}


class handler(BaseHTTPRequestHandler):
    """Vercel file-based Python runtime entrypoint."""

    def log_message(self, *args):
        # Never record signed headers, OTPs, recipients, SMTP details or request body.
        pass

    def _reply(self, status, payload):
        body = json.dumps(payload, separators=(",", ":")).encode("ascii")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._reply(405, {"ok": False})

    def do_POST(self):
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return self._reply(415, {"ok": False})
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._reply(400, {"ok": False})
        if not 0 < size <= MAX_BODY_BYTES:
            return self._reply(413 if size > MAX_BODY_BYTES else 400, {"ok": False})
        body = self.rfile.read(size)
        if len(body) != size:
            return self._reply(400, {"ok": False})
        status, payload = relay_request(
            body,
            self.headers.get("X-SacredMiles-Timestamp"),
            self.headers.get("X-SacredMiles-Signature"),
        )
        return self._reply(status, payload)
