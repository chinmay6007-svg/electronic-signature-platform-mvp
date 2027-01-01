import io, re
from reportlab.pdfgen import canvas
from app import create_app

def pdf():
    b = io.BytesIO(); c = canvas.Canvas(b); c.drawString(50, 700, "Agreement"); c.save(); return b.getvalue()
def post(c, url, **data):
    c.get("/")
    with c.session_transaction() as s: data["csrf"] = s["csrf"]
    return c.post(url, data=data, follow_redirects=True)
def owner(app, email="o@x.com"):
    c = app.test_client(); post(c, "/", action="register", email=email, password="long-password-1")
    return c
def links(r): return re.findall(r"/s/([\w-]+)", r.text)
def start(tmp_path, mode):
    app = create_app(tmp_path, "k", dev=True); o = owner(app)
    post(o, "/upload", title="NDA", pdf=(io.BytesIO(pdf()), "a.pdf"))
    return app, o, links(post(o, "/doc/1", people="A, a@x.com\nB, b@x.com", mode=mode))
def sign(app, token):
    c = app.test_client(); post(c, f"/s/{token}")
    post(c, "/sign", kind="typed", typed="Signer", consent="1"); return c

def test_sequential(tmp_path):
    app, o, t = start(tmp_path, "sequential"); assert len(t) == 1
    sign(app, t[0]); assert app.test_client().get(f"/s/{t[0]}").status_code == 404
    sign(app, links(post(o, "/doc/1", rid="2"))[0])
    assert o.get("/file/1/certificate").status_code == 200 and "Audit chain: intact" in o.get("/doc/1").text

def test_parallel(tmp_path):
    app, o, t = start(tmp_path, "parallel"); assert len(t) == 2
    for token in reversed(t): sign(app, token)
    assert o.get("/file/1/signed").data.startswith(b"%PDF")

def test_isolation_and_bad_upload(tmp_path):
    app, o, _ = start(tmp_path, "parallel"); other = owner(app, "z@x.com")
    assert other.get("/doc/1").status_code == 404 and other.get("/file/1/original").status_code == 404
    assert "Not a readable" in post(o, "/upload", title="bad", pdf=(io.BytesIO(b"hello"), "a.pdf")).text
    assert o.post("/logout").status_code == 400

