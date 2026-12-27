"""Ověří, že Ollama dává totéž co model v PyTorchi (převod vah i slovníku). python shoda.py model.pt jméno"""
import sys, torch
from tokenizers import Tokenizer
import ulohy as u
from model import load
from test import ask
torch.set_num_threads(2)
m, _ = load(sys.argv[1]); m.eval(); tok = Tokenizer.from_file("tokenizer.json")
u.R.seed(5); same = 0
for g, _ in u.GENS:
    _, q, _, _ = u.sample(True, g)
    ids = tok.encode(f"<|user|>{q}<|ai|>").ids; n = len(ids); c = [[] for _ in m.blocks]
    with torch.no_grad():
        lo = m(torch.tensor([ids]), c)
        while len(ids) < 1400 and (i := lo[0, -1].argmax().item()) != 3:
            ids.append(i); lo = m(torch.tensor([[i]]), c, len(ids) - 1)
    a = tok.decode(ids[n:]).split("</think>")[-1].strip()
    b = ask(q, sys.argv[2])[1]
    same += a == b
    if a != b: print("LIŠÍ SE", q, "|", a[:100], "|", b[:100])
print(f"shodných {same}/{len(u.GENS)}")
