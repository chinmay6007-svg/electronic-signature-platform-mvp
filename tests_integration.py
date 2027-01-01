"""Real PostgreSQL + Redis + 4 Gunicorn workers. Needs server on :8088."""
import io, re, sys, requests
from concurrent.futures import ThreadPoolExecutor
from test_app import pdf
B = "http://127.0.0.1:8088"
def post(s, url, **kw):
    csrf = re.search(r'name=csrf value="(\w+)"', s.get(B + "/").text)
    data = kw.pop("data", {}); data["csrf"] = csrf[1]
    return s.post(B + url, data=data, **kw)
o = requests.Session()
post(o, "/", data={"action": "register", "email": "int@x.com", "password": "long-password-1"})
doc = post(o, "/upload", data={"title": "C"}, files={"pdf": ("a.pdf", pdf())}).url.rsplit("/", 1)[1]
r = post(o, f"/doc/{doc}", data={"mode": "parallel", "people": "\n".join(f"P{i}, p{i}@x.com" for i in range(8))})
people = []
for token in re.findall(r"/s/([\w-]+)", r.text):
    s = requests.Session(); csrf = re.search(r'value="(\w+)"', s.get(f"{B}/s/{token}").text)[1]
    s.post(f"{B}/s/{token}", data={"csrf": csrf}, allow_redirects=False); people.append((s, re.search(r'name=csrf value="(\w+)"', s.get(B + "/sign").text)[1]))
with ThreadPoolExecutor(8) as ex:
    print("statuses", sorted({r.status_code for r in ex.map(lambda p: p[0].post(B + "/sign", data={"csrf": p[1], "kind": "typed", "typed": "S", "consent": "1"}), people)}))
page = o.get(f"{B}/doc/{doc}").text
print("signers", len(people), "completions", page.count("signing_completed"), "intact", "Audit chain: intact" in page)
codes = [requests.get(B + "/api/v1/documents").status_code for _ in range(61)]
print("shared limit", codes.count(401), codes.count(429), requests.get(B + "/ready").json())
