import base64
import importlib.util
import json
import os
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from cmail import EmailDeliveryError, OTP_SUBJECT, _signing_message, otp_body, send_otp, valid_otp_request

spec = importlib.util.spec_from_file_location("otp_mail_relay", Path(__file__).resolve().parent.parent / "api" / "otp-mail.py")
relay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(relay)


class EmailRelayTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.env = {
            "EMAIL_RELAY_PRIVATE_KEY": base64.b64encode(self.key.private_bytes_raw()).decode(),
            "EMAIL_RELAY_PUBLIC_KEY": base64.b64encode(self.key.public_key().public_bytes_raw()).decode(),
            "EMAIL_RELAY_URL": "https://example.com/api/otp-mail",
        }
        self.email = "candidate+test@example.com"
        self.code = "AB39CD"

    def signature(self, body, timestamp=None):
        timestamp = timestamp or str(int(time.time()))
        signature = base64.b64encode(self.key.sign(_signing_message(timestamp, body))).decode()
        return timestamp, signature

    def body(self, **extra):
        return json.dumps({"email": self.email, "code": self.code, **extra}, separators=(",", ":")).encode()

    def test_backend_sends_signed_request_and_relay_delivers_fixed_otp(self):
        with patch.dict(os.environ, self.env, clear=True), patch.object(relay, "send_mail") as smtp, patch("cmail.requests.post") as post:
            def pretend_https(url, **kwargs):
                self.assertEqual(url, self.env["EMAIL_RELAY_URL"])
                self.assertFalse(kwargs["allow_redirects"])
                headers = kwargs["headers"]
                status, result = relay.relay_request(kwargs["data"], headers["X-SacredMiles-Timestamp"], headers["X-SacredMiles-Signature"])
                response = Mock(status_code=status)
                response.json.return_value = result
                return response
            post.side_effect = pretend_https
            send_otp(self.email, self.code)
            smtp.assert_called_once_with(self.email, OTP_SUBJECT, otp_body(self.code))

    def test_payload_tampering_and_expired_signature_rejected(self):
        body = self.body()
        timestamp, signature = self.signature(body)
        with patch.dict(os.environ, self.env, clear=True), patch.object(relay, "send_mail") as smtp:
            self.assertEqual(relay.relay_request(self.body(code="ZZZZZZ"), timestamp, signature)[0], 401)
            timestamp, signature = self.signature(body, str(int(time.time()) - 61))
            self.assertEqual(relay.relay_request(body, timestamp, signature)[0], 401)
            timestamp, signature = self.signature(body, str(int(time.time()) + 61))
            self.assertEqual(relay.relay_request(body, timestamp, signature)[0], 401)
            self.assertEqual(relay.relay_request(body, None, None)[0], 401)
            smtp.assert_not_called()

    def test_reject_signed_arbitrary_message_and_invalid_mailbox(self):
        with patch.dict(os.environ, self.env, clear=True), patch.object(relay, "send_mail") as smtp:
            for body in [self.body(subject="unsolicited"), self.body(email="a@example.com,b@example.com"), self.body(code="invalid"), b"{}", b"\xff", self.body(email="foo@localhost")]:
                timestamp, signature = self.signature(body)
                self.assertEqual(relay.relay_request(body, timestamp, signature)[0], 400)
            smtp.assert_not_called()

    def test_smtp_failure_does_not_report_success(self):
        body = self.body()
        timestamp, signature = self.signature(body)
        with patch.dict(os.environ, self.env, clear=True), patch.object(relay, "send_mail", side_effect=EmailDeliveryError("internal details")):
            self.assertEqual(relay.relay_request(body, timestamp, signature), (502, {"ok": False}))
        with patch.dict(os.environ, self.env, clear=True), patch("cmail.requests.post", side_effect=requests.Timeout("internal details")):
            with self.assertRaisesRegex(EmailDeliveryError, "^Email could not be sent.$"):
                send_otp(self.email, self.code)

    def test_malformed_response_or_redirect_does_not_report_success(self):
        with patch.dict(os.environ, self.env, clear=True), patch("cmail.requests.post") as post:
            for status, payload in [(302, {"ok": True}), (200, {"ok": False})]:
                post.return_value = Mock(status_code=status)
                post.return_value.json.return_value = payload
                with self.assertRaises(EmailDeliveryError):
                    send_otp(self.email, self.code)

    def test_missing_public_key_or_partial_railway_config_fails_closed(self):
        body = self.body()
        timestamp, signature = self.signature(body)
        with patch.dict(os.environ, {}, clear=True), patch.object(relay, "send_mail") as smtp:
            self.assertEqual(relay.relay_request(body, timestamp, signature), (503, {"ok": False}))
            smtp.assert_not_called()
        with patch.dict(os.environ, {"EMAIL_RELAY_URL": self.env["EMAIL_RELAY_URL"]}, clear=True), patch("cmail.send_mail") as smtp:
            with self.assertRaises(EmailDeliveryError):
                send_otp(self.email, self.code)
            smtp.assert_not_called()

    def test_direct_smtp_mode_stays_available(self):
        with patch.dict(os.environ, {}, clear=True), patch("cmail.send_mail") as smtp:
            send_otp(self.email, self.code)
            smtp.assert_called_once_with(self.email, OTP_SUBJECT, otp_body(self.code))

    def test_validation_rejects_header_injection_and_multiple_recipients(self):
        self.assertTrue(valid_otp_request(self.email, self.code))
        for email in ("a@example.com\nBcc: b@example.com", "a@example.com,b@example.com", "name <a@example.com>", "a@-example.com", "a@localhost", ".a@example.com", "b..a@example.com"):
            self.assertFalse(valid_otp_request(email, self.code), email)

    def test_real_http_entrypoint(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), relay.handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            body = self.body()
            timestamp, signature = self.signature(body)
            with patch.dict(os.environ, self.env, clear=True), patch.object(relay, "send_mail") as smtp:
                url = f"http://127.0.0.1:{server.server_port}/api/otp-mail"
                response = requests.post(url, data=body, headers={"Content-Type": "application/json", "X-SacredMiles-Timestamp": timestamp, "X-SacredMiles-Signature": signature}, timeout=3)
                self.assertEqual((response.status_code, response.json()), (200, {"ok": True}))
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertEqual(requests.get(url, timeout=3).status_code, 405)
                self.assertEqual(requests.post(url, json={"email": self.email, "code": self.code}, timeout=3).status_code, 401)
                self.assertEqual(requests.post(url, data=b"A" * 1025, headers={"Content-Type": "application/json"}, timeout=3).status_code, 413)
                smtp.assert_called_once()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
