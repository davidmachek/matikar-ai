"""Zeptej se modelu přímo v PyTorchi:  python zkus.py model.pt "x+1=2 x+0=?" ["další otázka" ...]"""
import sys, torch
from tokenizers import Tokenizer
from model import load
from test_pt import odpovez
dev = "cuda" if torch.cuda.is_available() else "cpu"
m, _ = load(sys.argv[1], dev); m.eval()
tok = Tokenizer.from_file("tokenizer.json")
for q in sys.argv[2:]:
    th, an = odpovez(m, tok, q, dev)
    print(f"### {q}\n{th}\n=> {an}\n")
