"""Nezávislá kontrola: každý jednoduchý výpočet v myšlení přepočítá a ověří."""
import re
import sys
from fractions import Fraction as F
import ulohy as u

N = r"-?\d+(?:,\d+)?"
num = lambda s: F(s.replace(",", "."))
# jen samostatné rovnosti A op B = C (ne kus delšího výrazu)
PAT = re.compile(rf"(?<![\d,·+:/\-\w()=^²]) ?(-?\d+(?:,\d+)?)([+\-·])(\d+(?:,\d+)?)(\+1)?=({N})(?![\d/·x-z])")
u.R.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
bad = n = 0
for _ in range(150000):
    k, q, t, a = u.sample()
    for x, op, y, c, r in PAT.findall(t):
        x, y, r = num(x), num(y), num(r)
        v = (x + y if op == "+" else x - y if op == "-" else x * y) + bool(c)
        n += 1
        if v != r:
            bad += 1
            if bad < 6:
                print("CHYBA", q, "|", x, op, y, c, r)
    m = re.fullmatch(r"([a-z]) = (-?\d+(?:/\d+)?)", a)   # rovnice: dosazení zpět
    if m and k[0] == "l":
        # nejdřív pryč slova a osamocená neznámá ("kolik je x", ", x=?", "najdi x:"), zbyde rovnice
        z = re.sub(r"[^\W\d_]{2,}", " ", re.sub(r"najdi [a-z]\s*:", " ", q.lower()))
        z = re.sub(r"\s*([+\-=*/:()·×])\s*", r"\1", z)
        z = re.search(r"[^\s,]+=[^\s,?]+", z)[0].strip(":.")
        L, P = z.split("=")
        ev = lambda s: eval(re.sub(r"(\d+)", r"F(\1)", re.sub(r"(?<=\d)(?=[a-z(])", "*", s.strip(":.").replace(":", "/").replace("×", "*").replace("·", "*"))), {"F": F, m[1]: F(m[2])})
        n += 1
        if ev(L) != ev(P):
            bad += 1
            print("CHYBA rovnice", q, a)
print(f"zkontrolováno {n} výpočtů, chyb {bad}")
raise SystemExit(bool(bad))
