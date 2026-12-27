"""Otestuje všechny matikáře naráz na úlohách, které při tréninku neviděli.

    .venv/bin/python benchmark.py              # 100 úloh, všechny matikar-*.pt
    .venv/bin/python benchmark.py 500          # víc úloh = přesnější výsledek
    .venv/bin/python benchmark.py 100 model.pt # jen vybrané modely

Generuje dávkově na grafice. V jedné dávce jsou jen úlohy se stejně dlouhým zadáním:
model nemá masku, takže výplň by četl jako obsah. Dávka proto dává přesně stejné
odpovědi jako generování po jedné, jen 2,5x rychleji.
"""
import glob
import sys
import time
from collections import defaultdict

import torch
from tokenizers import Tokenizer

import ulohy as u
from model import load

EOS, MAX = 3, 1200
dev = "cuda" if torch.cuda.is_available() else "cpu"
tok = Tokenizer.from_file("tokenizer.json")
DRUHY = [g.__name__[2:] for g, _ in u.GENS]


def ulohy(n, seed=777):
    """n úloh, pro každý model úplně stejných"""
    u.R.seed(seed)
    out = []
    for i in range(n):
        g = u.GENS[i % len(u.GENS)][0]
        _, q, _, a = u.sample(True, g)
        out.append((g.__name__[2:], q, a))
    return out


@torch.no_grad()
def bezi(m, U, dav=64):
    out = [None] * len(U)
    podle_delky = defaultdict(list)
    zadani = []
    for i, (_, q, _) in enumerate(U):
        ids = tok.encode(f"<|user|>{q}<|ai|>").ids
        zadani.append(ids)
        podle_delky[len(ids)].append(i)
    for L, idx in sorted(podle_delky.items()):
        for s in range(0, len(idx), dav):
            part = idx[s:s + dav]
            x = torch.tensor([zadani[i] for i in part], device=dev)
            cache = [[] for _ in m.blocks]
            lo = m(x, cache)
            ziv = torch.ones(len(part), dtype=torch.bool, device=dev)
            vys = [[] for _ in part]
            for t in range(MAX):
                nxt = lo[:, -1].argmax(-1)
                ziv &= nxt != EOS
                if not ziv.any():
                    break
                for j, v in zip(ziv.nonzero().flatten().tolist(), nxt[ziv].tolist()):
                    vys[j].append(v)
                lo = m(nxt[:, None], cache, L + t)
            for j, i in enumerate(part):
                out[i] = tok.decode(vys[j]).split("</think>")[-1].strip()
    return out


def pct(k, n):
    return f"{100*k/n:.1f} %".replace(".", ",")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 100
    files = [x for x in sys.argv[1:] if x.endswith(".pt")] or sorted(glob.glob("matikar-*.pt"))
    if not files:
        sys.exit("žádný model: v této složce nejsou soubory matikar-*.pt")
    U = ulohy(n)
    print(f"{n} úloh z {len(DRUHY)} druhů, {len(files)} modelů, zařízení {dev}\n", flush=True)

    R, chyby = {}, {}
    for f in files:
        m, d = load(f, dev)
        m.eval()
        npar = sum(p.numel() for p in m.parameters())
        t0 = time.time()
        odp = bezi(m, U)
        ok, poc = defaultdict(int), defaultdict(int)
        for (g, q, a), o in zip(U, odp):
            poc[g] += 1
            ok[g] += o == a
        tot = sum(ok.values())
        R[f] = (tot, npar, ok, poc, d["step"])
        chyby[f] = [(q, a, o) for (g, q, a), o in zip(U, odp) if o != a]
        jm = f.removeprefix("matikar-").removesuffix(".pt")
        print(f"{jm:14} {npar:>10,} parametrů   {tot:>4} správně z {n} = {pct(tot, n):>7}   ({time.time()-t0:.0f} s, krok {d['step']})", flush=True)
        del m
        if dev == "cuda":
            torch.cuda.empty_cache()

    print("\n=== POŘADÍ ===")
    for i, (f, (tot, npar, *_)) in enumerate(sorted(R.items(), key=lambda x: -x[1][0]), 1):
        print(f"{i}. {f.removeprefix('matikar-').removesuffix('.pt'):14} {tot:>4}/{n} = {pct(tot, n):>7}   {npar:>10,} parametrů")

    best = max(R, key=lambda f: R[f][0])
    tot, npar, ok, poc, step = R[best]
    print(f"\nNEJLEPŠÍ: {best.removeprefix('matikar-').removesuffix('.pt')}  ({tot}/{n} = {pct(tot, n)})")
    print("  bez chyby:", ", ".join(f"{k} {ok[k]}/{poc[k]}" for k in DRUHY if poc[k] and ok[k] == poc[k]) or "žádný druh")
    print("  slabé:", ", ".join(f"{k} {ok[k]}/{poc[k]}" for k in DRUHY if poc[k] and ok[k] * 2 <= poc[k]) or "žádné")
    print("  ukázka chyb:")
    for q, a, o in chyby[best][:5]:
        print(f"    {q}\n      správně: {a}\n      model:   {o[:90]}")

    with open("benchmark.csv", "w") as fh:
        fh.write("model,parametru,krok,spravne,uloh,uspesnost_%," + ",".join(DRUHY) + "\n")
        for f, (tot, npar, ok, poc, step) in R.items():
            fh.write(f"{f},{npar},{step},{tot},{n},{100*tot/n:.1f}," + ",".join(f"{ok[k]}/{poc[k]}" for k in DRUHY) + "\n")
    print("\npodrobnosti po druzích: benchmark.csv")


if __name__ == "__main__":
    main()
