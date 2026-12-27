"""Trénink od náhodných vah, i po kouscích přes mnoho dní.

--hodin je celková délka tréninku sečtená přes všechna spuštění. Stav (váhy, optimizér, odtrénovaný čas)
se ukládá každých --ukladat minut, takže když spojení spadne (Colab), další spuštění naváže.
Rychlost učení: rozjezd, pak dlouho stejně, v posledních 15 % celkového času klesá (warmup-stable-decay).

Na dvou GPU (Kaggle T4 x2) se spouští přes torchrun, jinak se nic nemění:
    torchrun --nproc_per_node=2 trenuj.py --hodin 36 --out matikar.pt
Každá karta počítá svoji dávku, gradienty se průměrují, ukládá jen první proces.
"""
import argparse, math, multiprocessing as mp, os, time
import torch
import torch.nn.functional as f
from tokenizers import Tokenizer
import ulohy as u
from model import GPT, Cfg, load, save


def worker(q, seed, budget, ctx, tok_path):
    torch.set_num_threads(1)
    u.R.seed(seed)
    tok = Tokenizer.from_file(tok_path)
    while True:
        S = []
        for _ in range(2048):
            p, o = u.fmt(*u.sample()[1:])
            a, b = tok.encode(p).ids, tok.encode(o).ids
            if len(a) + len(b) <= ctx:
                S.append((a + b, len(a)))
        S.sort(key=lambda s: len(s[0]))  # podobně dlouhé k sobě = málo výplně
        batches, cur = [], []
        for s in S:
            if cur and len(s[0]) * (len(cur) + 1) > budget:
                batches.append(cur); cur = []
            cur.append(s)
        batches.append(cur)
        u.R.shuffle(batches)
        for B in batches:
            L = (max(len(s) for s, _ in B) + 15) // 16 * 16
            x = torch.zeros(len(B), L, dtype=torch.long)
            y = torch.full((len(B), L), -100)
            for i, (s, n) in enumerate(B):
                x[i, :len(s)] = torch.tensor(s)
                y[i, n - 1:len(s) - 1] = torch.tensor(s[n:])  # učí se jen myšlení a odpověď
            q.put((x.numpy(), y.numpy()))


