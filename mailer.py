import os, smtplib
from email.message import EmailMessage

def send_link(to, title, url):
    """Email a signing link. Returns False if SMTP is not set up or sending fails."""
    host = os.getenv("SMTP_HOST")
    if not host: return False
    try:
        m = EmailMessage()
        m["From"] = os.getenv("SMTP_FROM") or os.getenv("SMTP_USER")
        m["To"] = to
        m["Subject"] = "Signature requested: " + " ".join(title.split())
        m.set_content(f"Please review and sign: {url}\n\nThe link expires in 3 days.")
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as s:
            s.starttls(); s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"]); s.send_message(m)
        return True
    except Exception:
        return False
