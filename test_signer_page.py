import io, re
from reportlab.pdfgen import canvas
from app import create_app

def post(c, url, **data):
    c.get("/")
    with c.session_transaction() as s: token = s["csrf"]
    return c.post(url, data=dict(csrf=token, **data), follow_redirects=True)

def test_confirmation_back_and_download(tmp_path):
    app = create_app(tmp_path, "k" * 32, dev=True, database_url=f"sqlite:///{tmp_path / 't.db'}")
    owner, signer = app.test_client(), app.test_client()
    post(owner, "/", email="a@x.com", password="p" * 12, org="O", action="register")
    b = io.BytesIO(); k = canvas.Canvas(b); k.drawString(9, 9, "x"); k.save()
    doc = post(owner, "/upload", title="T", pdf=(io.BytesIO(b.getvalue()), "a.pdf")).request.path
    link = re.search(r"/s/[\w-]+", post(owner, doc, people="Asha, s@x.com", mode="sequential").get_data(as_text=True))[0]
    post(signer, link)
    done = post(signer, "/sign", kind="typed", typed="Asha", consent="1").get_data(as_text=True)
    assert "Signature received" in done and "Asha" in done and "Download signed PDF" in done
    assert "Signature received" in signer.get(link, follow_redirects=True).get_data(as_text=True)
    assert signer.get(doc.replace("doc", "file") + "/signed").status_code == 200
    assert signer.get(doc.replace("doc", "file") + "/certificate").status_code == 403
    assert app.test_client().get(link).status_code == 404
