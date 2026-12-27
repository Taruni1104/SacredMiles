"""Email transport. OTPs may be sent through a restricted, signed HTTPS relay."""

import base64
import json
import os
import re
import smtplib
import ssl
import time
from email.message import EmailMessage
from urllib.parse import urlparse

import requests


class EmailDeliveryError(RuntimeError):
    pass


OTP_SUBJECT = "SacredMiles verification code"


def otp_body(code):
    return (
        f"Your SacredMiles verification code is {code}. It expires in 5 minutes.\n"
        "Do not share this code with anyone."
    )


def valid_otp_request(email, code):
    """A single plain mailbox; never a display name, list, or header."""
    if not isinstance(email, str) or not isinstance(code, str):
        return False
    if not re.fullmatch(r"[A-Z0-9]{6}", code) or len(email) > 254:
        return False
    local, separator, domain = email.rpartition("@")
    if not separator or len(local) > 64 or local.startswith(".") or local.endswith(".") or ".." in local:
        return False
    if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+", local):
        return False
    labels = domain.split(".")
    return len(labels) >= 2 and all(
        re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
        for label in labels
    )


def relay_mode():
    # A partial relay configuration must not fall back to an unrelated SMTP account.
    return bool(os.getenv("EMAIL_RELAY_URL") or os.getenv("EMAIL_RELAY_PRIVATE_KEY"))


def _relay_config():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    url = os.getenv("EMAIL_RELAY_URL", "")
    try:
        parsed = urlparse(url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 443)
            or parsed.path != "/api/otp-mail"
            or parsed.query
            or parsed.fragment
            or parsed.params
        ):
            raise ValueError("invalid relay URL")
        seed = base64.b64decode(os.getenv("EMAIL_RELAY_PRIVATE_KEY", ""), validate=True)
        key = Ed25519PrivateKey.from_private_bytes(seed)
    except (TypeError, ValueError) as error:
        raise EmailDeliveryError("Email relay is not configured correctly.") from error
    return url, key


def validate_relay_configuration():
    _relay_config()


def _signing_message(timestamp, body):
    return b"sacredmiles-otp-v1\n" + timestamp.encode("ascii") + b"\n" + body


def send_otp(to, code):
    """Send only a verification message; the relay never accepts arbitrary mail."""
    if not valid_otp_request(to, code):
        raise EmailDeliveryError("Email address or verification code is invalid.")
    if not relay_mode():
        return send_mail(to, OTP_SUBJECT, otp_body(code))

    url, key = _relay_config()
    body = json.dumps({"email": to, "code": code}, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    timestamp = str(int(time.time()))
    signature = base64.b64encode(key.sign(_signing_message(timestamp, body))).decode("ascii")
    try:
        response = requests.post(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-SacredMiles-Timestamp": timestamp,
                "X-SacredMiles-Signature": signature,
            },
            timeout=(5, 25),
            allow_redirects=False,
        )
        if response.status_code != 200 or response.json() != {"ok": True}:
            raise EmailDeliveryError("Email could not be sent.")
    except (requests.RequestException, ValueError) as error:
        # Do not log the response body, mail address, OTP, or signature.
        raise EmailDeliveryError("Email could not be sent.") from error


def send_mail(to, subject, body):
    """Direct SMTP transport (used locally and by the Vercel OTP function)."""
    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM", username)
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except (TypeError, ValueError) as error:
        raise EmailDeliveryError("SMTP port is invalid.") from error
    use_ssl = os.getenv("SMTP_USE_SSL", "").lower() in ("1", "true", "yes")

    if not host or not username or not password or not sender:
        raise EmailDeliveryError("SMTP is not configured.")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = to
    message.set_content(body)

    try:
        context = ssl.create_default_context()
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, context=context, timeout=10) as server:
                server.login(username, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(username, password)
                server.send_message(message)
    except (smtplib.SMTPException, OSError, ssl.SSLError) as error:
        raise EmailDeliveryError("Email could not be sent.") from error
