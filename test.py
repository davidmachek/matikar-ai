"""Zkouška přes Ollamu na úlohách, které model při tréninku nikdy neviděl.
   python3 test.py [úloh na druh] [model, např. matikar-1.1-3.7M]"""
import json, sys, time, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import ulohy as u


def ask(q, model="matikar-1.1-3.7M"):
    r = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(
        {"model": model, "stream": False, "messages": [{"role": "user", "content": q}]}).encode(), {"Content-Type": "application/json"})
    m = json.load(urllib.request.urlopen(r, timeout=300))["message"]
    return m.get("thinking", ""), m["content"].strip()


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    model = sys.argv[2] if len(sys.argv) > 2 else "matikar-1.1-3.7M"
    u.R.seed(12345)
    S = [(g.__name__[2:], u.sample(True, g)) for g, _ in u.GENS for _ in range(n)]
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(lambda s: ask(s[1][1], model), S))
    ok, bad = defaultdict(int), []
    for (g, (_, q, t, a)), (th, an) in zip(S, out):
        ok[g] += an == a
        if an != a:
            bad.append((g, q, a, an, th))
    for g, _ in u.GENS:
        print(f"{g.__name__[2:]:12} {ok[g.__name__[2:]]}/{n}")
    print(f"CELKEM {sum(ok.values())}/{len(S)} = {100*sum(ok.values())/len(S):.1f} %  ({time.time()-t0:.0f} s)")
    json.dump(bad, open("chyby.log", "w"), ensure_ascii=False, indent=1)
    for b in bad[:12]:
        print("✗", b[0], "|", b[1], "| správně:", b[2], "| model:", b[3][:150])
