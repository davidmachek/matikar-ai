"""Transformer (architektura Llama) napsaný od nuly v čistém PyTorchi."""
from dataclasses import dataclass, asdict

import torch
import torch.nn as nn
import torch.nn.functional as f


@dataclass
class Cfg:
    vocab: int = 1024
    dim: int = 256
    layers: int = 6
    heads: int = 4
    ff: int = 768
    ctx: int = 1536
    theta: float = 10000.0
    eps: float = 1e-5


class RMSNorm(nn.Module):
    def __init__(s, d, eps):
        super().__init__()
        s.weight, s.eps = nn.Parameter(torch.ones(d)), eps

    def forward(s, x):
        y = x.float()
        return (y * torch.rsqrt(y.pow(2).mean(-1, keepdim=True) + s.eps) * s.weight).type_as(x)


def rope(x, cos, sin):  # sousední dvojice = konvence llama.cpp pro "llama"
    a, b = x[..., 0::2], x[..., 1::2]
    return torch.stack((a * cos - b * sin, a * sin + b * cos), -1).flatten(-2).type_as(x)


class Block(nn.Module):
    def __init__(s, c):
        super().__init__()
        s.h = c.heads
        s.n1, s.n2 = RMSNorm(c.dim, c.eps), RMSNorm(c.dim, c.eps)
        L = lambda a, b: nn.Linear(a, b, bias=False)
        s.q, s.k, s.v, s.o = (L(c.dim, c.dim) for _ in range(4))
        s.gate, s.up, s.down = L(c.dim, c.ff), L(c.dim, c.ff), L(c.ff, c.dim)

    def forward(s, x, cos, sin, cache=None):
        B, T, D = x.shape
        y = s.n1(x)
        q, k, v = (l(y).view(B, T, s.h, -1).transpose(1, 2) for l in (s.q, s.k, s.v))
        q, k = rope(q, cos, sin), rope(k, cos, sin)
        if cache is not None:
            if cache:
                k, v = torch.cat((cache[0], k), 2), torch.cat((cache[1], v), 2)
            cache[:] = [k, v]
        y = f.scaled_dot_product_attention(q, k, v, is_causal=T > 1)
        x = x + s.o(y.transpose(1, 2).reshape(B, T, D))
        y = s.n2(x)
        return x + s.down(f.silu(s.gate(y)) * s.up(y))


class GPT(nn.Module):
    def __init__(s, c):
        super().__init__()
        s.c = c
        s.emb = nn.Embedding(c.vocab, c.dim)
        s.blocks = nn.ModuleList(Block(c) for _ in range(c.layers))
        s.norm = RMSNorm(c.dim, c.eps)
        d = c.dim // c.heads
        fr = torch.outer(torch.arange(c.ctx).float(), c.theta ** (-torch.arange(0, d, 2).float() / d))
        s.register_buffer("cos", fr.cos(), persistent=False)
        s.register_buffer("sin", fr.sin(), persistent=False)
        for n, p in s.named_parameters():  # náhodný začátek
            if p.dim() == 2:
                nn.init.normal_(p, 0, .02 / (2 * c.layers) ** .5 if n.endswith(("o.weight", "down.weight")) else .02)

    def forward(s, ids, cache=None, pos=0):
        x = s.emb(ids)
        T = ids.shape[1]
        for i, b in enumerate(s.blocks):
            x = b(x, s.cos[pos:pos + T], s.sin[pos:pos + T], cache[i] if cache is not None else None)
        return s.norm(x) @ s.emb.weight.T  # sdílený slovník na vstupu i výstupu


def save(m, path, **extra):
    torch.save({"cfg": asdict(m.c), "model": m.state_dict(), **extra}, path)


def load(path, dev="cpu"):
    d = torch.load(path, map_location=dev, weights_only=True)
    m = GPT(Cfg(**d["cfg"])).to(dev)
    m.load_state_dict(d["model"])
    return m, d
