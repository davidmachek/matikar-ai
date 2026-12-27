"""Test přímo v PyTorchi (bez Ollamy), na úlohách, které model při tréninku neviděl.
   python test_pt.py model.pt [úloh na druh] [--ukaz]"""
import sys, time, torch
from collections import defaultdict
from tokenizers import Tokenizer
import ulohy as u
from model import load


@torch.no_grad()
def odpovez(m, tok, q, dev, maxlen=1400):
    ids = tok.encode(f"<|user|>{q}<|ai|>").ids
    n, c = len(ids), [[] for _ in m.blocks]
    lo = m(torch.tensor([ids], device=dev), c)
    while len(ids) < maxlen and (i := lo[0, -1].argmax().item()) != 3:
        ids.append(i)
        lo = m(torch.tensor([[i]], device=dev), c, len(ids) - 1)
    t = tok.decode(ids[n:])
    return t.split("</think>")[0].replace("<think>", "").strip(), t.split("</think>")[-1].strip()


if __name__ == "__main__":
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    m, d = load(sys.argv[1], dev); m.eval()
    n = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 10
    tok = Tokenizer.from_file("tokenizer.json")
    u.R.seed(12345)
    ok, t0 = defaultdict(int), time.time()
    for g, _ in u.GENS:
        for _ in range(n):
            _, q, _, a = u.sample(True, g)
            th, an = odpovez(m, tok, q, dev)
            ok[g.__name__] += an == a
            if "--ukaz" in sys.argv and an != a:
                print(f"  ✗ {q} | správně: {a} | model: {an[:120]}")
        print(f"{g.__name__[2:]:12} {ok[g.__name__]}/{n}", flush=True)
    tot = sum(ok.values())
    print(f"CELKEM {tot}/{n*len(u.GENS)} = {100*tot/(n*len(u.GENS)):.1f} %  (krok {d['step']}, {time.time()-t0:.0f} s)")
