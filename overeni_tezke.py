"""Nezávislé ověření výsledků těžkých úloh: SymPy a hrubá síla. python3 overeni_tezke.py [seed]"""
import re, sys
from itertools import combinations, permutations, product
from collections import Counter
import sympy as sp
import ulohy as u

x = sp.Symbol("x")
def P(s):
    s = s.replace("²", "^2").replace("³", "^3").replace("^", "**").replace("∫", "")
    return sp.sympify(re.sub(r"(?<=[\d)])(?=[x(])", "*", s), rational=True)
nums = lambda s: [sp.Rational(t.replace(",", ".")) for t in re.findall(r"-?\d+(?:,\d+)?(?:/\d+)?", s)]

def good(k, q, a):
    if k[:2] == "dx":
        s, _, pt = k[2:].partition("@")
        d = sp.diff(P(s), x)
        return d.subs(x, int(pt)) == nums(a.split("=")[1])[0] if pt else sp.expand(d - P(a.split("= ")[1])) == 0
    if k[0] == "I":
        s = k[1:].split(",")
        if len(s) == 3:
            return sp.integrate(P(s[0]), (x, int(s[1]), int(s[2]))) == nums(a)[0]
        return sp.expand(sp.diff(P(a.split("= ")[1].replace(" + C", "")), x) - P(s[0])) == 0
    if k[0] == "X":
        e = P(k[1:]); h, v = nums(a)
        c = sp.diff(e, x, 2)
        return sp.diff(e, x).subs(x, h) == 0 and e.subs(x, h) == v and ("Minimum" in a) == (c > 0)
    if k[0] == "N":
        A, b, o, c = k[1:].split(","); A, b, c = int(A), int(b), int(c)
        cmp = {"<": lambda p, q: p < q, ">": lambda p, q: p > q, "≤": lambda p, q: p <= q, "≥": lambda p, q: p >= q}
        _, o2, v = a.split()
        return all(cmp[o](A * t + b, c) == cmp[o2](t, int(v)) for t in range(-40, 41))
    if k[:2] == "C!": return sp.factorial(int(k[2:])) == nums(a)[-1]
    if k[:2] in ("CV", "CK"):
        n, m = map(int, k[2:].split(","))
        return (sum(1 for _ in (permutations if k[1] == "V" else combinations)(range(n), m))) == nums(a)[0]
    if k[0] == "R":
        n = int(k[1:])
        return nums(a)[1] == sum(n % d == 0 for d in range(1, n + 1)) if "dělitel" in a else sp.prod(nums(a.split("=")[1])) == n and all(sp.isprime(p) for p in nums(a.split("=")[1]))
    if k[:2] == "H2":
        s = int(k[2:]); return sp.Rational(sum(i + j == s for i, j in product(range(1, 7), repeat=2)), 36) == nums(a)[0]
    v = list(map(int, re.findall(r"-?\d+", k[2:] if k[0] == "H" else k[1:])))
    if k[0] == "D":
        A, b, c = v; e = A * x**2 + b * x + c
        if "nemá" in a: return b * b - 4 * A * c < 0
        m = re.fullmatch(r"x = \((-?\d+) ± √(\d+)\)/\(?(-?\d+)\)?", a)
        R = {(int(m[1]) + z * sp.sqrt(int(m[2]))) / int(m[3]) for z in (1, -1)} if m else set(nums(a))
        return R == set(sp.roots(e, x))
    if k[0] == "S":
        X, Y = nums(a); return v[0] * X + v[1] * Y == v[2] and v[3] * X + v[4] * Y == v[5]
    if k[0] == "L": return v[0] ** nums(a)[-1] == nums(a)[1]
    if k[0] == "E": return v[0] ** (v[1] * nums(a)[0] + v[2]) == v[0] ** v[3]
    if k[0] == "G": return nums(a)[-1] == (sp.igcd if "NSD" in a else sp.ilcm)(*v)
    if k[0] == "M":
        r = 1
        for _ in range(v[1]): r = r * v[0] % v[2]
        return r == nums(a)[0]
    if k[0] == "U" and len(v) == 2: return sum(range(1, v[1] + 1)) == nums(a)[0]
    if k[0] == "U": return sum(v[0] + i * v[1] for i in range(v[2])) == nums(a)[0]
    if k[:2] == "H0": A, b = nums(a); return A + b == v[0] and A * b == v[1]
    if k[:2] == "H1": return 1 / (sp.Rational(1, v[0]) + sp.Rational(1, v[1])) == nums(a)[0]
    if k[:2] == "H3": return sp.Rational(314, 100) * v[0] ** 2 * v[1] == nums(a)[0]
    if k[0] == "@":   # dialog s opravou: ověřím konečnou (opravenou) odpověď
        w = list(map(int, re.findall(r"-?\d+", k[2:])))
        if k[1] == "r": A, b, c = w; return sp.Rational(c - b, A) == nums(a)[0]
        if k[1] == "e": A, b, c = w; return A + b * c == nums(a)[-1]
        if k[1] == "o": return w[0] ** 2 == nums(a)[0]
        if k[1] == "p": return sp.Rational(w[0] * w[1], 100) == nums(a)[-1]
    raise KeyError(k)

u.R.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
C, bad = Counter(), 0
for g, _ in u.HARD + [(u.g_oprava, 0)]:
    for _ in range(500):
        k, q, t, a = u.sample(gen=g)
        C[g.__name__] += 1
        try: ok = good(k, q, a)
        except Exception as e: ok = False; print(repr(e))
        if not ok:
            bad += 1
            if bad < 8: print("CHYBA", k, "|", q, "|", a)
print(f"ověřeno {sum(C.values())} úloh, chyb {bad}")
