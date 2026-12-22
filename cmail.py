import os
import smtplib
import ssl
from email.message import EmailMessage


class EmailDeliveryError(RuntimeError):
    pass


def send_mail(to, subject, body):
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