def test_roles_and_admin(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_IDS", "1")
    app, o, _ = start(tmp_path, "parallel")
    post(o, "/org", action="add", email="v@x.com", password="long-password-2", role="viewer")
    v = app.test_client(); post(v, "/", action="login", email="v@x.com", password="long-password-2")
    assert v.get("/doc/1").status_code == 200 and v.get("/admin").status_code == 403
    assert post(v, "/doc/1", action="cancel").status_code == 403
    assert post(v, "/org", action="rename", name="x").status_code == 403
    assert o.get("/admin").status_code == 200
    post(o, "/org", action="remove", uid="2"); assert v.get("/doc/1").status_code == 403

def test_template_cancel_expiry(tmp_path, monkeypatch):
    app, o, t = start(tmp_path, "sequential")
    r = post(o, "/template", template="nda", recipient="A", organization="B", date="2027-01-01", title="T", reference="R1")
    assert "template_populated" in r.text
    import time; later = time.time() + 86400 * 4
    monkeypatch.setattr(time, "time", lambda: later)
    post(o, "/", action="login", email="o@x.com", password="long-password-1")
    assert "expired" in o.get("/doc/1").text and app.test_client().get(f"/s/{t[0]}").status_code == 404
    post(o, "/doc/1", action="cancel"); assert "cancelled" in o.get("/doc/1").text

def test_decline_partial_drawn(tmp_path):
    import base64
    from PIL import Image
    app, o, t = start(tmp_path, "parallel")
    b = io.BytesIO(); Image.new("RGBA", (30, 10), "black").save(b, "PNG")
    a = app.test_client(); post(a, f"/s/{t[0]}")
    post(a, "/sign", kind="drawn", drawn="data:image/png;base64," + base64.b64encode(b.getvalue()).decode(), consent="1")
    assert "partially_signed" in o.get("/doc/1").text
    c = app.test_client(); post(c, f"/s/{t[1]}"); post(c, "/sign", action="decline")
    assert "declined" in o.get("/doc/1").text

def test_api(tmp_path):
    app = create_app(tmp_path, "k", dev=True); o = owner(app); c = app.test_client()
    key = re.search(r"sk_[\w-]+", post(o, "/keys").text)[0]; h = {"Authorization": f"Bearer {key}"}
    assert c.get("/api/v1/documents").status_code == 401
    r = c.post("/api/v1/documents", headers=h, data={"title": "A", "pdf": (io.BytesIO(pdf()), "a.pdf")})
    assert r.status_code == 201
    body = {"recipients": [{"name": "A", "email": "a@x.com"}]}
    assert c.post("/api/v1/documents/1/send", headers=h, json=body).json["data"]["signing_links"]
    assert c.post("/api/v1/documents/1/send", headers=h, json=body).status_code == 409
    assert c.get("/api/v1/documents/1", headers=h).json["data"]["status"] == "pending"
    other = owner(app, "z@x.com"); k2 = re.search(r"sk_[\w-]+", post(other, "/keys").text)[0]
    assert c.get("/api/v1/documents/1", headers={"Authorization": f"Bearer {k2}"}).status_code == 404
    assert c.post("/api/v1/documents/1/cancel", headers=h).status_code == 200
    post(o, "/keys", revoke="1"); assert c.get("/api/v1/documents", headers=h).status_code == 401

def test_rate_limit(tmp_path):
    c = create_app(tmp_path, "k", dev=True).test_client()
    assert [c.get("/api/v1/documents").status_code for _ in range(61)][-1] == 429

def form_pdf():
    b = io.BytesIO(); c = canvas.Canvas(b)
    c.drawString(50, 760, "Fillable agreement"); c.drawString(50, 705, "Name"); c.acroForm.textfield(name="name", x=120, y=695, width=200)
    c.drawString(50, 665, "Agreed"); c.acroForm.checkbox(name="agreed", x=120, y=660); c.save(); return b.getvalue()

def test_form_fill(tmp_path):
    from pypdf import PdfReader
    app = create_app(tmp_path, "k", dev=True); o = owner(app)
    post(o, "/upload", title="Form", pdf=(io.BytesIO(form_pdf()), "f.pdf"))
    post(o, "/doc/1/fill", **{"f:name": "Asha", "f:agreed": "on"})
    f = PdfReader(io.BytesIO(o.get("/file/1/original").data)).get_fields()
    assert f["name"]["/V"] == "Asha" and f["agreed"]["/V"] != "/Off"

def test_audit_truncation(tmp_path):
    app, o, _ = start(tmp_path, "parallel")
    import os
    from sqlalchemy import create_engine, text
    with create_engine(os.getenv("DATABASE_URL") or f"sqlite:///{tmp_path / 'db.sqlite'}").begin() as c: c.execute(text("delete from audit where id=(select max(id) from audit)"))
    assert "BROKEN" in o.get("/doc/1").text

def test_placement(tmp_path):
    from pypdf import PdfReader
    app, o, t = start(tmp_path, "parallel")
    post(o, "/doc/1/place", rid="1", page="1", x="60", y="80", w="180", h="50")
    assert "does not fit" in post(o, "/doc/1/place", rid="2", page="1", x="900", y="80", w="180", h="50").text
    for token in t: sign(app, token)
    pages = PdfReader(io.BytesIO(o.get("/file/1/signed").data)).pages
    assert len(pages) == 2 and "Signer" in pages[0].extract_text()

def test_production_config(tmp_path, monkeypatch):
    import os, pytest
    with pytest.raises(RuntimeError): create_app(tmp_path, "short", dev=False)
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://sign.example.com"); monkeypatch.setenv("DATA_KEY", "A" * 43 + "=")
    monkeypatch.setenv("R2_ACCOUNT_ID", "test"); monkeypatch.setenv("R2_ACCESS_KEY_ID", "test"); monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test"); monkeypatch.setenv("R2_BUCKET", "test")
    import fakeredis
    c = create_app(tmp_path, "k" * 32, dev=False, redis_client=fakeredis.FakeStrictRedis(), database_url=os.getenv("DATABASE_URL") or f"sqlite:///{tmp_path}/p.db").test_client()
    assert c.get("/health", base_url="https://evil.test").status_code == 400
    r = c.get("/health", base_url="https://sign.example.com")
    assert r.status_code == 200 and r.headers["X-Frame-Options"] == "DENY"

def test_encrypted_storage(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_KEY", "A" * 43 + "=")
    app, o, t = start(tmp_path, "parallel")
    for token in t: sign(app, token)
    stored = list(tmp_path.glob("*.pdf*"))
    assert len(stored) == 3 and all(f.read_bytes().startswith(b"ENC1") for f in stored)
    assert all(o.get(f"/file/1/{k}").data.startswith(b"%PDF") for k in ("original", "signed", "certificate"))
    original = next(f for f in stored if f.suffix == ".pdf"); raw = bytearray(original.read_bytes()); raw[-1] ^= 1; original.write_bytes(raw)
    import pytest
    from cryptography.exceptions import InvalidTag
    app.testing = True
    with pytest.raises(InvalidTag): o.get("/file/1/original")

def test_shared_rate_limit(tmp_path):
    import fakeredis
    r = fakeredis.FakeStrictRedis()
    a, b = (create_app(tmp_path, "k", dev=True, redis_client=r).test_client() for _ in range(2))
    codes = [(a if i % 2 else b).get("/api/v1/documents").status_code for i in range(61)]
    assert codes[-1] == 429


def test_webhook_management(tmp_path):
    import sqlite3

    app = create_app(tmp_path, "k", dev=True)
    owner1 = owner(app)
    client = app.test_client()

    key1 = re.search(r"sk_[\w-]+", post(owner1, "/keys").text)[0]
    h1 = {"Authorization": f"Bearer {key1}"}

    created = client.post(
        "/api/v1/webhooks",
        headers=h1,
        json={
            "url": "https://hooks.example.com/events",
            "events": ["document.completed", "document.signed"],
        },
    )
    assert created.status_code == 201
    result = created.get_json()
    endpoint_id = result["data"]["id"]
    signing_secret = result["secret"]
    assert signing_secret.startswith("whsec_")

    listing = client.get("/api/v1/webhooks", headers=h1)
    assert listing.status_code == 200
    assert len(listing.get_json()["data"]) == 1
    assert "secret" not in listing.get_json()["data"][0]

    db = sqlite3.connect(str(tmp_path / "db.sqlite"))
    encrypted = db.execute(
        "SELECT secret_enc FROM webhook_endpoints WHERE id=?",
        (endpoint_id,),
    ).fetchone()[0]
    db.close()
    assert signing_secret.encode() not in encrypted

    other = owner(app, "z@x.com")
    key2 = re.search(r"sk_[\w-]+", post(other, "/keys").text)[0]
    h2 = {"Authorization": f"Bearer {key2}"}

    assert client.delete(
        f"/api/v1/webhooks/{endpoint_id}", headers=h2
    ).status_code == 404

    assert client.delete(
        f"/api/v1/webhooks/{endpoint_id}", headers=h1
    ).status_code == 200

    listing = client.get("/api/v1/webhooks", headers=h1)
    assert listing.get_json()["data"][0]["active"] is False

    assert client.post(
        "/api/v1/webhooks",
        headers=h1,
        json={"url": "http://127.0.0.1/hook", "events": ["document.signed"]},
    ).status_code == 400

    assert client.post(
        "/api/v1/webhooks",
        headers=h1,
        json={"url": "https://hooks.example.com", "events": ["unknown.event"]},
    ).status_code == 400

def test_webhook_upload_event_queued(tmp_path):
    import sqlite3
    import json

    app = create_app(tmp_path, "k", dev=True)
    account = owner(app)
    client = app.test_client()

    key = re.search(r"sk_[\w-]+", post(account, "/keys").text)[0]
    headers = {"Authorization": f"Bearer {key}"}

    sub = client.post("/api/v1/webhooks", headers=headers, json={
        "url": "https://hooks.example.com/events",
        "events": ["document.uploaded"],
    })
    assert sub.status_code == 201
    endpoint_id = sub.get_json()["data"]["id"]

    uploaded = client.post("/api/v1/documents", headers=headers, data={
        "title": "Webhook test",
        "pdf": (io.BytesIO(pdf()), "test.pdf"),
    })
    assert uploaded.status_code == 201
    document_id = uploaded.get_json()["data"]["id"]

    db = sqlite3.connect(str(tmp_path / "db.sqlite"))
    db.row_factory = sqlite3.Row
    rows = db.execute(
        "SELECT event,status,attempts,payload FROM webhook_deliveries WHERE endpoint_id=?",
        (endpoint_id,),
    ).fetchall()
    db.close()

    assert len(rows) == 1
    assert rows[0]["event"] == "document.uploaded"
    assert rows[0]["status"] == "pending"
    assert rows[0]["attempts"] == 0
    payload = json.loads(rows[0]["payload"])
    assert payload["type"] == "document.uploaded"
    assert payload["data"]["document_id"] == document_id


def test_webhook_worker_rejects_private_ip(tmp_path, monkeypatch):
    app = create_app(tmp_path, "k", dev=True)
    o = owner(app)
    c = app.test_client()

    key = re.search(r"sk_[\w-]+", post(o, "/keys").text)[0]
    headers = {"Authorization": f"Bearer {key}"}

    endpoint = c.post(
        "/api/v1/webhooks",
        headers=headers,
        json={
            "url": "https://hooks.example.com/events",
            "events": ["document.uploaded"],
        },
    )
    assert endpoint.status_code == 201

    c.post(
        "/api/v1/documents",
        headers=headers,
        data={"title": "Test", "pdf": (io.BytesIO(pdf()), "a.pdf")},
    )

    monkeypatch.setattr(
        "app.socket.getaddrinfo",
        lambda *a, **kw: [
            (2, 1, 6, "", ("127.0.0.1", 443))
        ],
    )

    with app.app_context():
        count = app.extensions["process_webhook_deliveries"](10)
    assert count == 1

    from sqlalchemy import text
    with app.app_context():
        db = app.extensions
        engine = None

    # Verify the queued delivery was retried, not delivered.
    import sqlite3
    conn = sqlite3.connect(tmp_path / "db.sqlite")
    row = conn.execute(
        "select status, attempts, last_error, claimed_at "
        "from webhook_deliveries"
    ).fetchone()
    conn.close()

    assert row[0] == "pending"
    assert row[1] == 1
    assert "non-public IP" in row[2]
    assert row[3] is None


def test_webhook_worker_delivers_signed_event(tmp_path, monkeypatch):
    import sqlite3
    import hmac
    import hashlib

    app = create_app(tmp_path, "k", dev=True)
    account = owner(app)
    client = app.test_client()
    key = re.search(r"sk_[\w-]+", post(account, "/keys").text)[0]
    headers = {"Authorization": f"Bearer {key}"}

    endpoint = client.post("/api/v1/webhooks", headers=headers, json={
        "url": "https://hooks.example.com/events",
        "events": ["document.uploaded"],
    }).get_json()

    secret = endpoint["secret"]

    uploaded = client.post("/api/v1/documents", headers=headers, data={
        "title": "Delivery test",
        "pdf": (io.BytesIO(pdf()), "test.pdf"),
    })
    assert uploaded.status_code == 201

    monkeypatch.setattr(
        "app.socket.getaddrinfo",
        lambda *a, **kw: [(2, 1, 6, "", ("8.8.8.8", 443))],
    )

    captured = {}

    def fake_sender(host, ip, path, body, request_headers):
        captured.update({
            "host": host,
            "ip": ip,
            "path": path,
            "body": body,
            "headers": request_headers,
        })
        return 204

    app.extensions["webhook_http_sender"] = fake_sender

    with app.app_context():
        count = app.extensions["process_webhook_deliveries"](10)

    assert count == 1
    assert captured["host"] == "hooks.example.com"
    assert captured["ip"] == "8.8.8.8"
    assert captured["path"] == "/events"

    expected = hmac.new(
        secret.encode(), captured["body"], hashlib.sha256
    ).hexdigest()
    assert captured["headers"]["X-SignDesk-Signature"] == "v1=" + expected
    assert captured["headers"]["X-SignDesk-Event"] == "document.uploaded"

    conn = sqlite3.connect(tmp_path / "db.sqlite")
    row = conn.execute(
        "SELECT status,attempts,response_code,claimed_at "
        "FROM webhook_deliveries"
    ).fetchone()
    conn.close()

    assert row == ("delivered", 1, 204, None)
