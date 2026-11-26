import os
import smtplib
from typing import Optional
from email.message import EmailMessage
from app.core.crypto import decrypt_secret

def deliver_smtp_background(
    to_email: str,
    subject: str,
    body: str,
    host: str,
    port: int,
    user: str,
    password: str
) -> None:
    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)

def resolve_smtp_config(
    smtp_host: Optional[str] = None,
    smtp_port: int = 587,
    smtp_user: Optional[str] = None,
    smtp_pass: Optional[str] = None
) -> tuple[str, int, str, str]:
    host = smtp_host or os.getenv("SMTP_HOST", "")
    port = smtp_port or int(os.getenv("SMTP_PORT", "587"))
    user = smtp_user or os.getenv("SMTP_USER", "")
    raw_pass = decrypt_secret(smtp_pass) if smtp_pass else os.getenv("SMTP_PASS", "")
    return host, port, user, raw_pass or ""
