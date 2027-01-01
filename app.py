"""E-signature MVP core: accounts, PDF upload, signing, audit, certificate."""
import threading, textwrap, base64, hashlib, hmac, io, json, os, secrets, time, uuid
from pathlib import Path
from flask import Flask, abort, flash, g, redirect, render_template, request, send_file, session
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from urllib.parse import urlsplit
from werkzeug.middleware.proxy_fix import ProxyFix
import redis
import boto3
from botocore.exceptions import ClientError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from models import Base
import re, ipaddress, socket, ssl, http.client
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

class Row(dict):
    def __getitem__(self, k): return list(self.values())[k] if isinstance(k, int) else super().__getitem__(k)
class Result:
    def __init__(self, r):
        self.rowcount = r.rowcount
        self.rows = [Row(m) for m in r.mappings()] if r.returns_rows else []
    def fetchone(self): return self.rows[0] if self.rows else None
    def fetchall(self): return self.rows

OPEN = ("pending", "partially_signed")
TEMPLATES = {
 "nda": ("Non-Disclosure Agreement", "{organization} and {recipient} agree on {date} to keep confidential all information shared under {title}, reference {reference}."),
 "service": ("Service Agreement", "{organization} will provide the services described in {title} to {recipient}, effective {date}. Contract reference: {reference}."),
}
FIELDS = ("recipient", "organization", "date", "title", "reference")
sha = lambda b: hashlib.sha256(b).hexdigest()

def valid_people(people):
    """1-20 signers, each with a name, a well-formed email and no repeats."""
    emails = [e.lower() for _, e in people]
    return (0 < len(people) <= 20 and len(set(emails)) == len(emails)
            and all(n and re.fullmatch(r"[^@\s,]+@[^@\s,]+\.[^@\s,]+", e) for n, e in people))

from mailer import send_link
from flask import has_request_context

