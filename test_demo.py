import io, re, time
from reportlab.pdfgen import canvas
from app import create_app

def token(c):
    c.get("/")
    with c.session_transaction() as s: return s["csrf"]

def pdf():
    b = io.BytesIO(); k = canvas.Canvas(b); k.drawString(9, 9, "x"); k.save(); return (io.BytesIO(b.getvalue()), "a.pdf")

def test_limits_otp_and_mock_esign(tmp_path, monkeypatch, capsys):
    import os
    monkeypatch.setenv("DEMO_MODE", "1"); monkeypatch.setenv("TRIAL_DOC_LIMIT", "1")
    app = create_app(tmp_path, "k" * 32, dev=True, database_url=os.getenv("DATABASE_URL")); c = app.test_client()
    c.post("/", data=dict(csrf=token(c), email="a@x.com", password="p" * 12, org="O", action="register"))
    c.post("/upload", data={"csrf": token(c), "title": "T", "pdf": pdf()})
    blocked = c.post("/upload", data={"csrf": token(c), "title": "U", "pdf": pdf()}, follow_redirects=True)
    assert b"limit reached" in blocked.data
    sent = c.post("/doc/1", data=dict(csrf=token(c), people="B, b@x.com", mode="sequential"), follow_redirects=True)
    path = re.search(r"/s/[\w-]+", sent.get_data(as_text=True))[0]
    r = app.test_client(); r.post(path, data={"csrf": token(r)})
    assert b"DEMO OTP" in r.get("/sign").data
    code = re.search(r"DEMO OTP.*: (\d{6})", capsys.readouterr().out)[1]
    r.post("/sign", data=dict(csrf=token(r), otp=code))
    r.post("/sign", data=dict(csrf=token(r), kind="mock", typed="B", consent="1"))
    assert b"completed" in c.get("/doc/1").data
    c.post("/billing/demo", data={"csrf": token(c)})
    assert b"Plan: paid" in c.get("/").data