def lr_k(done, total, step):
    warm = min(1, step / 300)
    frac = done / total
    return warm * (1 if frac < .85 else max(.03, (1 - frac) / .15))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--hodin", type=float, default=2, help="celková délka tréninku přes všechna spuštění")
    p.add_argument("--lr", type=float, default=1e-3, help="AdamW: slovník a normy")
    p.add_argument("--muon", type=float, default=.02, help="Muon: matice ve vrstvách, 0 = jen AdamW")
    p.add_argument("--budget", type=int, default=6144, help="tokenů v jedné dávce")
    p.add_argument("--dim", type=int, default=256)
    p.add_argument("--layers", type=int, default=4)
    p.add_argument("--heads", type=int, default=4)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--ukladat", type=float, default=10, help="po kolika minutách ukládat")
    p.add_argument("--amp", choices=["auto", "ne", "fp16", "bf16"], default="auto")
    p.add_argument("--tokenizer", default="tokenizer.json")
    p.add_argument("--znovu", action="store_true", help="začít od nuly, i když soubor existuje")
    p.add_argument("--out", default="model.pt")
    a = p.parse_args()
    if a.muon and not torch.cuda.is_available():
        print("na procesoru je Muon velmi pomalý (počítá v bfloat16), jedu jen s AdamW", flush=True)
        a.muon = 0
    if a.muon and not hasattr(torch.optim, "Muon"):
        print("tahle verze PyTorche nemá Muon, jedu jen s AdamW", flush=True)
        a.muon = 0
    # dvě a víc GPU přes torchrun: RANK nastaví torchrun sám
    rank = int(os.environ.get("RANK", -1))
    ddp = rank >= 0
    if ddp:
        import torch.distributed as dist
        loc = int(os.environ.get("LOCAL_RANK", 0))
        dist.init_process_group("nccl" if torch.cuda.is_available() else "gloo")
        if torch.cuda.is_available():
            torch.cuda.set_device(loc)
        dev = f"cuda:{loc}" if torch.cuda.is_available() else "cpu"
        hlavni = rank == 0
        svet = dist.get_world_size()
    else:
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        hlavni, svet, loc = True, 1, 0

    def rekni(*a, **k):
        if hlavni:
            print(*a, **k, flush=True)

    cap = torch.cuda.get_device_capability(loc) if dev.startswith("cuda") else (0, 0)
    amp = a.amp if a.amp != "auto" else "bf16" if cap >= (8, 0) else "fp16" if cap >= (7, 0) else "ne"
    dt = {"bf16": torch.bfloat16, "fp16": torch.float16}.get(amp)

    if os.path.exists(a.out) and not a.znovu:
        m, d = load(a.out, dev)
        rekni(f"pokračuji: krok {d['step']}, odtrénováno {d.get('secs', 0)/3600:.2f} h z {a.hodin} h")
    else:
        m, d = GPT(Cfg(dim=a.dim, layers=a.layers, heads=a.heads, ff=a.dim * 3)).to(dev), {"step": 0}
    n_par = sum(x.numel() for x in m.parameters())
    rekni(f"{dev} {torch.cuda.get_device_name(loc) if dev.startswith('cuda') else ''}, přesnost {amp}, {n_par/1e6:.2f} M parametrů"
          + (f", {svet} karty najednou (dávka je tím pádem {svet}x větší)" if ddp else ""))

    # Muon na matice uvnitř bloků, AdamW na slovník a normy
    mat = [x for n, x in m.named_parameters() if x.dim() > 1 and "blocks" in n] if a.muon else []
    ids = {id(x) for x in mat}
    opts = [torch.optim.AdamW([x for x in m.parameters() if id(x) not in ids], lr=a.lr, betas=(.9, .98), weight_decay=.01)]
    if mat:
        opts.append(torch.optim.Muon(mat, lr=a.muon, weight_decay=.01))
    if "opt" in d and len(d["opt"]) == len(opts):
        for o, z in zip(opts, d["opt"]):
            o.load_state_dict(z)
    base = [a.lr, a.muon]
    sc = torch.amp.GradScaler(enabled=amp == "fp16")

    dm = m
    if ddp:
        from torch.nn.parallel import DistributedDataParallel
        dm = DistributedDataParallel(m, device_ids=[loc] if dev.startswith("cuda") else None)

    q = mp.Queue(64)
    seed0 = int(time.time())
    for i in range(a.workers):
        mp.Process(target=worker, args=(q, (seed0 + 7919 * rank) * 100 + i, a.budget, m.c.ctx, a.tokenizer), daemon=True).start()

    total, secs = a.hodin * 3600, d.get("secs", 0.0)
    step, start = d["step"], d["step"]
    t_prev = last = saved = time.time()
    toks, acc = 0, []

    def checkpoint():
        save(m, a.out + ".tmp", step=step, secs=secs, opt=[o.state_dict() for o in opts])
        os.replace(a.out + ".tmp", a.out)

    # všechny procesy musí skončit ve stejném kroku a počítat se stejným lr, jinak by se čekalo na mrtvého
    stav = torch.zeros(2, device=dev)
    while True:
        if hlavni:
            stav[0], stav[1] = float(secs >= total), secs
        if ddp:
            dist.broadcast(stav, 0)
            secs = stav[1].item()
        if stav[0].item():
            break
        x, y = (torch.from_numpy(z).to(dev, non_blocking=True) for z in q.get())
        k = lr_k(secs, total, step - start + 1)
        for o, b in zip(opts, base):
            for g in o.param_groups:
                g["lr"] = b * k
        with torch.autocast(dev.split(":")[0], dt, enabled=dt is not None):
            lo = dm(x)
        loss = f.cross_entropy(lo.float().flatten(0, 1), y.flatten())
        sc.scale(loss).backward()
        sc.unscale_(opts[0])
        if len(opts) > 1:
            sc.unscale_(opts[1])
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1)
        for o in opts:
            sc.step(o)
        sc.update()
        m.zero_grad(set_to_none=True)
        step += 1; toks += x.numel(); acc.append(loss.detach())
        now = time.time()
        secs += now - t_prev; t_prev = now
        if step % 200 == 0:
            rekni(f"krok {step} loss {torch.stack(acc).mean().item():.4f} lr×{k:.2f} {svet*toks/(now-last):.0f} tok/s "
                  f"{secs/3600:.2f}/{a.hodin} h ({100*secs/total:.1f} %)")
            last, toks, acc = now, 0, []
        if now - saved > a.ukladat * 60:
            if hlavni:
                checkpoint()
            saved = now
    if hlavni:
        checkpoint()
    rekni(f"hotovo, krok {step}")
    if ddp:
        dist.destroy_process_group()
