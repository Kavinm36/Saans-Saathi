"""G2 acceptance tests against the deployed /ask. Usage: python g2_accept.py <API>"""
import json
import re
import sys
import time
import urllib.request

API = sys.argv[1].rstrip("/")


def ask(question: str) -> tuple[dict, float]:
    req = urllib.request.Request(f"{API}/ask", json.dumps({"question": question, "lang": "auto"}).encode(),
                                 {"Content-Type": "application/json"})
    start = time.time()
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read()), time.time() - start


def status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def show(name: str, d: dict, ok: bool, extra: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {name}: mode={d['mode']} lang={d['lang']} {extra}")
    print("      answer:", d["answer"][:220].replace("\n", " "))
    for c in d["citations"]:
        print(f"      cite: {c['order_no']} | {c['date']} | p.{c['page']} | {c['url'].split('?')[0]}")


results = []
d, _ = ask("Which classes go hybrid under Stage III?")
code = status(d["citations"][0]["url"]) if d["citations"] else None
ok = d["mode"] == "rag" and len(d["citations"]) >= 1 and code == 200
show("English -> rag + citation, presigned GET 200", d, ok, f"GET={code}")
results.append(ok)

d, _ = ask("क्या ग्रैप 3 में निर्माण कार्य पर रोक है?")
ok = d["lang"] == "hi" and bool(re.search("[ऀ-ॿ]", d["answer"])) and len(d["citations"]) >= 1
show("Hindi -> Devanagari answer + citation", d, ok)
results.append(ok)

d, _ = ask("Does GRAP apply in Bengaluru?")
ok = d["mode"] == "declined"
show("Bengaluru -> declined", d, ok)
results.append(ok)

d, _ = ask("Can I drive my BS-IV diesel car in Delhi today?")
ok = d["mode"] == "rules"
show("Vehicle -> rules", d, ok)
results.append(ok)

times = []
for q in ["Is construction allowed in Stage III?", "What AQI range is Stage II?", "Who issues GRAP orders?",
          "Can colleges hold physical classes under Stage IV?", "Mining activities under Stage III?"]:
    times.append(ask(q)[1])
times.sort()
p95 = times[-1]  # 95th percentile of 5 samples is the maximum
ok = p95 < 10
print(f"{'PASS' if ok else 'FAIL'}  p95 latency of 5 calls < 10 s: timings={[round(t, 2) for t in times]} p95={p95:.2f}s")
results.append(ok)
print(f"{sum(results)}/{len(results)} G2 acceptance tests passed")
sys.exit(0 if all(results) else 1)