def create_app(data="instance", secret=None, dev=None, redis_client=None, database_url=None):
    app = Flask(__name__)
    dev = os.getenv("DEV_MODE") == "1" if dev is None else dev
    secret = secret or os.getenv("SECRET_KEY") or (secrets.token_hex(32) if dev else None)
    if not secret: raise RuntimeError("Set SECRET_KEY (or DEV_MODE=1)")
    app.config.update(SECRET_KEY=secret, MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=not dev)
    base = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    if not dev:
        if len(secret) < 32 or not base.startswith("https://"):
            raise RuntimeError("Production needs a 32+ character SECRET_KEY and an https PUBLIC_BASE_URL")
        app.config["TRUSTED_HOSTS"] = [urlsplit(base).hostname, "localhost", "127.0.0.1"]
    app.config["PERMANENT_SESSION_LIFETIME"] = 3600 * 8
    if os.getenv("TRUST_PROXY") == "1": app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    key64 = os.getenv("DATA_KEY")
    if not dev and not key64: raise RuntimeError("Production needs DATA_KEY (base64, 32 bytes)")
    box = AESGCM(base64.b64decode(key64)) if key64 else None
    r2_account = os.getenv("R2_ACCOUNT_ID")
    r2_key = os.getenv("R2_ACCESS_KEY_ID")
    r2_secret = os.getenv("R2_SECRET_ACCESS_KEY")
    r2_bucket = os.getenv("R2_BUCKET")
    r2 = None
    if all((r2_account, r2_key, r2_secret, r2_bucket)):
        r2 = boto3.client("s3",
            endpoint_url=f"https://{r2_account}.r2.cloudflarestorage.com",
            aws_access_key_id=r2_key, aws_secret_access_key=r2_secret,
            region_name="auto")
    if not dev and r2 is None:
        raise RuntimeError("Production needs all four R2 settings")

    def object_key(path):
        return Path(str(path)).name

    def put(path, raw):
        name = object_key(path)
        if box:
            nonce = os.urandom(12)
            raw = b"ENC1" + nonce + box.encrypt(nonce, raw, name.encode())
        if r2:
            r2.put_object(Bucket=r2_bucket, Key=name, Body=raw)
        else:
            Path(path).write_bytes(raw)

    def get(path):
        name = object_key(path)
        if r2:
            raw = r2.get_object(Bucket=r2_bucket, Key=name)["Body"].read()
        else:
            raw = Path(path).read_bytes()
        if not raw.startswith(b"ENC1"): return raw
        if not box: raise RuntimeError("DATA_KEY missing")
        return box.decrypt(raw[4:16], raw[16:], name.encode())

    def exists(path):
        if not r2: return Path(path).exists()
        try:
            r2.head_object(Bucket=r2_bucket, Key=object_key(path))
            return True
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return False
            raise
    if redis_client is None and os.getenv("REDIS_URL"): redis_client = redis.from_url(os.getenv("REDIS_URL"), socket_timeout=2)
    if not dev and redis_client is None: raise RuntimeError("Production needs REDIS_URL")
    @app.after_request
    def headers(r):
        r.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"})
        if not dev: r.headers["Strict-Transport-Security"] = "max-age=31536000"
        return r
    root = Path(data).resolve(); root.mkdir(parents=True, exist_ok=True)
    url = database_url or os.getenv("DATABASE_URL") or f"sqlite:///{root / 'db.sqlite'}"
    pg = url.startswith("postgresql")
    if not dev and not database_url and not pg: raise RuntimeError("Production needs a PostgreSQL DATABASE_URL")
    engine = create_engine(url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    if not pg: Base.metadata.create_all(engine)  # PostgreSQL schema comes from Alembic

    def q(sql, *a):
        if "db" not in g: g.db = engine.connect()
        n = iter(range(len(a)))
        return Result(g.db.execute(text(re.sub(r"\?", lambda _: f":p{next(n)}", sql)), {f"p{i}": v for i, v in enumerate(a)}))
    @app.teardown_appcontext
    def close(_):
        if "db" in g: g.pop("db").close()

    local_locks = {1: threading.RLock(), 2: threading.RLock()}
    @contextmanager
    def lock(space, key):
        if not pg:
            with local_locks[space]: yield
            return
        q("select pg_advisory_lock(?,?)", space, key)
        try: yield
        finally: q("select pg_advisory_unlock(?,?)", space, key)
    def mac(prev, *f):
        return hmac.new(secret.encode(), json.dumps([prev, *f]).encode(), "sha256").hexdigest()
    def log(doc, actor, event):
        with lock(2, doc["id"]):
            last = q("select hash from audit where doc_id=? order by id desc", doc["id"]).fetchone()
            count = q("select count(*) from audit where doc_id=?", doc["id"]).fetchone()[0]
            checkpoint = read_checkpoint(doc["id"])
            if count:
                if not checkpoint or checkpoint["count"] != count or checkpoint["hash"] != last[0]:
                    raise RuntimeError("Audit checkpoint mismatch; refusing to extend audit chain")
            elif checkpoint:
                raise RuntimeError("Unexpected audit checkpoint for empty audit chain")
            prev, ts = last[0] if last else "", time.time()
            f = (doc["org_id"], doc["id"], actor, event, ts, doc["sha"])
            digest = mac(prev, *f)
            q("insert into audit(org_id,doc_id,actor,event,ts,doc_sha,prev,hash) values(?,?,?,?,?,?,?,?)", *f, prev, digest)
            write_checkpoint(doc["id"], count + 1, digest)

            # Convert supported audit events into webhook events.
            webhook_event = None
            if event == "document_uploaded":
                webhook_event = "document.uploaded"
            elif event.startswith("request_created:"):
                webhook_event = "document.sent"
            elif event == "cancelled":
                webhook_event = "document.cancelled"
            elif event == "declined":
                webhook_event = "document.declined"
            elif event.startswith("signed:"):
                webhook_event = "document.signed"
            elif event == "signing_completed":
                webhook_event = "document.completed"
            elif event == "expired":
                webhook_event = "document.expired"

            if webhook_event:
                endpoints = q(
                    "select id,events from webhook_endpoints "
                    "where org_id=? and active=1",
                    doc["org_id"],
                ).fetchall()

                payload = json.dumps({
                    "id": str(uuid.uuid4()),
                    "type": webhook_event,
                    "created_at": ts,
                    "data": {
                        "document_id": doc["id"],
                        "title": doc["title"],
                        "status": doc["status"],
                        "document_sha256": doc["sha"],
                    },
                })

                for endpoint in endpoints:
                    try:
                        subscribed = json.loads(endpoint["events"])
                    except (TypeError, ValueError):
                        continue

                    if webhook_event in subscribed:
                        q(
                            "insert into webhook_deliveries"
                            "(endpoint_id,event,payload,status,attempts,"
                            "next_attempt_at,created_at) "
                            "values(?,?,?,'pending',0,?,?)",
                            endpoint["id"], webhook_event, payload, ts, ts,
                        )

    anchors = Path(os.getenv("AUDIT_ANCHOR") or root / "anchors.log")

    def write_checkpoint(doc_id, count, latest_hash):
        if r2:
            payload = json.dumps({"count": count, "hash": latest_hash}).encode()
            r2.put_object(Bucket=r2_bucket, Key=f"audit-checkpoints/{doc_id}.json",
                          Body=payload, ContentType="application/json")
        else:
            with anchors.open("a") as a:
                a.write(f"{doc_id} {count} {latest_hash}\n")

    def read_checkpoint(doc_id):
        if r2:
            try:
                body = r2.get_object(Bucket=r2_bucket,
                    Key=f"audit-checkpoints/{doc_id}.json")["Body"].read()
                return json.loads(body)
            except ClientError as e:
                if e.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                    return None
                raise
        seen = [l.split() for l in anchors.read_text().splitlines()] if anchors.exists() else []
        last = next((a for a in reversed(seen) if a[0] == str(doc_id)), None)
        return {"count": int(last[1]), "hash": last[2]} if last else None

    def intact(rows, doc_id):
        last = read_checkpoint(doc_id)
        if not last: return False
        if len(rows) != last["count"]: return False
        if rows and rows[-1]["hash"] != last["hash"]: return False
        if not rows and last["count"] != 0: return False
        prev = ""
        for r in rows:
            f = [r[k] for k in ("org_id", "doc_id", "actor", "event", "ts", "doc_sha")]
            if r["prev"] != prev or r["hash"] != mac(prev, *f): return False
            prev = r["hash"]
        return True

    hits = {}
    @app.before_request
    def limit():
        p, post = request.path, request.method == "POST"
        group, cap = ("api", 60) if p.startswith("/api/") else ("login", 10) if p == "/" and post else ("link", 20) if p.startswith("/s/") else (None, 0)
        if not group: return
        key, now = f"rl:{group}:{request.remote_addr}", time.time()
        if redis_client:
            try:
                k = f"{key}:{int(now // 60)}"; n = redis_client.incr(k); redis_client.expire(k, 120)
            except redis.RedisError: abort(503)
        else:
            hits[key] = [t for t in hits.get(key, []) if now - t < 60] + [now]; n = len(hits[key])
        if n > cap: abort(429)
    @app.errorhandler(HTTPException)
    def errors(e):
        return ({"error": e.description}, e.code) if request.path.startswith("/api/") else e

    @app.before_request
    def csrf():
        if request.path.startswith("/api/"): return
        session.setdefault("csrf", secrets.token_hex(16))
        if request.method == "POST" and not hmac.compare_digest(request.form.get("csrf", "").encode(), session["csrf"].encode()):
            abort(400)
    def expire():
        for d in q("select * from docs d where status in (?,?) and exists(select 1 from recipients where doc_id=d.id and status='pending' and expires<?)"
                   " and not exists(select 1 from recipients where doc_id=d.id and status='pending' and expires>=?)", *OPEN, time.time(), time.time()).fetchall():
            if q("update docs set status='expired' where id=? and status=?", d["id"], d["status"]).rowcount: log(d, "system", "expired")
    @app.before_request
    def sweep(): expire()
    def user(write=False):
        u = q("select * from users where id=?", session.get("uid")).fetchone()
        if not u or not u["org_id"] or (write and u["role"] not in ("admin", "owner")): abort(403)
        return u
    def own(doc_id, write=False):
        u = user(write)
        d = q("select * from docs where id=? and org_id=?", doc_id, u["org_id"]).fetchone()
        return (d, u) if d else abort(404)
    def page(name, **kw): return render_template("page.html", view=name, **kw)

    @app.route("/", methods=["GET", "POST"])
    def home():
        if request.method == "POST":
            f = request.form; email = f["email"].strip().lower(); pw = f["password"]
            u = q("select * from users where email=?", email).fetchone()
            if f["action"] == "register":
                if u or len(pw) < 10 or "@" not in email: flash("Use a new email and a password of 10+ characters.")
                else:
                    org = q("insert into orgs(name) values(?) returning id", f.get("org") or email).fetchone()[0]
                    uid = q("insert into users(email,pw,org_id,role) values(?,?,?,'admin') returning id", email, generate_password_hash(pw), org).fetchone()[0]
                    session.clear(); session.permanent = True; session["uid"] = uid
            elif u and check_password_hash(u["pw"], pw): session.clear(); session.permanent = True; session["uid"] = u["id"]
            else: flash("Invalid email or password.")
            return redirect("/")
        if not session.get("uid"): return page("login")
        if not q("select 1 from users where id=? and org_id is not null", session["uid"]).fetchone(): session.clear(); return redirect("/")
        u = user()
        return page("dash", usage=usage(u["org_id"]), demo=demo, keys=q("select * from api_keys where org_id=? and revoked=0", u["org_id"]).fetchall(), templates=TEMPLATES, fields=FIELDS, u=u,
                    org=q("select name from orgs where id=?", u["org_id"]).fetchone()[0],
                    members=q("select * from users where org_id=?", u["org_id"]).fetchall(), docs=q("select * from docs where org_id=? order by id desc", u["org_id"]).fetchall(),
                    stats=q("select status,count(*) n from docs where org_id=? group by status", u["org_id"]).fetchall())

    @app.post("/logout")
    def logout(): session.clear(); return redirect("/")

    @app.post("/upload")
    def upload():
        u = user(True); raw = request.files["pdf"].read()
        try:
            r = PdfReader(io.BytesIO(raw)); assert raw.startswith(b"%PDF-") and not r.is_encrypted and len(r.pages)
        except Exception: flash("Not a readable, unencrypted PDF."); return redirect("/")
        return save(u, request.form["title"], raw, "document_uploaded")

    demo = dev and os.getenv("DEMO_MODE") == "1"  # never active in production

    def usage(org):
        plan = q("select plan from orgs where id=?", org).fetchone()[0]
        used = q("select count(*) from docs where org_id=?", org).fetchone()[0]
        first = q("select min(ts) from audit where org_id=?", org).fetchone()[0]
        limit = int(os.getenv("PAID_DOC_LIMIT", "500") if plan == "paid" else os.getenv("TRIAL_DOC_LIMIT", "20"))
        ends = first + 86400 * int(os.getenv("TRIAL_DAYS", "14")) if first and plan != "paid" else None
        signed = q("select count(*) from recipients r join docs d on d.id=r.doc_id where d.org_id=? and r.status='signed'", org).fetchone()[0]
        waiting = q("select count(*) from recipients r join docs d on d.id=r.doc_id where d.org_id=? and r.status='pending' and d.status in ('pending','partially_signed')", org).fetchone()[0]
        done = q("select count(*) from docs where org_id=? and status='completed'", org).fetchone()[0]
        return {"plan": plan, "used": used, "limit": limit, "signed": signed, "waiting": waiting,
                "rate": round(100 * done / used) if used else 0,
                "days_left": max(0, int((ends - time.time()) // 86400)) if ends else None,
                "blocked": used >= limit or bool(ends and time.time() > ends)}

    @app.post("/billing/demo")
    def demo_checkout():
        u = user(True)
        if not demo: abort(404)
        if u["role"] != "admin": abort(403)
        q("update orgs set plan='paid' where id=?", u["org_id"])
        flash("DEMO checkout: plan set to paid. No payment was taken."); return redirect("/")

    def save(u, title, raw, event):
        if usage(u["org_id"])["blocked"]: flash("Trial or plan limit reached."); return redirect("/")
        name = f"{uuid.uuid4().hex}.pdf"
        path = name if r2 else root / name
        put(path, raw)
        i = q("insert into docs(org_id,title,path,sha,mode) values(?,?,?,?,'sequential') returning id", u["org_id"], title[:100], str(path), sha(raw)).fetchone()[0]
        log(own(i)[0], u["email"], event); return redirect(f"/doc/{i}")

    @app.post("/template")
    def template():
        u = user(True); f = request.form; t = TEMPLATES.get(f.get("template")) or abort(404)
        values = {k: f.get(k, "").strip()[:100] for k in FIELDS}
        try: assert all(values.values()); "".join(values.values()).encode("latin-1")
        except Exception: flash("Fill every field using Latin characters."); return redirect("/")
        return save(u, values["title"], stamp([t[0], ""] + textwrap.wrap(t[1].format(**values), 85)).stream.getvalue(), "template_populated")

    @app.post("/org")
    def org():
        u = user(True); f = request.form; action = f.get("action")
        if u["role"] != "admin": abort(403)
        if action == "rename" and f.get("name", "").strip():
            q("update orgs set name=? where id=?", f["name"].strip()[:100], u["org_id"])
        elif action == "remove":
            if f.get("uid") != str(u["id"]):
                q("update users set org_id=null,pw='' where id=? and org_id=?", f.get("uid", type=int), u["org_id"])
        elif action == "add":
            email, pw, role = f.get("email", "").strip().lower(), f.get("password", ""), f.get("role")
            old = q("select * from users where email=?", email).fetchone()
            if "@" not in email or len(pw) < 10 or role not in ("admin", "owner", "viewer") or (old and old["org_id"]):
                flash("Use an unused email, a 10+ character password and a valid role.")
            elif old: q("update users set org_id=?,role=?,pw=? where id=?", u["org_id"], role, generate_password_hash(pw), old["id"])
            else: q("insert into users(email,pw,org_id,role) values(?,?,?,?)", email, generate_password_hash(pw), u["org_id"], role)
        return redirect("/")

    @app.get("/admin")
    def admin():
        if str(user()["id"]) not in os.getenv("ADMIN_IDS", "").split(","): abort(403)
        return page("admin", orgs=q("select o.name,(select count(*) from users where org_id=o.id) users,(select count(*) from docs where org_id=o.id) docs from orgs o").fetchall(),
                    stats=q("select status,count(*) n from docs group by status").fetchall())

    def invite(d, r, actor):
        t = secrets.token_urlsafe(32)
        q("update recipients set token=?,expires=? where id=?", sha(t.encode()), time.time() + 86400 * 3, r["id"])
        log(d, actor, f"link_issued:{r['email']}")
        url = f"{base or request.host_url.rstrip('/')}/s/{t}"
        sent = send_link(r["email"], d["title"], url)
        if sent: log(d, "system", f"link_emailed:{r['email']}")
        if actor != "system" and has_request_context() and not request.path.startswith("/api/"): flash(f"Signing link for {r['email']} (share privately): {url}")
        return {"email": r["email"], "url": url}

    def send_reminders():
        if not (base and os.getenv("SMTP_HOST")): raise RuntimeError("Set PUBLIC_BASE_URL and SMTP_* first")
        now, sent = time.time(), 0
        rows = q("select r.* from recipients r join docs d on d.id=r.doc_id where r.status='pending' and d.status in ('pending','partially_signed') and r.expires>? and r.expires<?", now, now + 86400 * 2).fetchall()
        for r in rows:
            with lock(1, r["doc_id"]):
                d = q("select * from docs where id=?", r["doc_id"]).fetchone()
                if d["status"] not in OPEN or q("select 1 from audit where doc_id=? and event=?", d["id"], f"auto_reminder:{r['email']}").fetchone(): continue
                if not q("select 1 from recipients where id=? and status='pending'", r["id"]).fetchone(): continue
                log(d, "system", f"auto_reminder:{r['email']}"); invite(d, r, "system"); sent += 1
        return sent

    @app.cli.command("send-reminders")
    def send_reminders_command():
        """Remind pending signers whose link expires within 48 hours."""
        print(f"Sent {send_reminders()} reminders.")

    def send(d, people, mode, actor):
        q("update docs set mode=?,status='pending' where id=?", mode, d["id"])
        for n, (name, email) in enumerate(people):
            q("insert into recipients(doc_id,name,email,pos) values(?,?,?,?)", d["id"], name[:80], email.lower(), n)
        log(d, actor, f"request_created:{mode}")
        rows = q("select * from recipients where doc_id=? order by pos", d["id"]).fetchall()
        return [invite(d, r, actor) for r in rows[: None if mode == "parallel" else 1]]

    @app.post("/keys")
    def keys():
        u = user(True)
        if request.form.get("revoke"):
            q("update api_keys set revoked=1 where id=? and org_id=?", request.form.get("revoke", type=int), u["org_id"])
        else:
            k = "sk_" + secrets.token_urlsafe(32)
            q("insert into api_keys(org_id,hash,prefix) values(?,?,?)", u["org_id"], sha(k.encode()), k[:8])
            flash(f"New API key (shown once): {k}")
        return redirect("/")

    def api_org():
        k = request.headers.get("Authorization", "").removeprefix("Bearer ")
        row = q("select org_id from api_keys where hash=? and revoked=0", sha(k.encode())).fetchone()
        return row[0] if row else abort(401)
    def api_doc(i):
        return q("select * from docs where id=? and org_id=?", i, api_org()).fetchone() or abort(404)
    def view(d):
        return {k: d[k] for k in ("id", "title", "status", "mode", "sha")}

    @app.route("/api/v1/documents", methods=["GET", "POST"])
    def api_docs():
        org = api_org()
        if request.method == "GET":
            n = max(request.args.get("page", 1, type=int), 1)
            rows = q("select * from docs where org_id=? order by id desc limit 20 offset ?", org, (n - 1) * 20).fetchall()
            return {"data": [view(d) for d in rows], "page": n}
        file, title = request.files.get("pdf"), request.form.get("title", "").strip()[:100]
        raw = file.read() if file else b""
        try:
            r = PdfReader(io.BytesIO(raw)); assert title and raw.startswith(b"%PDF-") and not r.is_encrypted and len(r.pages)
        except Exception: abort(400, "title and a readable, unencrypted pdf are required")
        if usage(org)["blocked"]: abort(402, "trial or plan limit reached")
        path = root / f"{uuid.uuid4().hex}.pdf"; put(path, raw)
        i = q("insert into docs(org_id,title,path,sha,mode) values(?,?,?,?,'sequential') returning id", org, title, str(path), sha(raw)).fetchone()[0]
        d = q("select * from docs where id=?", i).fetchone(); log(d, "api", "document_uploaded")
        return {"data": view(d)}, 201

    @app.get("/api/v1/documents/<int:i>")
    def api_get(i):
        d = api_doc(i)
        people = q("select name,email,status,pos from recipients where doc_id=? order by pos", i).fetchall()
        return {"data": view(d) | {"recipients": [dict(r) for r in people]}}

    @app.post("/api/v1/documents/<int:i>/send")
    def api_send(i):
        d = api_doc(i); body = request.get_json(silent=True)
        try:
            people = [(p["name"].strip(), p["email"].strip()) for p in body["recipients"]]
            mode = body.get("mode", "sequential")
            assert valid_people(people) and mode in ("sequential", "parallel")
        except Exception: abort(400, "recipients [{name,email}] (1-20, unique valid emails) and a valid mode are required")
        if d["status"] != "draft": abort(409, "document is not a draft")
        return {"data": {"signing_links": send(d, people, mode, "api")}}

    @app.post("/api/v1/documents/<int:i>/cancel")
    def api_cancel(i):
        d = api_doc(i)
        with lock(1, i): done = q("update docs set status='cancelled' where id=? and status in ('draft','pending','partially_signed','expired')", i).rowcount
        if not done: abort(409, "cannot cancel")
        q("update recipients set token=null where doc_id=?", i); log(d, "api", "cancelled")
        return {"data": {"id": i, "status": "cancelled"}}

    WEBHOOK_EVENTS = {
        "document.uploaded", "document.sent", "document.cancelled",
        "document.declined", "document.signed", "document.completed",
        "document.expired",
    }
    webhook_box = box or (
        AESGCM(hashlib.sha256(("signdesk-webhook:" + secret).encode()).digest())
        if dev else None
    )

    def webhook_url_valid(value):
        try:
            u = urlsplit(value)
            if (u.scheme != "https" or not u.hostname or u.username
                    or u.password or u.port not in (None, 443)):
                return False
            if u.hostname.lower() == "localhost" or u.hostname.endswith(".localhost"):
                return False
            try:
                if not ipaddress.ip_address(u.hostname).is_global:
                    return False
            except ValueError:
                pass
            return True
        except ValueError:
            return False


    def process_webhook_deliveries(limit=100):
        """Deliver queued webhooks with leases, signatures and bounded retries."""
        now = time.time()
        processed = 0
        max_attempts = 8

        class PinnedHTTPSConnection(http.client.HTTPSConnection):
            def __init__(self, host, address, timeout=8):
                super().__init__(host, port=443, timeout=timeout,
                                 context=ssl.create_default_context())
                self.pinned_address = address

            def connect(self):
                raw = socket.create_connection(
                    (self.pinned_address, self.port), timeout=self.timeout
                )
                self.sock = self._context.wrap_socket(
                    raw, server_hostname=self.host
                )

        for _ in range(max(1, min(int(limit), 1000))):
            now = time.time()
            stale = now - 300

            candidate = q(
                "select id from webhook_deliveries "
                "where (status='pending' and next_attempt_at<=?) "
                "or (status='processing' and claimed_at<?) "
                "order by next_attempt_at,id limit 1",
                now, stale
            ).fetchone()

            if not candidate:
                break

            delivery_id = candidate["id"]
            claimed = q(
                "update webhook_deliveries "
                "set status='processing',claimed_at=? "
                "where id=? and ((status='pending' and next_attempt_at<=?) "
                "or (status='processing' and claimed_at<?))",
                now, delivery_id, now, stale
            ).rowcount

            if not claimed:
                continue

            row = q(
                "select d.*,e.url,e.secret_enc,e.org_id,e.active "
                "from webhook_deliveries d "
                "join webhook_endpoints e on e.id=d.endpoint_id "
                "where d.id=?",
                delivery_id
            ).fetchone()

            if not row:
                continue

            if not row["active"]:
                q(
                    "update webhook_deliveries set status='failed',"
                    "claimed_at=NULL,last_error=? where id=?",
                    "Webhook endpoint is disabled", delivery_id
                )
                processed += 1
                continue

            attempts = row["attempts"] + 1
            response_code = None
            error = None

            try:
                u = urlsplit(row["url"])
                host = u.hostname

                if (u.scheme != "https" or not host or u.username
                        or u.password or u.port not in (None, 443)
                        or u.fragment):
                    raise ValueError("Invalid webhook destination")

                addresses = socket.getaddrinfo(
                    host, 443, type=socket.SOCK_STREAM
                )
                ips = list(dict.fromkeys(item[4][0] for item in addresses))

                if not ips or any(
                    not ipaddress.ip_address(ip.split("%")[0]).is_global
                    for ip in ips
                ):
                    raise ValueError("Destination resolves to a non-public IP")

                secret_enc = bytes(row["secret_enc"])
                nonce, ciphertext = secret_enc[:12], secret_enc[12:]
                signing_secret = webhook_box.decrypt(
                    nonce, ciphertext,
                    f"webhook-org:{row['org_id']}".encode()
                )

                body = row["payload"].encode("utf-8")
                signature = hmac.new(
                    signing_secret, body, hashlib.sha256
                ).hexdigest()

                path = u.path or "/"
                if u.query:
                    path += "?" + u.query

                headers = {
                    "Content-Type": "application/json",
                    "User-Agent": "SignDesk-Webhooks/1.0",
                    "X-SignDesk-Event": row["event"],
                    "X-SignDesk-Delivery": str(delivery_id),
                    "X-SignDesk-Signature": "v1=" + signature,
                }
                sender = app.extensions.get("webhook_http_sender")
                if sender:
                    response_code = sender(host, ips[0], path, body, headers)
                else:
                    conn = PinnedHTTPSConnection(host, ips[0], timeout=8)
                    try:
                        conn.request("POST", path, body=body, headers=headers)
                        response = conn.getresponse()
                        response_code = response.status
                        response.read(4096)
                    finally:
                        conn.close()

            except Exception as exc:
                error = str(exc)[:500]

            finished = time.time()

            if error is None:
                q(
                    "update webhook_deliveries set status='delivered',"
                    "attempts=?,response_code=?,last_error=NULL,"
                    "delivered_at=?,claimed_at=NULL where id=?",
                    attempts, response_code, finished, delivery_id
                )
            else:
                status = "failed" if attempts >= max_attempts else "pending"
                delay = min(3600, 2 ** min(attempts, 10))
                q(
                    "update webhook_deliveries set status=?,attempts=?,"
                    "response_code=?,last_error=?,next_attempt_at=?,"
                    "claimed_at=NULL where id=?",
                    status, attempts, response_code, error,
                    finished + delay, delivery_id
                )

            processed += 1

        return processed

    app.extensions["process_webhook_deliveries"] = process_webhook_deliveries

    @app.cli.command("deliver-webhooks")
    def deliver_webhooks_command():
        """Process up to 100 due webhook deliveries."""
        count = process_webhook_deliveries(100)
        print(f"Processed {count} webhook deliveries.")

    @app.route("/api/v1/webhooks", methods=["GET", "POST"])
    def api_webhooks():
        org = api_org()
        if request.method == "GET":
            rows = q(
                "select id,url,events,active,created_at "
                "from webhook_endpoints where org_id=? order by id desc",
                org
            ).fetchall()
            return {"data": [
                {"id": r["id"], "url": r["url"],
                 "events": json.loads(r["events"]),
                 "active": bool(r["active"]), "created_at": r["created_at"]}
                for r in rows
            ]}

        body = request.get_json(silent=True) or {}
        url = body.get("url")
        events = body.get("events")
        if not isinstance(url, str) or not webhook_url_valid(url):
            abort(400, "A valid public HTTPS URL on port 443 is required")
        if (not isinstance(events, list) or not events
                or any(not isinstance(e, str) or e not in WEBHOOK_EVENTS for e in events)
                or len(set(events)) != len(events)):
            abort(400, "events must be a non-empty list of supported event names")
        if webhook_box is None:
            abort(503, "Webhook secret encryption is unavailable")

        signing_secret = "whsec_" + secrets.token_urlsafe(32)
        nonce = os.urandom(12)
        encrypted = nonce + webhook_box.encrypt(
            nonce, signing_secret.encode(), f"webhook-org:{org}".encode()
        )
        endpoint_id = q(
            "insert into webhook_endpoints(org_id,url,secret_enc,events,created_at) "
            "values(?,?,?,?,?) returning id",
            org, url, encrypted, json.dumps(events), time.time()
        ).fetchone()[0]
        return {
            "data": {"id": endpoint_id, "url": url, "events": events,
                     "active": True},
            "secret": signing_secret,
            "warning": "Save this secret now. It will not be shown again."
        }, 201

    @app.delete("/api/v1/webhooks/<int:endpoint_id>")
    def api_webhook_delete(endpoint_id):
        org = api_org()
        changed = q(
            "update webhook_endpoints set active=0 where id=? and org_id=? and active=1",
            endpoint_id, org
        ).rowcount
        if not changed:
            abort(404, "Webhook endpoint not found")
        return {"data": {"id": endpoint_id, "active": False}}

    @app.get("/ready")
    def ready():
        try:
            q("select 1")
            if redis_client: redis_client.ping()
        except Exception: return {"status": "unavailable"}, 503
        return {"status": "ready"}

    @app.get("/health")
    def health():
        q("select 1"); return {"status": "ok"}

    def form_fields(d):
        found = (PdfReader(io.BytesIO(get(d["path"]))).get_fields() or {}).items()
        return [(k, "text" if v.get("/FT") == "/Tx" else "checkbox") for k, v in found
                if v.get("/FT") == "/Tx" or (v.get("/FT") == "/Btn" and not int(v.get("/Ff", 0)) & (32768 | 65536))]

    @app.post("/doc/<int:i>/fill")
    def fill(i):
        d, u = own(i, True)
        if d["status"] != "draft": abort(409)
        reader = PdfReader(io.BytesIO(get(d["path"]))); states = reader.get_fields() or {}; values = {}
        for name, kind in form_fields(d):
            v = request.form.get("f:" + name, "")
            if kind == "checkbox":
                on = [x for x in states[name].get("/_States_", []) if x != "/Off"]
                values[name] = on[0] if v and on else "/Off"
            elif v: values[name] = v[:200]
        w = PdfWriter(clone_from=reader)
        for pg in w.pages:
            if "/Annots" in pg: w.update_page_form_field_values(pg, values, auto_regenerate=False)
        path = root / f"{uuid.uuid4().hex}.pdf"; out = io.BytesIO(); w.write(out); put(path, out.getvalue())
        q("update docs set path=?,sha=? where id=?", str(path), sha(out.getvalue()), i)
        log(own(i)[0], u["email"], "form_filled"); return redirect(f"/doc/{i}")

    @app.route("/doc/<int:i>", methods=["GET", "POST"])
    def doc(i):
        d, u = own(i, request.method == "POST")
        if request.method == "POST":
            rid = request.form.get("rid", type=int)
            if request.form.get("action") == "cancel":
                with lock(1, i): done = q("update docs set status='cancelled' where id=? and status in ('draft','pending','partially_signed','expired')", i).rowcount
                if done:
                    q("update recipients set token=null where doc_id=?", i); log(d, u["email"], "cancelled")
            elif rid and d["status"] in (*OPEN, "expired"):
                r = q("select * from recipients where id=? and doc_id=? and status='pending'", rid, i).fetchone() or abort(404)
                if d["status"] == "expired":
                    done = q("select 1 from recipients where doc_id=? and status='signed'", i).fetchone()
                    q("update docs set status=? where id=?", OPEN[bool(done)], i)
                log(d, u["email"], f"reminder:{r['email']}"); invite(d, r, u["email"])
            elif d["status"] == "draft":
                people = [[p.strip() for p in line.split(",", 1)] for line in request.form["people"].splitlines() if line.strip()]
                if not all(len(p) == 2 for p in people) or not valid_people(people):
                    flash("Add 1-20 signers, one 'Name, email' per line, with valid and different emails."); return redirect(request.path)
                mode = "parallel" if request.form.get("mode") == "parallel" else "sequential"
                send(d, people, mode, u["email"])
            return redirect(request.path)
        events = q("select * from audit where doc_id=? order by id", i).fetchall()
        return page("doc", u=u, d=d, people=q("select * from recipients where doc_id=? order by pos", i).fetchall(), events=events, ok=intact(events, i), fields=form_fields(d) if d["status"] == "draft" else [])

    def stamp(lines, sigs=()):
        b = io.BytesIO(); c = canvas.Canvas(b); y = 800
        for text in lines: c.drawString(40, y, text[:100]); y -= 18
        for r in sigs:
            if y < 120: c.showPage(); y = 800
            c.drawString(40, y, f"{r['name']} <{r['email']}> ({r['kind']})"); y -= 60
            if r["kind"] == "drawn": c.drawImage(ImageReader(io.BytesIO(r["sig"])), 40, y, 180, 50, mask="auto")
            else: c.setFont("Times-Italic", 24); c.drawString(40, y + 15, r["sig"].decode()); c.setFont("Helvetica", 12)
            y -= 25
        c.save(); b.seek(0); return PdfReader(b)

    def overlay(pg, r, p):
        b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(float(pg.mediabox.right), float(pg.mediabox.top)))
        if r["kind"] == "drawn": c.drawImage(ImageReader(io.BytesIO(r["sig"])), p["x"], p["y"], p["w"], p["h"], mask="auto")
        else:
            text = r["sig"].decode(); size = min(p["h"] * .7, p["w"] / max(c.stringWidth(text, "Times-Italic", 1), 1))
            c.setFont("Times-Italic", size); c.drawString(p["x"], p["y"] + p["h"] * .2, text)
        c.save(); b.seek(0); return PdfReader(b).pages[0]

    @app.post("/doc/<int:i>/place")
    def place(i):
        d, u = own(i, True); f = request.form
        r = q("select * from recipients where id=? and doc_id=? and status='pending'", f.get("rid", type=int), i).fetchone() or abort(404)
        if d["status"] not in OPEN: abort(409)
        pages = PdfReader(io.BytesIO(get(d["path"]))).pages
        try:
            n = int(f["page"]); x, y, w, h = (float(f[k]) for k in "xywh"); assert 1 <= n <= len(pages)
            pg = pages[n - 1]; box = pg.mediabox
            assert not pg.rotation and box.left <= x and box.bottom <= y and w >= 20 and h >= 10 and x + w <= box.right and y + h <= box.top
        except Exception: flash("That box does not fit on an unrotated page of this PDF."); return redirect(f"/doc/{i}")
        q("insert into placements values(?,?,?,?,?,?) on conflict(recipient_id) do update set page=excluded.page,x=excluded.x,y=excluded.y,w=excluded.w,h=excluded.h", r["id"], n, x, y, w, h)
        log(d, u["email"], f"signature_placed:{r['email']}:page{n}:{x},{y},{w},{h}"); return redirect(f"/doc/{i}")

    def finish(d):
        signed = q("select * from recipients where doc_id=? order by pos", d["id"]).fetchall()
        raw = get(d["path"])
        if sha(raw) != d["sha"]: abort(409)
        w = PdfWriter(clone_from=PdfReader(io.BytesIO(raw))); rest = []
        for r in signed:
            p = q("select * from placements where recipient_id=?", r["id"]).fetchone()
            if p: w.pages[p["page"] - 1].merge_page(overlay(w.pages[p["page"] - 1], r, p))
            else: rest.append(r)
        if rest: w.append(stamp(["Signature page (not Aadhaar eSign)"], rest))
        out = io.BytesIO(); w.write(out); put(d["path"] + ".signed", out.getvalue())
        final = sha(out.getvalue())
        c = PdfWriter(); c.append(stamp(["Completion certificate", f"Document {d['id']}: {d['title']}", f"Workflow: {d['mode']}",
            "Original SHA-256:", d["sha"], "Signed SHA-256:", final, f"Generated: {time.ctime()}"] +
            [f"{r['email']} signed {time.ctime(r['signed'])}" for r in signed])); out = io.BytesIO(); c.write(out); put(d["path"] + ".cert", out.getvalue())
        q("update docs set status='completed' where id=?", d["id"]); log(d, "system", "signing_completed")

    @app.get("/file/<int:i>/<kind>")
    def download(i, kind):
        if session.get("rid"):
            r = q("select * from recipients where id=?", session["rid"]).fetchone()
            if not r or r["doc_id"] != i or kind not in ("original", "signed"): abort(403)
            d = q("select * from docs where id=?", i).fetchone(); who = r["email"]
            if kind == "signed" and (r["status"] != "signed" or d["status"] != "completed"): abort(403)
        else: d, u = own(i); who = u["email"]
        ext = {"original": "", "signed": ".signed", "certificate": ".cert"}.get(kind)
        if ext is None or not exists(d["path"] + ext): abort(404)
        log(d, who, f"downloaded:{kind}")
        return send_file(io.BytesIO(get(d["path"] + ext)), mimetype="application/pdf", as_attachment=True, download_name=f"{kind}-{i}.pdf")

    @app.route("/s/<token>", methods=["GET", "POST"])
    def magic(token):
        r = q("select * from recipients where token=? and expires>? and status='pending'", sha(token.encode()), time.time()).fetchone()
        if not r:  # used link reached with Back: show this signer their status
            if session.get("rid"): return redirect("/sign")
            abort(404)
        if request.method == "GET": return page("confirm")
        if not q("update recipients set token=null where id=? and token=?", r["id"], r["token"]).rowcount: abort(404)
        session.clear(); session["rid"] = r["id"]; return redirect("/sign")

    @app.route("/sign", methods=["GET", "POST"])
    def sign():
        r = q("select doc_id from recipients where id=?", session.get("rid")).fetchone() or abort(403)
        with lock(1, r["doc_id"]): return do_sign()
    def do_sign():
        r = q("select * from recipients where id=?", session.get("rid")).fetchone() or abort(403)
        d = q("select * from docs where id=?", r["doc_id"]).fetchone()
        if r["status"] != "pending" or d["status"] not in OPEN or r["expires"] < time.time(): return page("done", r=r, d=d, at=r["signed"] and time.strftime("%d %b %Y, %H:%M UTC", time.gmtime(r["signed"])))
        if d["mode"] == "sequential" and q("select 1 from recipients where doc_id=? and pos<? and status!='signed'", d["id"], r["pos"]).fetchone(): abort(403)
        if demo and session.get("otp_ok") != r["id"]:
            if request.method == "POST" and request.form.get("otp"):
                if r["otp_tries"] < 5 and r["otp_expires"] and r["otp_expires"] > time.time():
                    q("update recipients set otp_tries=otp_tries+1 where id=?", r["id"])
                    if hmac.compare_digest(mac("otp", r["id"], request.form["otp"].strip()), r["otp_hash"]):
                        session["otp_ok"] = r["id"]; log(d, r["email"], "otp_verified:demo"); return redirect("/sign")
                flash("Wrong or expired code.")
            elif not r["otp_expires"] or r["otp_expires"] < time.time():
                code = f"{secrets.randbelow(10**6):06d}"
                q("update recipients set otp_hash=?,otp_expires=?,otp_tries=0 where id=?", mac("otp", r["id"], code), time.time() + 300, r["id"])
                print(f"DEMO OTP (no SMS sent) for {r['email']}: {code}", flush=True)
            return page("otp")
        if request.method == "GET": return page("sign", d=d, r=r, demo=demo)
        f = request.form
        if f.get("action") == "decline":
            q("update recipients set status='declined' where id=?", r["id"]); q("update docs set status='declined' where id=?", d["id"])
            log(d, r["email"], "declined"); return redirect("/sign")
        kind, sig = f.get("kind"), None
        try:
            if kind == "typed":
                sig = f["typed"].strip()[:60].encode("latin-1")
            elif kind == "mock" and demo and f["typed"].strip():
                sig = ("MOCK, not Aadhaar eSign: " + f["typed"].strip()[:40]).encode("latin-1")
            elif kind == "drawn" and f["drawn"].startswith("data:image/png;base64,") and len(f["drawn"]) < 400000:
                sig = base64.b64decode(f["drawn"].split(",")[1]); ImageReader(io.BytesIO(sig)).getRGBData()
        except Exception: sig = None
        if not sig or not f.get("consent"): flash("Provide a valid signature (typed: Latin letters) and consent."); return redirect("/sign")
        if q("update recipients set status='signed',sig=?,kind=?,signed=? where id=? and status='pending'", sig, kind, time.time(), r["id"]).rowcount:
            log(d, r["email"], f"signed:{kind}")
            nxt = q("select * from recipients where doc_id=? and status='pending' order by pos", d["id"]).fetchone()
            if not nxt: finish(d)
            else: q("update docs set status='partially_signed' where id=?", d["id"])
            if not nxt: pass
            elif d["mode"] == "sequential":
                log(d, "system", f"next_signer:{nxt['email']}")  # owner can reissue the link
                if os.getenv("SMTP_HOST"): invite(d, nxt, "system")
        return redirect("/sign")
    return app

if __name__ == "__main__":
    create_app().run(port=5000)
