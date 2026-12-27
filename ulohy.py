"""Generátor úloh: každá úloha = (klíč, otázka, myšlení, odpověď).

Všechno počítá Python přesně (celá čísla / zlomky), takže model se učí jen ze
správných postupů. Klíč slouží k oddělení testovacích úloh od trénovacích.
"""
import random
import re
import unicodedata
import zlib
from fractions import Fraction as F
from math import gcd, isqrt

R = random.Random()


def ri(a, b):
    return R.randint(a, b)


def ch(*a):
    return R.choice(a)


def cz(v):
    """Číslo česky: desetinná čárka, bez zbytečných nul."""
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    for d in range(1, 7):
        n = v * 10**d
        if n.denominator == 1:
            s = str(abs(n.numerator)).rjust(d + 1, "0")
            return ("-" if v < 0 else "") + s[:-d] + "," + s[-d:]
    return f"{v.numerator}/{v.denominator}"


# ---------- základní počty rozepsané jako na papíře ----------
def add(a, b):
    if a < 100 and b < 100:
        return f"{a}+{b}={a+b}"
    A, B = str(a)[::-1], str(b)[::-1]
    c, out, n = 0, [], max(len(A), len(B))
    for i in range(n):
        x = int(A[i]) if i < len(A) else 0
        y = int(B[i]) if i < len(B) else 0
        s = x + y + c
        t = f"{x}+{y}" + ("+1" if c else "") + f"={s}"
        c = s // 10
        if c and i < n - 1:
            t += f", píšu {s%10}, držím 1"
        out.append(t)
    return f"{a}+{b} pod sebou: " + "; ".join(out) + f"; takže {a}+{b}={a+b}"


def sub(a, b):
    """a-b, zvládne i záporný výsledek"""
    if a < b:
        return f"{a}-{b}: {b} je větší, vyjde to záporně, otočím to: {sub(b, a)}, takže {a}-{b}={a-b}"
    if a < 100:
        return f"{a}-{b}={a-b}"
    A, B = str(a)[::-1], str(b)[::-1]
    c, out = 0, []
    for i in range(len(A)):
        x = int(A[i])
        y = (int(B[i]) if i < len(B) else 0) + c
        if x < y:
            out.append(f"{x}-{y} nejde, půjčím si: {x+10}-{y}={x+10-y}")
            c = 1
        else:
            out.append(f"{x}-{y}={x-y}")
            c = 0
    return f"{a}-{b} pod sebou: " + "; ".join(out) + f"; takže {a}-{b}={a-b}"


def mul1(a, d):
    c, out, s = 0, [], str(a)[::-1]
    for i, x in enumerate(s):
        p = int(x) * d
        t = f"{x}·{d}={p}"
        if c:
            t += f", +{c}={p+c}"
        p += c
        c = p // 10
        if c and i < len(s) - 1:
            t += f", píšu {p%10}, držím {c}"
        out.append(t)
    return f"{a}·{d}: " + "; ".join(out) + f"; takže {a}·{d}={a*d}"


def mul(a, b):
    if (a <= 12 and b <= 12) or a < 2 or b < 2:
        return f"{a}·{b}={a*b}"
    x, y = (a, b) if a >= b else (b, a)
    if y < 10:
        return mul1(x, y)
    if y == 10 or y == 100:
        return f"{x}·{y}={x*y}"
    parts = [(int(d), 10 ** (len(str(y)) - 1 - i)) for i, d in enumerate(str(y)) if d != "0"]
    if len(parts) == 1:
        d, p = parts[0]
        return f"{x}·{y} je {x}·{d}·{p}; {mul1(x, d)}; krát {p} je {x*y}"
    t = f"{x}·{y} rozložím na " + "+".join(f"{x}·{d*p}" for d, p in parts)
    acc = None
    for d, p in parts:
        t += f"\n{mul1(x, d) if d > 1 else f'{x}·1={x}'}" + (f", krát {p} je {x*d*p}" if p > 1 else "")
        if acc is None:
            acc = x * d * p
        else:
            t += f"\n{add(acc, x*d*p)}"
            acc += x * d * p
    return t


def div(a, b):
    """celočíselné dělení, a>=0; vrací text"""
    if b == 1 or (a <= 100 and b <= 10 and a % b == 0):
        return f"{a}:{b}={a//b}"
    s, out, r, started = str(a), [], 0, False
    for i, d in enumerate(s):
        cur = r * 10 + int(d)
        if cur < b and not started and i < len(s) - 1:
            r = cur
            continue
        started = True
        q = cur // b
        r = cur - q * b
        out.append(f"{b} se do {cur} vejde {q}krát, {q}·{b}={q*b}, zbývá {r}")
    return f"{a}:{b} postupně: " + "; ".join(out) + f"; takže {a}:{b}={a//b}" + (f" zbytek {r}" if r else "")


def sadd(a, b):
    """součet se znaménky"""
    if a >= 0 and b >= 0:
        return add(a, b)
    if a >= 0:
        return sub(a, -b)
    if b >= 0:
        t = f"{a}+{b} je {b}-{-a}"
        return t + f"; {sub(b, -a)}" if b >= 100 or -a >= 100 or b < -a else f"{t}={a+b}"
    return f"{a}-{-b}: obě záporná, sečtu je: {add(-a, -b)}, takže {a+b}"


def sdiv(c, a):
    """c:a přesně se znaménkem; výsledek zlomek nebo celé číslo"""
    sg = (c < 0) != (a < 0) and c != 0
    x, y = abs(c), abs(a)
    if x % y == 0:
        t = div(x, y)
        if c < 0 or a < 0:
            t += f", znaménka {'různá, výsledek je záporný' if sg else 'stejná nebo nula, výsledek je kladný'}: {c//a}"
        return t
    g = gcd(x, y)
    v = F(c, a)
    t = f"{x}:{y} nevyjde celé"
    if g > 1:
        t += f", zkrátím to číslem {g}"
    return t + f", takže {frac(v)}"


def frac(v):
    v = F(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def sg(n, first=False):
    """znaménkový člen"""
    return str(n) if first else (f"+{n}" if n >= 0 else str(n))


def lin(a, b, v="x"):
    s = {1: v, -1: "-" + v}.get(a, f"{a}{v}")
    return s + (sg(b) if b else "")


def V():
    return R.choices("xyabzn", [60, 15, 8, 5, 6, 6])[0]


def solve_q(eq):
    return ch(eq, eq, eq, f"vyřeš {eq}", f"vyřeš rovnici {eq}", f"vypočítej {eq}", f"spočítej rovnici {eq}",
              f"řeš {eq}", f"kolik je neznámá: {eq}", f"mám rovnici {eq}", f"{eq} kolik je neznámá", f"{eq}, vyřeš", f"najdi řešení {eq}", f"{eq} výsledek", f"jak vyřešit {eq}", f"vyřeš prosím {eq}", f"rovnice {eq}")


def calc_q(e):
    return ch(f"{e}", f"{e}=", f"{e}=?", f"{e} = ?", f"kolik je {e}", f"kolik je {e}?", f"vypočítej {e}",
              f"spočítej {e}", f"spočti {e}", f"vypočti {e}=", f"vyřeš {e}", f"kolik to je {e}", f"{e} výsledek", f"výsledek {e}", f"řekni mi {e}", f"příklad {e}")


# ---------- chytré uvažování: odhad, zkouška, hledání chyby, oprava ----------
ZNOVU = ("Udělám to znovu a pořádně:", "Tak jinak, pěkně krok za krokem:", "Zkusím to správně:",
         "Vrátím se na začátek a udělám to poctivě:", "Opravím to:", "Takhle to nejde, znovu:")


def okolo(n):
    """zaokrouhlení na jednu platnou cifru, pro hrubý odhad"""
    n = int(n)
    if abs(n) < 20:
        return n
    k = 10 ** (len(str(abs(n))) - 1)
    return int(round(n / k)) * k


def mysli(t, rozbor=None, odhad=None, pokus=(), zk=None, jinak=None, smysl=None):
    """Složí myšlení z dílů, každý se přidá jen někdy, ať model umí uvažovat krátce i důkladně.

    pokus = ((špatný postup, proč neprojde), ...) – první pokus, který zkouška shodí, a pak oprava.
    Ve špatném pokusu je aritmetika vždycky správná, chybná je jen metoda (pořadí operací,
    znaménko při přesunu, zapomenutý krok), takže se model nikdy neučí špatný výpočet.
    """
    o = []
    if rozbor and R.random() < .4:
        o.append(rozbor)
    if odhad and R.random() < .45:
        o.append("Hrubý odhad: " + odhad)
    if pokus and R.random() < .3:
        for pok, proc in pokus[:2 if len(pokus) > 1 and R.random() < .25 else 1]:
            o += [pok, proc]
        o.append(ch(*ZNOVU))
    o.append(t)
    if jinak and R.random() < .35:
        o.append("Ověřím si to ještě jinak: " + jinak)
    if zk and R.random() < .8:
        o.append("Zkouška: " + zk)
    if smysl and R.random() < .4:
        o.append(smysl)
    return "\n".join(o)


# ---------- jednotlivé druhy úloh ----------
def scale():
    return ch(10, 20, 100, 100, 1000)


def g_add():
    m = scale()
    a, b = ri(0, m), ri(0, m)
    A, B = okolo(a), okolo(b)
    t = mysli(f"Mám sečíst dvě čísla.\n{add(a, b)}",
              odhad=f"{a} je asi {A} a {b} asi {B}, {A}+{B}={A+B}, takže to vyjde kolem {A+B}." if a > 20 and b > 20 else None,
              zk=f"odečtu {b} zpátky a musí zbýt {a}: {sub(a+b, b)}. Sedí." if b else None,
              smysl=f"Součet je větší než obě čísla, {a+b} je víc než {a} i {b}. Dává to smysl." if a and b else None)
    return f"a{min(a,b)},{max(a,b)}", ch(calc_q(f"{a}+{b}"), f"kolik je {a} plus {b}", f"sečti {a} a {b}"), t, f"{a}+{b} = {a+b}"


def g_sub():
    m = scale()
    a, b = ri(0, m), ri(0, m)
    if a < b and R.random() < .6:
        a, b = b, a
    A, B = okolo(a), okolo(b)
    t = mysli(f"Mám odečítat.\n{sub(a, b)}",
              odhad=f"{a} je asi {A} a {b} asi {B}, {A}-{B}={A-B}, takže to bude kolem {A-B}." if a > 20 and b > 20 and A >= B else None,
              zk=f"přičtu {b} zpátky a musí vyjít {a}: {add(a-b, b)}. Sedí." if b and a >= b else None,
              smysl=f"Odčítám, takže výsledek musí být menší než {a}, a {a-b} opravdu je. Dobře." if b and a >= b else
                    (f"Odčítám větší číslo od menšího, výsledek musí být záporný, a {a-b} je. Dobře." if a < b else None))
    return f"s{a},{b}", ch(calc_q(f"{a}-{b}"), f"kolik je {a} mínus {b}", f"odečti {b} od {a}"), t, f"{a}-{b} = {a-b}"


def g_mul():
    a, b = ch((ri(0, 12), ri(0, 12)), (ri(10, 99), ri(2, 9)), (ri(10, 99), ri(10, 99)), (ri(100, 999), ri(2, 9)), (ri(100, 999), ri(10, 99)))
    if R.random() < .3:
        a, b = b, a
    A = okolo(a)
    pokus = ()
    if a >= 10 and b >= 10:  # typická chyba: roznásobím jen desítky s desítkami a jednotky s jednotkami
        da, ja, db, jb = a // 10 * 10, a % 10, b // 10 * 10, b % 10
        if ja and jb:
            pokus = ((f"Honem bych to vzal po částech: {da}·{db}={da*db} a {ja}·{jb}={ja*jb}, dohromady {add(da*db, ja*jb)}.",
                      f"Jenže takhle mi chybí kříže {da}·{jb} a {ja}·{db}. Při roznásobení musí jít každá část s každou, tenhle výsledek je moc malý."),)
    t = mysli(f"Mám násobit.\n{mul(a, b)}",
              odhad=f"{a} je asi {A}, {A}·{b}={A*b}, takže čekám něco kolem {A*b}." if a >= 20 and b >= 2 else None,
              pokus=pokus,
              zk=f"vydělím zpátky číslem {min(a, b)} a musí vyjít {max(a, b)}: {div(a*b, min(a, b))}. Sedí." if min(a, b) >= 2 else None,
              smysl=f"Obě čísla jsou větší než 1, takže součin musí být větší než obě, a {a*b} je. Dobře." if b > 1 and a > 1 else None)
    return f"m{min(a,b)},{max(a,b)}", ch(calc_q(f"{a}·{b}"), f"kolik je {a} krát {b}", f"vynásob {a} a {b}"), t, f"{a}·{b} = {a*b}"


def g_div():
    b = ch(ri(2, 9), ri(2, 12), ri(11, 25))
    q = ch(ri(1, 12), ri(10, 99), ri(100, 400))
    r = ri(1, b - 1) if R.random() < .25 else 0
    a = b * q + r
    if r:
        ans = f"{a}:{b} = {q}, zbytek {r}"
        zk = f"{mul(q, b)} a k tomu zbytek {r}: {add(q*b, r)}, to je {a}. Sedí."
        smysl = f"Zbytek musí být menší než dělitel, {r} je menší než {b}. Dobře."
    else:
        ans = f"{a}:{b} = {q}"
        zk = f"{mul(q, b)}, vyšlo zpátky {a}. Sedí."
        smysl = None
    t = mysli(f"Mám dělit. Ptám se, kolikrát se {b} vejde do {a}.\n{div(a, b)}",
              odhad=f"{b} krát 10 je {b*10}, krát 100 je {b*100}, takže výsledek bude " +
                    ("jednociferný." if q < 10 else "dvouciferný." if q < 100 else "trojciferný.") if b > 1 else None,
              zk=zk, smysl=smysl)
    return f"d{a},{b}", ch(calc_q(f"{a}:{b}"), calc_q(f"{a}/{b}"), f"kolik je {a} děleno {b}", f"vyděl {a} číslem {b}"), t, ans


def g_expr():
    k = ri(0, 5)
    pk, zk, jinak = (), None, None
    if k == 0:
        a, b, c = ri(1, 100), ri(2, 12), ri(2, 12)
        e, t, v = f"{a}+{b}·{c}", f"Násobení má přednost před sčítáním.\n{mul(b, c)}\n{add(a, b*c)}", a + b * c
        pk = ((f"Honem bych to vzal zleva: {add(a, b)}, pak {mul(a+b, c)}, vyšlo by {(a+b)*c}.",
               f"Jenže v {e} není závorka, a násobení má přednost před sčítáním. Nejdřív musí jít {b}·{c}, takže {(a+b)*c} je špatně."),)
        zk = f"od výsledku odečtu {a}: {sub(v, a)}, zbylo {b*c}, a to je {b}·{c}. Sedí."
    elif k == 1:
        a, b, c = ri(1, 50), ri(1, 50), ri(2, 9)
        e, t, v = f"({a}+{b})·{c}", f"Nejdřív závorka.\n{add(a, b)}\n{mul(a+b, c)}", (a + b) * c
        pk = ((f"Bez závorky bych počítal {mul(b, c)} a pak {add(a, b*c)}, vyšlo by {a + b*c}.",
               f"Jenže závorka se počítá první, {a}+{b} drží u sebe. Tenhle výsledek patří k {a}+{b}·{c}, ne k {e}."),)
        zk = f"vydělím zpátky {c}: {div(v, c)}, vyšlo {a+b}, a to je {a}+{b}. Sedí."
    elif k == 2:
        b, c = ri(2, 12), ri(2, 12)
        a = ri(1, 200)
        e, t, v = f"{b}·{c}-{a}", f"Násobení má přednost před odčítáním.\n{mul(b, c)}\n{sub(b*c, a)}", b * c - a
        if c > a:
            pk = ((f"Honem bych odečítal dřív: {sub(c, a)} a pak {mul(b, c-a)}, vyšlo by {b*(c-a)}.",
                   f"Jenže {e} znamená nejdřív {b}·{c} a teprve od toho odečíst {a}. Závorka kolem {c}-{a} tam není."),)
        if v >= 0:
            zk = f"přičtu {a} zpátky: {add(v, a)}, a to je {b}·{c}. Sedí."
    elif k == 3:
        a, b, c = ri(1, 200), ri(1, 200), ri(1, 200)
        e, t, v = f"{a}+{b}-{c}", f"Jdu zleva doprava.\n{add(a, b)}\n{sub(a+b, c)}", a + b - c
        if b >= c:
            jinak = f"odečtu {c} rovnou od {b}: {sub(b, c)}, a pak {add(a, b-c)}. Vyšlo stejně."
        zk = f"přičtu {c} zpátky: {add(v, c) if v >= 0 else sadd(v, c)}, a to je {a}+{b}. Sedí." if v >= 0 else None
    elif k == 4:
        a, b, c = ri(1, 200), ri(1, 200), ri(1, 200)
        e, t, v = f"{a}+{b}+{c}", f"Jdu zleva doprava.\n{add(a, b)}\n{add(a+b, c)}", a + b + c
        jinak = f"sečtu to v jiném pořadí: {add(b, c)} a {add(a, b+c)}. Vyšlo stejně, sčítat se dá v libovolném pořadí."
    else:
        a, b, c, d = ri(2, 12), ri(2, 12), ri(2, 12), ri(2, 12)
        e, t, v = f"{a}·{b}+{c}·{d}", f"Násobení má přednost, takže nejdřív oba součiny.\n{mul(a, b)}\n{mul(c, d)}\n{add(a*b, c*d)}", a * b + c * d
        pk = ((f"Honem zleva: {mul(a, b)}, pak {add(a*b, c)}, pak {mul(a*b+c, d)}, vyšlo by {(a*b+c)*d}.",
               f"Jenže {c}·{d} je jeden celek, nemůžu k {a*b} přičíst jen {c}. Oba součiny musí být hotové dřív než sčítání."),)
        zk = f"odečtu druhý součin: {sub(v, c*d)}, zbylo {a*b}, a to je {a}·{b}. Sedí."
    return f"e{e}", calc_q(e), mysli(t, pokus=pk, zk=zk, jinak=jinak), f"{e} = {v}"


def solve_ax_b(a, b, c, v):
    """kroky pro a·v+b=c"""
    t = ""
    if b:
        t += f"Chci {v} samotné, proto {'odečtu ' + str(b) if b > 0 else 'přičtu ' + str(-b)} na obou stranách.\n{sadd(c, -b)}\nMám {lin(a, 0, v)}={c-b}\n"
    r = F(c - b, a)
    if a == -1:
        t += f"Otočím znaménko: {v}={frac(r)}\n"
    elif a != 1:
        t += f"Vydělím číslem {a}.\n{sdiv(c-b, a)}\n{v}={frac(r)}\n"
    return t, r


def zk_ax_b(a, b, c, v, x):
    """zkouška dosazením do a·v+b=c"""
    ax = F(a) * F(x)
    xs = f"({frac(x)})" if x < 0 else frac(x)
    t = f"dosadím {v}={frac(x)}"
    if a != 1:
        t += f": {a}·{xs}={frac(ax)}"
    if b:
        t += (", " if a != 1 else ": ") + f"{frac(ax)}{sg(b)}={frac(ax + b)}"
    return t + f", a vpravo má být {c}. Sedí."


def pokusy_ax_b(a, b, c, v):
    """typické chyby u a·v+b=c: zapomenuté dělení a neotočené znaménko. Aritmetika v nich je správná, chybná je metoda."""
    P = []
    if abs(a) != 1:
        y = c - b
        P.append((f"Honem bych udělal jen {sadd(c, -b)} a řekl {v}={y}.",
                  f"Zkouška: {par(a)}·{par(y)}={a*y}" + (f", {a*y}{sg(b)}={a*y+b}" if b else "") +
                  f", a to není {c}. Zapomněl jsem vydělit číslem {a}."))
    if b and (c + b) % a == 0:
        y = (c + b) // a
        P.append((f"Mohl bych {b} přehodit doprava a přičíst: {sadd(c, b)}, pak {sdiv(c+b, a)}, tedy {v}={y}.",
                  f"Zkouška: {par(a)}·{par(y)}={a*y}, {a*y}{sg(b)}={a*y+b}, a to není {c}. Když číslo přechází přes rovnítko, musí si otočit znaménko."))
    return tuple(P)


def g_lin():
    v = V()
    k = ri(0, 6)
    m = ch(10, 20, 100)
    if k == 0:  # x+b=c
        x, b = ri(-m // 5, m), ri(1, m) * ch(1, 1, -1)
        a, c = 1, x + b
        eq = R.choice([f"{lin(1, b, v)}={c}", f"{c}={lin(1, b, v)}"] + ([f"{b}+{v}={c}"] if b > 0 else []))
        t, r = solve_ax_b(1, b, c, v)
        key = f"l1,{b},{c}"
        zk, pk = zk_ax_b(1, b, c, v, r), pokusy_ax_b(1, b, c, v)
    elif k in (1, 2):
        a = ri(2, 12) * ch(1, 1, 1, -1)
        x, b = ri(-10, 20), ri(-30, 30)
        c = a * x + b
        if R.random() < .15:
            c += ri(1, abs(a) - 1)
        eq = R.choice([f"{lin(a, b, v)}={c}"] * 2 + ([f"{b}{sg(a) if a not in (1, -1) else ''}{v}={c}"] if b > 0 else []))
        t, r = solve_ax_b(a, b, c, v)
        key = f"l{a},{b},{c}"
        zk, pk = zk_ax_b(a, b, c, v, r), pokusy_ax_b(a, b, c, v)
    elif k == 3:  # b - x = c
        x, b = ri(0, m), ri(1, m)
        c = b - x
        eq = f"{b}-{v}={c}"
        t = f"Od {b} něco odečtu a zbyde {c}. To něco je {b}-({c}).\n{sadd(b, -c)}\n{v}={x}\n"
        r = F(x)
        key = f"l-1,{b},{c}"
        zk = f"dosadím {v}={x}: {sub(b, x)}, a vpravo má být {c}. Sedí."
        pk = ((f"Honem bych obě čísla sečetl: {add(b, c)}, tedy {v}={b+c}.",
               f"Zkouška: {sub(b, b+c)}, a to není {c}. V {b}-{v}={c} se {v} odčítá, takže ho dostanu odečtením, ne přičtením."),) if c else ()
    elif k == 4:  # x/a+b=c
        a, q, b = ri(2, 12), ri(1, 15), ri(-20, 20)
        c = q + b
        eq = f"{v}{ch('/', ':')}{a}{sg(b) if b else ''}={c}"
        t = ""
        if b:
            t = f"Nejdřív {'odečtu ' + str(b) if b > 0 else 'přičtu ' + str(-b)} na obou stranách.\n{sadd(c, -b)}\nMám {v}:{a}={q}\n"
        t += f"Vynásobím číslem {a}.\n{mul(q, a)}\n{v}={q*a}\n"
        r = F(q * a)
        key = f"l/{a},{b},{c}"
        zk = f"dosadím {v}={q*a}: {div(q*a, a)}" + (f", {sadd(q, b)}" if b else "") + f", a vpravo má být {c}. Sedí."
        pk = ((f"Honem bych řekl rovnou {v}={q}.",
               f"Jenže {q} je až to vydělené. Zkouška: {v}:{a} by muselo dát {q}, ale {q}:{a} není {q}. Původní {v} je {a}krát větší, musím vynásobit."),)
    elif k == 5:  # ax+b=cx+d
        a, c = ri(2, 12), ri(1, 11)
        if a == c:
            a += 1
        x, b = ri(-8, 12), ri(-20, 20)
        d = a * x + b - c * x
        eq = f"{lin(a, b, v)}={lin(c, d, v)}"
        t = f"Neznámou mám na obou stranách. Dám {v} doleva: {a}-{c}={a-c}\nMám {lin(a-c, b, v)}={d}\n"
        t2, r = solve_ax_b(a - c, b, d, v)
        key = f"l={a},{b},{c},{d}"
        t += t2
        zk = (f"dosadím {v}={x}: vlevo {a}·{par(x)}={a*x}" + (f", {a*x}{sg(b)}={a*x+b}" if b else "") +
              f"; vpravo {c}·{par(x)}={c*x}" + (f", {c*x}{sg(d)}={c*x+d}" if d else "") + f". Obě strany dají {a*x+b}. Sedí.")
        pk = ((f"Honem bych {c}{v} vpravo přehlédl a řešil jen {lin(a, b, v)}={d}: {sadd(d, -b)}, {sdiv(d-b, a)}.",
               f"Jenže vpravo je {c}{v}, neznámá je na obou stranách. Nejdřív ji musím dát dohromady na jednu stranu, jinak řeším úplně jinou rovnici."),) if (d - b) % a == 0 and F(d - b, a) != r else ()
    else:  # a(x+b)=c
        a, x, b = ri(2, 10), ri(-5, 15), ri(-10, 10) or 3
        c = a * (x + b)
        eq = f"{a}({lin(1, b, v)})={c}"
        t = f"Celá závorka je krát {a}, tak nejdřív vydělím číslem {a}.\n{sdiv(c, a)}\nMám {lin(1, b, v)}={x+b}\n"
        t2, r = solve_ax_b(1, b, x + b, v)
        key = f"l({a},{b},{c}"
        t += t2
        zk = f"dosadím {v}={x}: {sadd(x, b)}, {smul(a, x+b)}, a vpravo má být {c}. Sedí."
        pk = ((f"Honem bych roznásobil jen první člen a nechal {b} být: {lin(a, b, v)}={c}, z toho {sadd(c, -b)} a {sdiv(c-b, a)}.",
               f"Jenže {a}({lin(1, b, v)}) znamená, že se {a} násobí celá závorka, tedy i {b}: správně je {lin(a, a*b, v)}. Takhle mi {par(a)}·{par(b)}={a*b} chybí."),) if (c - b) % a == 0 else ()
    q = solve_q(eq) if R.random() < .8 else ch(f"{eq} kolik je {v}", f"{eq}, {v}=?", f"když {eq}, kolik je {v}?", f"{eq} {v}=?", f"najdi {v}: {eq}")
    t = mysli("Je to rovnice, hledám neznámou " + v + ".\n" + t + "Hotovo.", pokus=pk, zk=zk)
    return key, q, t, f"{v} = {frac(r)}"


def g_lin_eval():
    """x+1=2 x+0=? : najdi x a dosaď"""
    v = V()
    m = ch(10, 20, 50)
    x = ri(-3, m)
    a = ch(1, 1, ri(2, 9))
    b = ri(-m, m)
    c = a * x + b
    p, q = ch(1, 1, ri(2, 9)), ri(-m, m)
    e2 = lin(p, q, v) if q or R.random() < .5 else f"{lin(p, 0, v)}+0"
    e1 = f"{lin(a, b, v)}={c}"
    t, _ = solve_ax_b(a, b, c, v)
    if not t:
        t = f"Rovnou vidím {v}={x}\n"
    t = f"Mám dvě věci: z {e1} zjistím {v} a pak dosadím do {e2}.\n{t}Teď dosadím {v}={x} do {e2}.\n"
    y = p * x
    if p != 1:
        t += (mul(p, x) if x >= 0 else f"{mul(p, -x)}, záporně {y}") + "\n"
    t += (sadd(y, q) if q else f"{y}+0={y}")
    sep = ch(" ", " ", ", ", " a ", "; ", " kolik je ", ", kolik je ", " pak ")
    t = mysli(t, pokus=pokusy_ax_b(a, b, c, v),
              zk=f"v první rovnici {zk_ax_b(a, b, c, v, x)}",
              smysl=f"Obě části mluví o stejném {v}, takže napřed {v}={x} a teprve pak dosazuju. Dobře.")
    return f"le{a},{b},{c},{p},{q}", ch("", "", "vyřeš ", "když ", "vypočítej ") + f"{e1}{sep}{e2}{ch('=?', '=?', '=', '')}", t, f"{v} = {x}, takže {e2} = {y+q}"


def g_sqrt():
    n = ch(ri(1, 20), ri(2, 150), ri(2, 400), ri(1, 25) ** 2, ri(1, 30) ** 2)
    k = isqrt(n)
    q = ch(f"odmocni {n}", f"odmocnina z {n}", f"odmocnina {n}", f"√{n}", f"√{n}=?", f"kolik je odmocnina z {n}?", f"kolik je √{n}",
           f"vypočítej odmocninu z {n}", f"spočítej √{n}", f"sqrt({n})", f"sqrt {n}", f"druhá odmocnina z {n}", f"jaká je odmocnina čísla {n}?", f"odmocnit {n}")
    t = f"Ptám se: jaké číslo krát samo sebe dá {n}? Budu zkoušet.\n"
    if k * k == n:
        if k > 1:
            t += f"{k-1}·{k-1}={(k-1)**2}, to je málo.\n"
        t = mysli(t + f"{k}·{k}={n}, to sedí přesně!",
                  smysl=f"Odmocnina je menší než samotné číslo, {k} je menší než {n}. Dobře." if n > 1 else None)
        return f"q{n}", q, t, f"√{n} = {k}"
    lo, hi = n - k * k, (k + 1) ** 2 - n
    near = k if lo < hi else k + 1
    t += f"{k}·{k}={k*k}, to je málo, chybí {lo}.\n{k+1}·{k+1}={(k+1)**2}, to je moc, přebývá {hi}.\n"
    t += f"Je to mezi {k} a {k+1}, nejblíž je {near}. Zkusím to zpřesnit na desetiny.\n"
    # odhad: k + zbytek/(2k+1)
    m = isqrt(n * 100)
    A, B = F(m * m, 100), F((m + 1) ** 2, 100)
    best = m if (n - A) < (B - n) else m + 1
    t += f"{cz(F(m,10))}·{cz(F(m,10))}={cz(A)}, chybí {cz(n-A)}.\n{cz(F(m+1,10))}·{cz(F(m+1,10))}={cz(B)}, přebývá {cz(B-n)}.\n"
    t = mysli(t + f"Blíž je {cz(F(best,10))}.",
              zk=f"{near}·{near}={near*near}, a to je ze všech celých čísel nejblíž k {n}. Sedí.",
              smysl=f"Výsledek musí ležet mezi {k} a {k+1}, a {cz(F(best,10))} leží. Dobře.")
    return f"q{n}", q, t, f"√{n} ≈ {cz(F(best,10))} (nejbližší celé číslo je {near}, protože {near}·{near} = {near*near})"


def g_pow():
    if R.random() < .7:
        a, e = ri(1, 35), 2
    else:
        a, e = ch((ri(1, 12), 3), (2, ri(2, 10)), (3, ri(2, 6)), (10, ri(2, 5)), (ri(2, 5), 4))
    s = ch(f"{a}^{e}", f"{a}^{e}") if e > 3 else ch(f"{a}^{e}", f"{a}{'²' if e == 2 else '³'}")
    q = ch(calc_q(s), f"{a} na {e if e != 2 else 'druhou'}", f"kolik je {a} na {e if e != 2 else 'druhou'}?")
    t, acc = f"To znamená {e}krát pod sebou vynásobit {a}.\n", a
    for _ in range(e - 1):
        t += mul(acc, a) + "\n"
        acc *= a
    t = mysli(t.strip(),
              zk=f"vydělím jednou zpátky: {div(acc, a)}, a {acc//a} je {a}^{e-1}. Sedí." if a > 1 else None,
              smysl=f"Mocnina {a}^{e} musí být větší než {a}^{e-1}={acc//a}, a {acc} je. Dobře." if a > 1 else None)
    return f"p{a},{e}", q, t, f"{a}^{e} = {acc}"


PIC_IN = """┌──────┐
│ ╭──╮ │
│ │  │ │
│ ╰──╯ │
└──────┘"""
PIC_CIRC = """ ╭──╮
 │ •│
 ╰──╯"""
PIC_RECT = """┌────────┐
│        │
└────────┘"""
PIC_TRI = """│╲
│ ╲
│__╲"""
U = ("", "", " cm", " cm", " m", " mm")


def u2(u):
    return u + "²" if u else ""


def circ_area(r2n, dia=None):
    """3,14·r² přes celá čísla (314·r²)"""
    v = F(314 * r2n, 100)
    if r2n == 1:
        return f"3,14·1=3,14", v
    return f"3,14·{r2n} spočítám jako 314·{r2n} a posunu čárku o dvě místa.\n{mul(314, r2n)}\ntakže 3,14·{r2n}={cz(v)}", v


def dsub(a, b):
    """celé číslo minus desetinné, přes setiny"""
    b = F(b)
    if b.denominator == 1:
        return sub(int(a), int(b))
    k, w = (10, "desetinách") if (b * 10).denominator == 1 else (100, "setinách") if (b * 100).denominator == 1 else (1000, "tisícinách")
    return f"{cz(a)}-{cz(b)} počítám v {w}: {sub(int(a*k), int(b*k))}\ntakže {cz(a)}-{cz(b)}={cz(a-b)}"


def half_area(a):
    """obsah kruhu o průměru a"""
    if a % 2 == 0:
        r = a // 2
        t, v = circ_area(r * r)
        return f"Kruh se dotýká stran, takže jeho průměr je {a} a poloměr r={a}:2={r}.\nObsah kruhu = 3,14·r²: {mul(r, r)}\n{t}", v
    v = F(785 * a * a, 1000)
    return (f"Kruh se dotýká stran, průměr je {a}. Poloměr by nebyl celý, tak si pomůžu: 3,14·a²:4 je 0,785·a².\n"
            f"0,785·{a*a} spočítám jako 785·{a*a} a posunu čárku o tři místa.\n{mul(785, a*a)}\ntakže kruh má {cz(v)}"), v


def g_sq_circle():
    if R.random() < .06:
        q = ch("mám čtverec a v něm kruh, jaký je obsah toho co nepohlcuje kruh", "čtverec a v něm kruh, vypočítej obsah zbytku", "ve čtverci je kruh, kolik obsahu zbyde mimo kruh?")
        t = (f"Představím si to:\n{PIC_IN}\nZbydou jen rohy. To jde odečíst: čtverec minus kruh.\nNeznám ale délku strany, tak ji označím a.\n"
             "Čtverec má a². Kruh má poloměr a:2, takže 3,14·a²:4=0,785·a².\nOdečtu to: 1-0,785=0,215.")
        return "n", q, t, "Bez délky strany umím jen vzorec: zbytek = a² - 0,785·a² = 0,215·a² (asi 21,5 % čtverce). Napiš mi délku strany a spočítám to přesně."
    a = ch(ri(2, 12), ri(2, 20), 2 * ri(1, 20))
    u = R.choice(U)
    s = f"{a}{u}"
    q = ch(f"mám čtverec o straně {s} a v něm kruh, jaký je obsah toho co nepohlcuje kruh",
           f"čtverec o straně {s} a v něm vepsaný kruh, vypočítej obsah části, kterou kruh nezakrývá",
           f"ve čtverci se stranou {s} je kruh. Kolik obsahu zbyde mimo kruh?",
           f"mám čtverec a v něm kruh, strana čtverce je {s}. Vypočítej obsah toho, co není v kruhu.",
           f"čtverec má stranu {s}, uvnitř je kruh. Jaký je obsah zbytku?",
           f"čtverec {s} a v něm kruh, obsah zbytku",
           f"strana čtverce je {s}, v něm je kruh který se dotýká stran, kolik zbývá obsahu?",
           f"mám čtverec a={a} a v něm kruh, napiš obsah toho co nepohlcuje kruh",
           f"ze čtverce o straně {s} vystřihnu největší kruh, kolik papíru zbyde?",
           f"čtverec má stranu {s} a uvnitř kruh, chci vědět obsah toho, co kruh nezakrývá", f"obsah čtverce bez kruhu, strana {s}",
           f"spočítej obsah rohů, co zbydou ve čtverci {s} okolo kruhu", f"do čtverce se stranou {s} nakreslím co největší kruh. Kolik zbyde volného místa?",
           f"kolik místa zbyde ve čtverci o straně {s}, když do něj dám kruh")
    h, v = half_area(a)
    t = mysli(f"Představím si to:\n{PIC_IN}\nZbydou jen rohy. To jde odečíst: čtverec minus kruh.\nObsah čtverce: {mul(a, a)}\n{h}\nOdečtu to: {dsub(a*a, v)}",
              rozbor=f"Co vím: strana čtverce {a}. Co chci: obsah rohů okolo kruhu. Kruh se dotýká stran, takže jeho průměr je celá strana.",
              odhad=f"kruh zabere asi 78,5 % čtverce, takže zbyde asi pětina z {a*a}, něco kolem {okolo(a*a//5)}.",
              pokus=((f"Málem jsem vzal poloměr {a} místo {cz(F(a, 2))}: kruh by měl {cz(F(314*a*a, 100))}.",
                      f"Jenže to je víc než celý čtverec {a*a}, a kruh je uvnitř, takže musí být menší. Poloměr je půlka strany, ne celá strana."),),
              zk=f"zpátky: kruh {cz(v)} a rohy {cz(a*a-v)} dohromady {cz(v)}+{cz(a*a-v)}={a*a}, a to je celý čtverec. Sedí.",
              smysl=f"Rohy musí být menší než čtverec a víc než nula: {cz(a*a-v)} je mezi 0 a {a*a}. Dobře.")
    return f"sc{a}", q, t, f"Obsah čtverce je {a*a}, obsah kruhu {cz(v)}, takže mimo kruh zbývá {a*a} - {cz(v)} = {cz(a*a-v)}{u2(u) if 'a=' not in q else ''}"


def g_circle():
    r = ch(ri(1, 12), ri(1, 25))
    u = R.choice(U)
    if R.random() < .6:
        dia = R.random() < .3
        w = f"průměru {2*r}{u}" if dia else f"poloměru {r}{u}"
        q = ch(f"obsah kruhu o {w}", f"jaký je obsah kruhu o {w}?", f"vypočítej obsah kruhu o {w}", f"mám kruh o {w}, jaký má obsah", f"kruh, {'průměr ' + str(2*r) if dia else 'poloměr ' + str(r)}{u}, obsah?", f"obsah kruhu s {'průměrem ' + str(2*r) if dia else 'poloměrem ' + str(r)}{u}", *([] if dia else [f"obsah kruhu r={r}{u}"]))
        c, v = circ_area(r * r)
        t = mysli(f"Představím si to:\n{PIC_CIRC}\n" + (f"Poloměr je půlka průměru: {2*r}:2={r}\n" if dia else "") + f"Obsah kruhu = 3,14·r²: {mul(r, r)}\n{c}",
                  odhad=f"3,14 je skoro 3, takže kolem 3·{r*r}={3*r*r}.",
                  zk=f"musí to být mezi 3·{r*r}={3*r*r} a 3,2·{r*r}={cz(F(32*r*r, 10))}, a {cz(v)} je. Sedí.",
                  pokus=((f"Málem jsem počítal 3,14·{r} místo 3,14·r²: to by dalo {cz(F(314*r, 100))}.",
                          f"Jenže obsah je 3,14 krát poloměr na druhou, tedy 3,14·{r}·{r}. Bez druhé mocniny by to byl skoro obvod, ne obsah."),) if r > 1 else ())
        return f"ca{r}", q, t, f"Obsah kruhu je {cz(v)}{u2(u)}"
    q = ch(f"obvod kruhu o poloměru {r}{u}", f"jaký je obvod kruhu o poloměru {r}{u}?", f"vypočítej obvod kružnice o poloměru {r}{u}", f"obvod kruhu r={r}{u}", f"kruh má poloměr {r}{u}, jaký má obvod?", f"obvod kruhu s poloměrem {r}{u}")
    c, v = circ_area(2 * r)
    t = mysli(f"Představím si to:\n{PIC_CIRC}\nObvod kruhu = 2·3,14·r: 2·{r}={2*r}\n{c}",
              zk=f"obvod je asi třikrát průměr: 3·{2*r}={6*r}, a {cz(v)} je kousek nad tím. Sedí.",
              smysl=f"Obvod se měří v {('jednotkách délky' if not u else u.strip())}, ne ve čtverečních – je to délka čáry okolo.")
    return f"cp{r}", q, t, f"Obvod kruhu je {cz(v)}{u}"


def g_rect():
    u = R.choice(U)
    k = ri(0, 5)
    a, b = ch((ri(1, 12), ri(1, 12)), (ri(2, 60), ri(2, 40)))
    if k == 0:
        q = ch(f"obsah čtverce o straně {a}{u}", f"jaký je obsah čtverce o straně {a}{u}?", f"vypočítej obsah čtverce se stranou {a}{u}", f"čtverec má stranu {a}{u}, jaký má obsah?", f"obsah čtverce a={a}{u}")
        t = mysli(f"Čtverec má všechny strany stejné, obsah je strana krát strana.\n{mul(a, a)}",
                  zk=f"vydělím zpátky stranou: {div(a*a, a)}, vyšla zase strana {a}. Sedí." if a > 1 else None,
                  pokus=((f"Málem jsem spočítal obvod: {mul(a, 4)}.",
                          f"Jenže obvod je čára okolo, a obsah je plocha uvnitř: strana krát strana, tedy {a}·{a}."),) if a > 4 else ())
        return f"r0{a}", q, t, f"Obsah čtverce je {a*a}{u2(u)}"
    if k == 1:
        q = ch(f"obvod čtverce o straně {a}{u}", f"jaký je obvod čtverce o straně {a}{u}?", f"čtverec má stranu {a}{u}, jaký má obvod?")
        t = mysli(f"Čtverec má 4 stejné strany, obvod je 4 krát strana.\n{mul(a, 4)}",
                  zk=f"obejdu ho po stranách: {add(a, a)}, {add(2*a, a)}, {add(3*a, a)}, vyšlo {4*a}. Sedí.",
                  pokus=((f"Málem jsem spočítal obsah: {mul(a, a)}.",
                          f"Jenže ptáme se na obvod, to je délka čáry dokola: čtyři strany, {a}·4."),) if a > 4 else ())
        return f"r1{a}", q, t, f"Obvod čtverce je {4*a}{u}"
    d = ch(f"o stranách {a}{u} a {b}{u}", f"se stranami {a}{u} a {b}{u}", f"{a} x {b}{u}", f"{a}{u} krát {b}{u}")
    if k in (2, 3):
        q = ch(f"obsah obdélníku {d}", f"jaký je obsah obdélníku {d}?", f"vypočítej obsah obdélníku {d}", f"mám obdélník {d}, jaký má obsah?", f"obdélník {a} a {b}{u} obsah", f"obdélník {a} krát {b}{u}, obsah?")
        t = mysli(f"Představím si to:\n{PIC_RECT}\nObsah je strana krát strana.\n{mul(a, b)}",
                  zk=f"vydělím zpátky: {div(a*b, b)}, vyšla druhá strana {a}. Sedí." if b > 1 else None,
                  smysl=f"Obsah musí být aspoň tak velký jako delší strana, {a*b} je. Dobře.")
        return f"r2{a},{b}", q, t, f"Obsah obdélníku je {a*b}{u2(u)}"
    if k == 4:
        q = ch(f"obvod obdélníku {d}", f"jaký je obvod obdélníku {d}?", f"vypočítej obvod obdélníku {d}")
        t = mysli(f"Představím si to:\n{PIC_RECT}\nObejdu ho dokola: dvakrát součet stran.\n{add(a, b)}\n{mul(a+b, 2)}",
                  zk=f"sečtu všechny čtyři strany: {add(a, a)}, {add(2*a, b)}, {add(2*a+b, b)}, vyšlo {2*(a+b)}. Sedí.",
                  pokus=((f"Honem bych sečetl jen {add(a, b)} a byl hotov.",
                          f"Jenže to je jen půlka cesty dokola, obdélník má čtyři strany: {a}, {b}, {a} i {b}. Musím to vzít dvakrát."),))
        return f"r3{a},{b}", q, t, f"Obvod obdélníku je {2*(a+b)}{u}"
    a, b = max(a, b) + 1, min(a, b)
    q = ch(f"mám čtverec o straně {a}{u} a v něm menší čtverec o straně {b}{u}, jaký je obsah zbytku?", f"ze čtverce o straně {a}{u} vystřihnu čtverec o straně {b}{u}, kolik zbyde?",
           f"velký čtverec má stranu {a}{u}, uvnitř je malý čtverec se stranou {b}{u}. Obsah toho mezi nimi?")
    t = mysli(f"Představím si velký čtverec a v něm díru ve tvaru malého čtverce. To jde odečíst.\nVelký: {mul(a, a)}\nMalý: {mul(b, b)}\nOdečtu: {sub(a*a, b*b)}",
              zk=f"zpátky: {add(a*a-b*b, b*b)}, a to je velký čtverec. Sedí.",
              pokus=((f"Honem bych odečetl strany: {sub(a, b)}, a pak {mul(a-b, a-b)}.",
                      f"Jenže díra nesedí v rohu tak, aby zbyl čtverec o straně {a-b}. Odečítat se musí obsahy: {a*a} minus {b*b}."),) if a - b > 1 else (),
              smysl=f"Zbytek musí být menší než velký čtverec {a*a} a víc než nula. {a*a-b*b} je. Dobře.")
    return f"r4{a},{b}", q, t, f"Zbývá obsah {a*a} - {b*b} = {a*a-b*b}{u2(u)}"


TRIPLES = [(a, b, isqrt(a * a + b * b)) for a in range(1, 41) for b in range(a, 41) if isqrt(a * a + b * b) ** 2 == a * a + b * b]


def g_tri():
    u = R.choice(U)
    if R.random() < .5:
        a, h = ri(1, 40), ri(1, 30)
        q = ch(f"obsah trojúhelníku se základnou {a}{u} a výškou {h}{u}", f"trojúhelník má základnu {a}{u} a výšku {h}{u}, jaký má obsah?", f"vypočítej obsah trojúhelníku, strana {a}{u}, výška {h}{u}", f"trojúhelník základna {a}{u} výška {h}{u} obsah", f"obsah trojúhelníku a={a}{u} v={h}{u}")
        n = a * h
        t = mysli(f"Trojúhelník je půlka obdélníku, takže základna krát výška děleno 2.\n{mul(a, h)}\n" + (div(n, 2) if n % 2 == 0 else f"{n} je liché, půlka je {n//2} a ještě půl: {cz(F(n,2))}"),
                  zk=f"dvakrát obsah musí dát obdélník: 2·{cz(F(n,2))}={n}, a {a}·{h}={n}. Sedí.",
                  pokus=((f"Honem bych nechal jen {mul(a, h)} a byl hotov.",
                          f"Jenže {n} je obsah celého obdélníku, trojúhelník je jeho půlka. Musím ještě vydělit dvěma."),),
                  smysl=f"Obsah trojúhelníku musí být menší než obdélník {n}, a {cz(F(n,2))} je. Dobře.")
        return f"t{a},{h}", q, t, f"Obsah trojúhelníku je {cz(F(n,2))}{u2(u)}"
    a, b, c = R.choice(TRIPLES)
    if R.random() < .5:
        a, b = b, a
    q = ch(f"pravoúhlý trojúhelník má odvěsny {a}{u} a {b}{u}, jak dlouhá je přepona?", f"vypočítej přeponu, odvěsny jsou {a}{u} a {b}{u}", f"přepona trojúhelníku s odvěsnami {a}{u} a {b}{u}")
    n = c * c
    t = mysli(f"Představím si to:\n{PIC_TRI}\nPravý úhel, takže Pythagoras: a²+b²=c².\n{mul(a, a)}\n{mul(b, b)}\n{add(a*a, b*b)}\nJaké číslo krát samo sebe dá {n}? {c-1}·{c-1}={(c-1)**2} je málo, {c}·{c}={n} sedí.",
              pokus=((f"Honem bych odvěsny jen sečetl: {add(a, b)}.",
                      f"Jenže Pythagoras sčítá druhé mocniny, ne strany. A {a+b} by bylo moc: nejkratší cesta je po přeponě, takže musí být kratší než {a}+{b}."),),
              zk=f"přepona musí být delší než každá odvěsna a kratší než jejich součet: {c} je mezi {max(a, b)} a {a+b}. Sedí.")
    return f"py{min(a,b)},{max(a,b)}", q, t, f"Přepona je {c}{u}"


def g_quad():
    v = ch("x", "x", "x", "y")
    if R.random() < .25:
        k = ri(1, 20)
        eq = f"{v}{ch('²', '^2')}={k*k}"
        t = mysli(f"Hledám číslo, které krát samo sebe dá {k*k}.\n{k}·{k}={k*k}, to sedí. A mínus krát mínus je plus, takže i -{k}.",
                  zk=f"{par(-k)}·{par(-k)}={k*k}, takže i záporný kořen platí. Sedí.",
                  pokus=((f"Honem bych napsal jen {v}={k}.",
                          f"Jenže druhá mocnina zahodí znaménko: {par(-k)}·{par(-k)}={k*k} taky. Kořeny jsou dva, {k} a -{k}."),) if k else ())
        return f"k{k}", solve_q(eq), t, f"{v} = {k} nebo {v} = -{k}"
    a, b = ri(-10, 10), ri(-10, 10)
    if a > b:
        a, b = b, a
    s, p = a + b, a * b
    sq = ch("²", "²", "^2")
    eq = f"{v}{sq}" + ({0: "", 1: "+" + v, -1: "-" + v}.get(-s, f"{sg(-s)}{v}")) + (sg(p) if p else "") + "=0"
    t = f"Kvadratická rovnice. Hádám dvě čísla, která mají součin {p} a součet {s}.\n"
    if p == 0:
        t += f"Součin je 0, takže jedno číslo je 0 a druhé je {s}.\n"
    else:
        P, tries = abs(p), []
        t += ("Součin je kladný, znaménka jsou stejná" + (", a součet je kladný, takže obě kladná.\n" if s > 0 else ", a součet je záporný, takže obě záporná.\n")) if p > 0 else "Součin je záporný, takže jedno je kladné a druhé záporné.\n"
        for d in range(1, isqrt(P) + 1):
            if P % d == 0:
                e = P // d
                if p > 0:
                    x, y = (d, e) if s > 0 else (-e, -d)
                elif s >= 0:
                    x, y = -d, e
                else:
                    x, y = -e, d
                ok = x + y == s
                tries.append(f"{x} a {y}: součet {x+y}, " + ("to sedí!" if ok else "ne"))
                if ok:
                    break
        t += "\n".join(tries) + "\n"
    r = f"{v} = {a}" + (f" nebo {v} = {b}" if a != b else " (dvojnásobný kořen)")
    t = mysli(t + "To jsou rovnou řešení.",
              zk=f"dosadím {v}={a}: {par(a)}·{par(a)}={a*a}" + (f", {a*a}{sg(-s*a)}={a*a-s*a}" if s else "") +
                 (f", {a*a-s*a}{sg(p)}=0" if p else "") + ". Vyšla nula, sedí.",
              jinak=f"součet kořenů musí být {s}: {sadd(a, b)}, a součin {p}: {smul(a, b)}. Obojí sedí.",
              pokus=((f"Honem bych vzal čísla {-a} a {-b}: součin {smul(-a, -b)}, to by šlo.",
                      f"Jenže součet {sadd(-a, -b)} a potřebuju {s}. Takže opačná znaménka, ne tahle."),) if s and p else ())
    return f"k{s},{p}", solve_q(eq), t, r


def g_pct():
    p = ch(10, 20, 25, 50, 5, 15, 30, 40, 60, 75, 80, 1, ri(1, 99))
    n = ch(ri(1, 20) * 100, ri(1, 50) * 10, ri(1, 200))
    v = F(p * n, 100)
    t = mysli(f"Procento je setina, takže {n}·{p} a vydělím stem.\n{mul(n, p)}\n{n*p}:100={cz(v)}",
              jinak=f"1 % z {n} je {n}:100={cz(F(n, 100))}, a {p}krát tolik je {cz(v)}. Vyšlo stejně.",
              odhad=f"10 % z {n} je {cz(F(n, 10))}, a {p} % je {'skoro to samé' if 8 <= p <= 12 else 'asi ' + cz(F(p, 10)) + 'krát tolik'}.",
              pokus=((f"Málem jsem zapomněl vydělit stem a napsal {n*p}.",
                      f"Jenže {n*p} je víc než celek {n}, a {p} % z něj musí být {'menší' if p < 100 else 'podobné'}. Procento je setina, musím dělit stem."),) if p < 100 else (),
              smysl=f"{p} % je {'méně' if p < 100 else 'více'} než celek, takže výsledek musí být {'menší' if p < 100 else 'větší'} než {n}. {cz(v)} je. Dobře.")
    if R.random() < .7:
        return f"%{p},{n}", ch(f"kolik je {p}% z {n}", f"kolik je {p} % z {n}?", f"{p}% z {n}", f"vypočítej {p} procent z {n}", f"{p} procent z {n}"), t, f"{p} % z {n} = {cz(v)}"
    n = ri(1, 20) * 100
    p = ch(10, 20, 25, 50, 5, 15, 30, 40)
    v = p * n // 100
    w = ch("bunda", "kolo", "mobil", "stůl", "hra")
    return f"%s{p},{n}", ch(f"{w} stojí {n} Kč a je sleva {p} %, kolik zaplatím?", f"cena je {n} kč, sleva {p}%, jaká je nová cena?"), \
        mysli(f"Nejdřív spočítám slevu, pak ji odečtu.\n{mul(n, p)}\n{n*p}:100={v}\n{sub(n, v)}",
              rozbor=f"Co vím: cena {n} Kč a sleva {p} %. Co chci: kolik zaplatím, tedy cenu po odečtení slevy.",
              jinak=f"zaplatím {100-p} % z {n}: {mul(n, 100-p)}, {n*(100-p)}:100={n-v}. Vyšlo stejně.",
              pokus=((f"Málem jsem jako odpověď napsal {v} Kč.",
                      f"Jenže {v} Kč je sleva, ne cena. Zaplatím to, co zbyde: {n}-{v}."),),
              zk=f"sleva {v} a zaplacené {n-v} dohromady: {add(v, n-v)}, a to je původní cena. Sedí."), f"Sleva je {v} Kč, zaplatíš {n-v} Kč"


JM = ("Petr", "Jana", "Eva", "Tomáš", "Adam", "Lucie")
VE = ("jablek", "kuliček", "bonbónů", "knih", "karet", "korun")


def g_word():
    k = ri(0, 6)
    j, w = R.choice(JM), R.choice(VE)
    a, b, c = ri(2, 100), ri(2, 100), ri(2, 12)
    sl = ch("sním", "ztratím", "prodám", "dám kamarádovi", "rozdám")
    if k == 0:
        a, b = max(a, b), min(a, b)
        return f"w0{a},{b}", ch(f"{j} má {a} {w} a {b} jich dá pryč. Kolik mu zbyde?", f"{j} má {a} {w}, {b} ztratí, kolik zbývá {w}?", f"mám {a} {w} a {b} {sl}, kolik mi zbyde?", f"měl jsem {a} {w}, {b} jsem {ch('dal pryč', 'ztratil', 'prodal')}. Kolik mám teď?", f"z {a} {w} {sl} {b}, kolik zůstane?"), mysli(f"Ubývá, takže odčítám.\n{sub(a, b)}",
            rozbor=f"Co vím: na začátku {a}, pryč jde {b}. Co chci: kolik zbude.",
            zk=f"{a-b} zbylých a {b} pryč dohromady: {add(a-b, b)}, a to je začátek. Sedí.",
            smysl=f"Zbýt musí míň než {a}, a {a-b} je míň. Dobře."), f"Zbyde {a-b} {w}"
    if k == 1:
        return f"w1{a},{b}", ch(f"{j} má {a} {w} a dostane dalších {b}. Kolik má celkem?", f"{j} má {a} {w} a přidá {b}, kolik má {w} dohromady?", f"mám {a} {w} a {ch('dostanu', 'koupím', 'najdu')} {b}, kolik mám celkem?"), mysli(f"Přibývá, takže sčítám.\n{add(a, b)}",
            rozbor=f"Co vím: mám {a}, přibude {b}. Co chci: kolik mám pak.",
            zk=f"odeberu zase {b}: {sub(a+b, b)}, vyšlo {a}. Sedí.",
            smysl=f"Když něco dostanu, musím mít víc než {a}, a {a+b} je víc. Dobře."), f"Celkem {a+b} {w}"
    if k == 2:
        return f"w2{c},{a}", ch(f"{c} krabic, v každé je {a} {w}. Kolik je to celkem?", f"v jedné krabici je {a} {w}, kolik jich je v {c} krabicích?"), mysli(f"Stejné skupiny, takže násobím.\n{mul(a, c)}",
            rozbor=f"Co vím: {c} stejných skupin po {a}. Co chci: kolik je to dohromady.",
            pokus=((f"Honem bych čísla sečetl: {add(a, c)}.", f"Jenže {c} krabic po {a} není {a}+{c}. Sčítal bych jen jednu krabici a počet krabic. Musím {a} vzít {c}krát."),),
            zk=f"rozdělím to zpátky mezi {c} krabic: {div(a*c, c)}, v každé zase {a}. Sedí."), f"Celkem {a*c} {w}"
    if k == 3:
        q = ri(2, 30)
        return f"w3{q*c},{c}", ch(f"{q*c} {w} rozdělím mezi {c} dětí stejně. Kolik dostane každé?", f"rozděl {q*c} {w} pro {c} dětí, kolik má každé?"), mysli(f"Dělím na stejné díly.\n{div(q*c, c)}",
            rozbor=f"Co vím: {q*c} kusů pro {c} dětí stejně. Co chci: podíl na jedno dítě.",
            zk=f"{c} dětí po {q}: {mul(q, c)}, vyšlo zpátky {q*c}. Sedí.",
            smysl=f"Každé musí dostat míň než je celek {q*c}, a {q} je. Dobře."), f"Každé dostane {q} {w}"
    if k == 4:
        s, h = ri(3, 130), ri(2, 9)
        return f"w4{s},{h}", ch(f"auto jede {s} km/h, kolik ujede za {h} hodin?", f"auto jede rychlostí {s} km/h {h} hodin, jak daleko dojede?"), mysli(f"Dráha je rychlost krát čas.\n{mul(s, h)}",
            rozbor=f"Co vím: za hodinu {s} km, jede {h} hodin. Co chci: celou dráhu.",
            zk=f"zpětně: {s*h} km za {h} hodin je {div(s*h, h)} km za hodinu. Sedí.",
            smysl=f"Za {h} hodin musí ujet víc než za jednu ({s} km), a {s*h} je víc. Dobře."), f"Ujede {s*h} km"
    x, y = ri(0, 50), ri(0, 50)
    x, y = max(x, y), min(x, y)
    s, d = x + y, x - y
    t = mysli(f"Když od součtu odečtu rozdíl, zbyde dvakrát menší číslo.\n{sub(s, d)}\n{div(s-d, 2)}, to je menší číslo.\n{add(y, d)}, to je větší číslo.",
              rozbor=f"Co vím: součet {s} a rozdíl {d}. Co chci: ta dvě čísla. Musí splnit obě podmínky najednou.",
              zk=f"součet {add(x, y)} má být {s} a rozdíl {sub(x, y)} má být {d}. Obojí sedí.",
              pokus=((f"Honem bych {s} jen rozpůlil: {div(s, 2) if s % 2 == 0 else f'{s}:2={cz(F(s,2))}'}, obě čísla stejná.",
                      f"Jenže pak by byl rozdíl 0, a má být {d}. Rozdíl musím rozdělit na obě strany od půlky."),) if d else ())
    if k == 5:
        return f"sy{s},{d}", ch(f"součet dvou čísel je {s} a rozdíl {d}, jaká to jsou čísla?", f"dvě čísla mají součet {s} a rozdíl {d}. Najdi je."), t, f"Čísla jsou {x} a {y}"
    return f"sy{s},{d}", ch("", "vyřeš soustavu ", "vyřeš ") + f"x+y={s}{ch(', ', ' ', ' a ')}x-y={d}", t, f"x = {x}, y = {y}"


def g_seq():
    if R.random() < .7:
        a, d = ri(0, 50), ri(-9, 20) or 2
        s = [a + d * i for i in range(5)]
        t = f"Koukám na rozdíly mezi čísly: {s[1]}-({s[0]})={d}, {s[2]}-({s[1]})={d}. Pořád {'přičítám ' + str(d) if d > 0 else 'odčítám ' + str(-d)}.\n{sadd(s[3], d)}"
    else:
        a, d = ri(1, 6), ri(2, 4)
        s = [a * d**i for i in range(5)]
        t = f"Rozdíly nejsou stejné, zkusím násobení: {s[0]}·{d}={s[1]}, {s[1]}·{d}={s[2]}. Pořád krát {d}.\n{mul(s[3], d)}"
    l = ", ".join(map(str, s[:4]))
    t = mysli(t, zk=f"pravidlo musí platit i mezi staršími členy: z {s[1]} na {s[2]} a z {s[2]} na {s[3]} je to stejné. Sedí.",
              smysl=f"Čísla {'rostou' if s[4] > s[0] else 'klesají'}, takže další člen {'je větší než' if s[4] > s[3] else 'je menší než'} {s[3]}. Dobře.")
    return f"sq{l}", ch(f"jaké číslo následuje: {l}", f"doplň řadu {l}, ?", f"pokračuj v řadě {l}", f"{l}, co je další číslo?"), t, f"Další číslo je {s[4]}"


def g_frac():
    b, d = ri(2, 10), ri(2, 10)
    a, c = ri(1, b), ri(1, d)
    op = ch("+", "-", "·")
    q = calc_q(f"{a}/{b}{op}{c}/{d}")
    if op == "·":
        n, m = a * c, b * d
        t = f"Zlomky násobím čitatel krát čitatel a jmenovatel krát jmenovatel.\n{a}·{c}={n}, {b}·{d}={m}, mám {n}/{m}"
    else:
        m = b * d // gcd(b, d)
        x, y = a * m // b, c * m // d
        n = x + y if op == "+" else x - y
        t = f"Potřebuju společného jmenovatele. Pro {b} a {d} je to {m}.\n{a}/{b}={x}/{m}, {c}/{d}={y}/{m}\n{x}{op}{y}={n}, mám {n}/{m}"
    g = gcd(n, m)
    r = frac(F(n, m))
    t += f"\nZkrátím číslem {g}: {r}" if g > 1 else "\nZkrátit to nejde."
    t = mysli(t, pokus=((f"Honem bych u sčítání sečetl čitatele i jmenovatele: {a}+{c}={a+c} a {b}+{d}={b+d}, tedy {a+c}/{b+d}.",
                         f"Jenže tak se zlomky nesčítají, musí mít nejdřív stejného jmenovatele. Třeba 1/2+1/2 by takhle dalo 2/4, a to je pořád půlka místo jedné."),) if op == "+" else (),
              smysl=(f"Oba zlomky jsou nejvýš 1, takže součet musí být nejvýš 2." if op == "+" else
                     f"Násobím zlomky menšími nebo rovnými 1, výsledek musí být menší než oba." if op == "·" else None))
    return f"f{a}/{b}{op}{c}/{d}", q, t, f"{a}/{b} {op} {c}/{d} = {r}"


def g_prime():
    n = ri(2, 200)
    q = ch(f"je {n} prvočíslo?", f"je číslo {n} prvočíslo", f"zjisti jestli je {n} prvočíslo")
    if n == 2:
        return "pr2", q, "2 jde dělit jen 1 a 2.", "Ano, 2 je prvočíslo"
    t = "Zkouším malé dělitele.\n"
    for p in (2, 3, 5, 7, 11, 13):
        if p * p > n:
            break
        if n % p == 0:
            return f"pr{n}", q, mysli(t + f"{n}:{p}={n//p} beze zbytku, našel jsem dělitele.",
                                       zk=f"{mul(p, n//p)}, zpátky to dá {n}, takže dělitel opravdu je. Sedí.",
                                       smysl="Stačí najít jednoho dělitele kromě 1 a sebe sama a je po otázce."), f"Ne, {n} není prvočíslo, protože {n} = {p}·{n//p}"
        t += f"{n}:{p}={n//p} zbytek {n%p}, ne\n"
    return f"pr{n}", q, mysli(t + "Větší zkoušet nemusím, jejich čtverec už je moc velký.",
                              smysl=f"Kdyby mělo {n} dělitele většího než jeho odmocnina, musel by k němu patřit i menší, a ten bych už našel."), f"Ano, {n} je prvočíslo"


NON = ["ahoj", "čau", "dobrý den", "jak se máš?", "kdo jsi?", "co umíš?", "napiš básničku", "jaké je hlavní město Francie?", "kdo byl Karel IV.?", "řekni vtip",
       "jaké bude počasí", "napiš program v pythonu", "přelož pes do angličtiny", "co je láska", "kdo vyhrál fotbal", "doporuč mi film", "jak uvařit guláš",
       "děkuju", "díky", "co si myslíš o politice", "napiš příběh o drakovi", "jaký je smysl života", "hello", "what is your name", "pomoz mi s dějepisem",
       "kolik je hodin", "kde leží Praha", "máš rád kočky?", "co je nového", "poraď mi dárek", "jak se jmenuješ", "kdo tě vytvořil"]


def g_non():
    q = R.choice(NON)
    return "n", q, "Tohle není matematická úloha.", "Umím jenom matematiku. Dej mi příklad, rovnici nebo úlohu z geometrie."


# ---------- těžké úlohy ----------
def poly(cs, v="x"):
    """koeficienty od nejvyšší mocniny -> text"""
    n, s = len(cs) - 1, ""
    for i, c in enumerate(cs):
        e = n - i
        if c == 0:
            continue
        x = "" if e == 0 else v if e == 1 else v + ("²" if e == 2 else "³" if e == 3 else f"^{e}")
        c = F(c)
        m = frac(abs(c)) if (abs(c) != 1 or e == 0) else ""
        if c.denominator > 1 and x:
            m = f"({m})"
        s += ("-" if c < 0 else "+" if s else "") + m + x
    return s or "0"


def par(n):
    return f"({n})" if n < 0 else str(n)


def smul(a, b):
    """součin se znaménky"""
    if a >= 0 and b >= 0:
        return mul(a, b)
    return f"{mul(abs(a), abs(b))}, se znaménky {par(a)}·{par(b)}={a*b}"


def g_disc():
    a, b, c = ri(1, 6) * ch(1, 1, 1, -1), ri(-15, 15), ri(-12, 12)
    if R.random() < .6:  # racionální kořeny
        p, q, r, s = ri(1, 3), ri(-7, 7), ri(1, 3), ri(-7, 7)
        a, b, c = p * r, p * s + q * r, q * s
    D = b * b - 4 * a * c
    zk = None
    eq = poly([a, b, c]) + "=0"
    if R.random() < .4:
        eq = eq.replace("²", "^2")
    t = f"Kvadratická rovnice, a={a}, b={b}, c={c}. Použiju diskriminant D=b²-4ac.\nb²: {mul(abs(b), abs(b))}\n4ac: 4·{par(a)}={4*a}; {smul(4*a, c)}\nD={b*b}-{par(4*a*c)}: {sadd(b*b, -4*a*c)}\n"
    if D < 0:
        t, r = t + "D je záporný, odmocnina z něj v reálných číslech není.", "Rovnice nemá reálné řešení (D = " + str(D) + ")"
    elif isqrt(D) ** 2 == D:
        k = isqrt(D)
        r1, r2 = F(-b - k, 2 * a), F(-b + k, 2 * a)
        t += f"√{D}={k}, protože {k}·{k}={D}.\nx=(-b±√D):(2a), 2a={2*a}\n"
        if k:
            t += f"{-b}+{k}={-b+k}, {-b+k}:{par(2*a)}={frac(r2)}\n{-b}-{k}={-b-k}, {-b-k}:{par(2*a)}={frac(r1)}"
            lo, hi = sorted((r1, r2))
            r = f"x = {frac(lo)} nebo x = {frac(hi)}"
            zk = (f"součet kořenů má být -b:a, tedy {-b}:{a}={frac(F(-b, a))}, a {frac(lo)}+{frac(hi)}={frac(lo+hi)}; "
                  f"součin má být c:a, tedy {c}:{a}={frac(F(c, a))}, a {frac(lo)}·{frac(hi)}={frac(lo*hi)}. Obojí sedí (Vietovy vzorce).")
        else:
            t += f"{-b}:{par(2*a)}={frac(r1)}"
            r = f"x = {frac(r1)} (dvojnásobný kořen)"
    else:
        t += f"{D} není druhá mocnina, {isqrt(D)}·{isqrt(D)}={isqrt(D)**2} a {isqrt(D)+1}·{isqrt(D)+1}={(isqrt(D)+1)**2}, tak odmocninu nechám.\n2a={2*a}, -b={-b}"
        r = f"x = ({-b} ± √{D})/{par(2*a)}"
    t = mysli(t, zk=zk,
              pokus=((f"Málem jsem spočítal D=b²+4ac: {mul(abs(b), abs(b))}, {smul(4*a, c)}, {sadd(b*b, 4*a*c)}.",
                      f"Jenže vzorec je D=b²-4ac, se znaménkem minus. Správně mi vyjde D={b*b-4*a*c}, ne {b*b+4*a*c}."),) if a * c else (),
              smysl="Diskriminant vyšel " + ("záporný, takže kořeny nejsou, a to je taky odpověď." if D < 0 else
                    "kladný, takže kořeny jsou dva." if D > 0 else "nula, takže kořen je jen jeden."))
    return f"D{a},{b},{c}", solve_q(eq), t, r


def g_sys():
    x, y = ri(-9, 12), ri(-9, 12)
    while True:
        a, b, c, d = (ri(1, 7) * ch(1, 1, -1) for _ in range(4))
        det = a * d - b * c
        if det:
            break
    e, g = a * x + b * y, c * x + d * y
    l = lambda p, q: lin(p, 0) + ("+" if q > 0 else "-") + ("" if abs(q) == 1 else str(abs(q))) + "y"
    t = (f"Dvě rovnice, dvě neznámé. Zbavím se y: první vynásobím {d} a druhou {par(b)} a odečtu je.\n"
         f"U x: {a*d}-{par(c*b)}={det}\nVpravo: {smul(e, d)}\n{smul(g, b)}\n{e*d}-{par(g*b)}: {sadd(e*d, -g*b)}\n"
         f"Mám {lin(det, 0)}={det*x}\n{sdiv(det*x, det)}\nx={x}\nDosadím do první: {a}·{par(x)}={a*x}\n{b}y={e}-{par(a*x)}: {sadd(e, -a*x)}\n{sdiv(e-a*x, b)}\ny={y}")
    t = mysli(t,
              zk=(f"do první: {a}·{par(x)}={a*x}, {b}·{par(y)}={b*y}, {sadd(a*x, b*y)}, má být {e}; "
                  f"do druhé: {c}·{par(x)}={c*x}, {d}·{par(y)}={d*y}, {sadd(c*x, d*y)}, má být {g}. Obě sedí."),
              rozbor=f"Co vím: dvě rovnice. Co chci: dvojici x, y, která splní obě najednou – ne jen jednu.",
              pokus=((f"Honem bych v první rovnici škrtl {abs(b)}y a z {lin(a, 0)}={e} řekl x={frac(F(e, a))}.",
                      f"Jenže v první rovnici je i {abs(b)}y, nemůžu ho jen tak škrtnout. Zkouška by pak v druhé rovnici nevyšla."),) if e % a == 0 and F(e, a) != x else (),
              smysl="Řešení musí platit v obou rovnicích najednou, jedna nestačí.")
    return f"S{a},{b},{e},{c},{d},{g}", ch("", "vyřeš soustavu ", "soustava rovnic ", "vyřeš ") + f"{l(a,b)}={e}{ch(', ', ' a ', '; ')}{l(c,d)}={g}", t, f"x = {x}, y = {y}"


def rpoly(n, m=9):
    return [ri(1, m) * ch(1, 1, -1)] + [ri(-m, m) for _ in range(n)]


def g_der():
    p = rpoly(ri(1, 4))
    n = len(p) - 1
    d = [c * (n - i) for i, c in enumerate(p[:-1])]
    s = poly(p)
    t = "Derivuju člen po členu: exponent jde dopředu a zmenší se o 1.\n"
    for i, c in enumerate(p):
        e = n - i
        if c:
            t += f"{poly([c]+[0]*e)}: " + (f"{par(c)}·{e}={c*e}, mám {poly([c*e]+[0]*(e-1))}\n" if e else "konstanta zmizí\n")
    zpet = ", ".join(f"{c*(n-i)}:{n-i}={c}" for i, c in enumerate(p[:-1]) if c)
    pk = ((f"Málem jsem v derivaci nechal i konstantu {p[-1]}.",
           f"Jenže konstanta má pořád stejnou hodnotu, nikam neroste, takže její derivace je 0. V {poly(d)} být nesmí."),) if p[-1] else ()
    if R.random() < .3:
        x = ri(-3, 5)
        v = sum(c * x ** (len(d) - 1 - i) for i, c in enumerate(d))
        t += f"Derivace je {poly(d)}. Dosadím x={x} postupně zleva (Hornerovo schéma).\n"
        acc = d[0]
        for c in d[1:]:
            t += f"{par(acc)}·{par(x)}={acc*x}, {acc*x}+{par(c)}={acc*x+c}\n"
            acc = acc * x + c
        t = mysli(t.strip(), pokus=pk, zk=f"derivaci {poly(d)} zkontroluju zpětně: {zpet}, zpátky mi vyšly původní koeficienty. Sedí." if zpet else None)
        return f"dx{s}@{x}", ch(f"derivace {s} v bodě {x}", f"f(x)={s}, kolik je f'({x})?", f"hodnota derivace {s} pro x={x}"), t, f"f'({x}) = {v}"
    t = mysli(t.strip(), pokus=pk,
              zk=f"zintegruju to zpátky a musí vyjít původní funkce: {zpet}. Sedí." if zpet else None,
              smysl=f"Stupeň klesl o jedna: z {n} na {n-1}. U derivace to tak má být.")
    return f"dx{s}", ch(f"derivace {s}", f"zderivuj {s}", f"jaká je derivace {s}?", f"f(x)={s}, f'(x)=?", f"derivuj {s}"), t, f"({s})' = {poly(d)}"


def g_int():
    p = [c * ch(1, 1, k + 1) for k, c in zip(range(3, -1, -1), rpoly(3, 6))][-ri(1, 4):]
    if not any(p):
        p[-1] = 1
    while p[0] == 0:
        p = p[1:]
    n = len(p)
    P = [F(c, n - i) for i, c in enumerate(p)] + [F(0)]
    s = poly(p)
    t = "Integruju člen po členu: exponent zvětším o 1 a vydělím jím.\n"
    zpet = ", ".join(f"{frac(F(c, n-i))}·{n-i}={c}" for i, c in enumerate(p) if c)
    for i, c in enumerate(p):
        e = n - 1 - i
        if c:
            t += f"{poly([c]+[0]*e)}: {par(c)}:{e+1}={frac(F(c,e+1))}, mám {poly([F(c,e+1)]+[0]*(e+1))}\n"
    if R.random() < .5 and n <= 3:
        a, b = 0, ri(1, 6)
        if R.random() < .4:
            a = ri(1, b)
            b += 1
        val = lambda x: sum(c * x ** (n - i) for i, c in enumerate(P))
        t += f"Primitivní funkce je F(x)={poly(P)}. Spočítám F({b})-F({a}).\n"
        for x in (b, a):
            if x == 0:
                t += "F(0)=0\n"
                continue
            t += f"F({x}): " + ", ".join(f"{x}^{n-i}={x**(n-i)} krát {frac(c)} je {frac(c*x**(n-i))}" for i, c in enumerate(P) if c) + f", součet {frac(val(x))}\n"
        r = val(b) - val(a)
        t += f"{frac(val(b))}-{'(' + frac(val(a)) + ')' if val(a) < 0 else frac(val(a))}={frac(r)}"
        t = mysli(t, zk=f"zderivuju primitivní funkci zpátky: {zpet}, vyšlo zase {s}. Sedí." if zpet else None,
                  pokus=((f"Málem jsem jen dosadil do {s} místo do primitivní funkce.",
                          f"Jenže určitý integrál je F({b})-F({a}), ne f({b})-f({a}). Nejdřív musím najít primitivní funkci."),))
        return f"I{s},{a},{b}", ch(f"integrál {s} od {a} do {b}", f"určitý integrál {s} od {a} do {b}", f"spočítej integrál od {a} do {b} z {s}"), t, f"Integrál je {frac(r)}"
    t = mysli(t, zk=f"zderivuju to zpátky a musí vyjít původní funkce: {zpet}. Sedí." if zpet else None,
              pokus=((f"Málem jsem napsal jen {poly(P)} bez +C.",
                      "Jenže konstanta při derivování zmizí, takže primitivních funkcí je nekonečně mnoho. Musím dopsat +C."),),
              smysl=f"Stupeň stoupl o jedna, to u integrálu musí. ")
    return f"I{s}", ch(f"integrál {s}", f"zintegruj {s}", f"neurčitý integrál {s}", f"integrál z {s}", f"najdi primitivní funkci k {s}"), t, f"∫({s})dx = {poly(P)} + C"


def g_extr():
    a, h, k = ri(1, 5) * ch(1, -1), ri(-8, 8), ri(-20, 20)
    p = [a, -2 * a * h, a * h * h + k]
    s = poly(p)
    w = "minimum" if a > 0 else "maximum"
    t = (f"V extrému je derivace nula.\nDerivace: {poly([2*a, -2*a*h])}\nPoložím ji rovnou 0: {lin(2*a, 0)}={2*a*h}\n{sdiv(2*a*h, 2*a)}\nx={h}\n"
         f"Dosadím x={h}: {par(a)}·{par(h)}={a*h}, {a*h}+{par(p[1])}={a*h+p[1]}, {par(a*h+p[1])}·{par(h)}={(a*h+p[1])*h}, {(a*h+p[1])*h}+{par(p[2])}={k}\n"
         f"U x² je {'kladné číslo, parabola je otevřená nahoru, takže minimum' if a > 0 else 'záporné číslo, parabola je otevřená dolů, takže maximum'}.")
    t = mysli(t, zk=f"zkusím sousedy: f({h+1})={a+k} i f({h-1})={a+k}, obě hodnoty jsou {'větší' if a > 0 else 'menší'} než {k}. Ve vrcholu je tedy opravdu {w}.",
              pokus=((f"Honem bych za odpověď vzal x={h} a tvrdil, že hodnota je taky {h}.",
                      f"Jenže x={h} je jen místo, kde vrchol leží. Hodnotu dostanu teprve dosazením zpátky do funkce, a to je {k}."),),
              smysl=f"U x² je {'kladné' if a > 0 else 'záporné'} číslo, takže parabola je otevřená {'nahoru' if a > 0 else 'dolů'} a jde o {w}. Souhlasí.")
    return f"X{s}", ch(f"najdi extrém funkce {s}", f"najdi {w} funkce {s}", f"vrchol paraboly {s}", f"kde má {s} {w}?"), t, f"{w.capitalize()} je v x = {h}, hodnota {k}"


def g_ineq():
    a, x, b = ri(1, 9) * ch(1, -1), ri(-9, 12), ri(-20, 20)
    c, o = a * x + b, ch("<", ">", "≤", "≥")
    f = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}[o] if a < 0 else o
    e = f"{lin(a, b)}{o}{c}"
    q = e.replace("≤", ch("≤", "<=")).replace("≥", ch("≥", ">="))
    t = "Nerovnici řeším jako rovnici, jen pozor na otočení znaménka.\n"
    if b:
        t += f"{sadd(c, -b)}\nMám {lin(a, 0)}{o}{c-b}\n"
    if a != 1:
        t += f"Vydělím číslem {a}. {'To je záporné, takže znaménko se otočí na ' + f if a < 0 else 'To je kladné, znaménko zůstane'}.\n{sdiv(c-b, a)}"
    else:
        t += "Hotovo."
    zkus = x + 1 if f in (">", "≥") else x - 1
    lev = a * zkus + b
    ok = {"<": lev < c, ">": lev > c, "≤": lev <= c, "≥": lev >= c}[o]
    mimo = x - 1 if f in (">", "≥") else x + 1
    lev2 = a * mimo + b
    t = mysli(t,
              zk=(f"vezmu x={zkus}, to v řešení je: {a}·{par(zkus)}={a*zkus}" + (f", {a*zkus}{sg(b)}={lev}" if b else "") +
                  f", a {lev}{o}{c} platí. A x={mimo} v řešení není: {a}·{par(mimo)}={a*mimo}" + (f", {a*mimo}{sg(b)}={lev2}" if b else "") +
                  f", a {lev2}{o}{c} neplatí. Hranice {x} sedí.") if ok else None,
              smysl=("U záporného čísla se znaménko nerovnosti otáčí, na to si dávám pozor." if a < 0 else None))
    return f"N{a},{b},{o},{c}", ch(q, f"vyřeš {q}", f"vyřeš nerovnici {q}", f"nerovnice {q}"), t, f"x {f} {x}"


def g_log():
    a = ch(2, 2, 3, 4, 5, 10)
    k = ri(1, {2: 10, 3: 6, 4: 5, 5: 4, 10: 6}[a])
    n = a**k
    seq = "Ptám se: na kolikátou musím dát %d, aby vyšlo %d?\n" % (a, n) + ", ".join(f"{a}^{i}={a**i}" for i in range(1, k + 1)) + f"\nTakže exponent je {k}."
    if R.random() < .4:
        t = mysli(seq, zk=f"{a}^{k}={n}, zpátky to sedí.",
                  smysl=f"Logaritmus je exponent, takže musí být mnohem menší než {n}. {k} je. Dobře.")
        return f"L{a},{k}", ch(f"log_{a}({n})", f"logaritmus {n} o základu {a}", f"kolik je log_{a}({n})?", f"logaritmus čísla {n} při základu {a}"), t, f"log_{a}({n}) = {k}"
    p, x = ch(1, 1, 2, 3), ri(-4, 10)
    b = k - p * x
    e = f"{a}^({lin(p, b)})" if b or p > 1 else f"{a}^x"
    t2, _ = solve_ax_b(p, b, k, "x")
    t = mysli(f"Neznámá je v exponentu. Převedu {n} na mocninu {a}.\n{seq}\nZáklady jsou stejné, takže {lin(p, b)}={k}\n{t2}",
              zk=f"dosadím x={x}: {p}·{par(x)}={p*x}" + (f", {p*x}{sg(b)}={k}" if b else "") + f", a {a}^{k}={n}. Sedí.",
              pokus=((f"Honem bych řekl x={n}.",
                      f"Jenže x je v exponentu, ne výsledek. {a}^{n} by bylo obrovské číslo, ne {n}. Musím {n} nejdřív napsat jako mocninu {a}."),))
    return f"E{a},{p},{b},{k}", solve_q(f"{e}={n}"), t, f"x = {x}"


def fact(n):
    r = 1
    for i in range(2, n + 1):
        r *= i
    return r


def g_comb():
    k = ri(0, 2)
    if k == 0:
        n, acc = ri(2, 9), 1
        t = f"Faktoriál: vynásobím všechna čísla od 1 do {n}.\n"
        for i in range(2, n + 1):
            t += mul(acc, i) + "\n"
            acc *= i
        w = ch("", "x")
        q = ch(calc_q(f"{n}!"), f"faktoriál {n}", f"kolika způsoby seřadím {n} lidí do řady?", f"kolik je {n} faktoriál")
        t = mysli(t.strip(), zk=f"vydělím posledním činitelem: {div(acc, n)}, a {acc//n} je {n-1}!. Sedí." if n > 2 else None,
                  smysl=f"Faktoriál roste rychle, {n}! musí být mnohem víc než {n}. Dobře.")
        return f"C!{n}", q, t, f"{n}! = {acc}"
    n = ri(3, 15)
    m = ri(2, min(4, n))
    t, acc = ("Na pořadí záleží" if k == 1 else "Na pořadí nezáleží") + f", vybírám {m} z {n}.\nPrvní {n} možností, každá další o jednu míň: {'·'.join(str(n-i) for i in range(m))}\n", n
    for i in range(1, m):
        t += mul(acc, n - i) + "\n"
        acc *= n - i
    if k == 1:
        q = ch(f"kolik je variací {m} prvků z {n} bez opakování?", f"kolika způsoby lze obsadit prvních {m} míst, když závodí {n} lidí?", f"z {n} lidí vyber {m} na {m} různé funkce, kolik je možností?")
        t = mysli(t.strip(), rozbor=f"Pozor na otázku: tady záleží na pořadí, takže se nic nedělí {m}!.",
                  smysl=f"Možností musí být víc než {n} (samotný první výběr) a míň než {n}^{m}. Dobře.")
        return f"CV{n},{m}", q, t, f"Je to {acc} možností"
    f = fact(m)
    t += f"Každou skupinu jsem počítal {m}!={f}krát, vydělím.\n{div(acc, f)}"
    q = ch(f"kolika způsoby vyberu {m} lidí z {n}?", f"{n} nad {m}", f"kombinační číslo {n} nad {m}", f"kolik různých {m}členných týmů jde složit z {n} lidí?", f"C({n},{m})")
    t = mysli(t, rozbor="Pozor na otázku: na pořadí v týmu nezáleží, takže na konci musím dělit.",
              pokus=((f"Honem bych jako odpověď nechal {acc}.",
                      f"Jenže to je s pořadím. Stejnou skupinu {m} lidí bych napočítal {m}!={f}krát, takže se to musí vydělit."),),
              zk=f"zpátky: {mul(acc//f, f)}, vyšlo {acc}, a to je počet s pořadím. Sedí.",
              smysl=f"Týmů musí být míň než {acc} (to je s pořadím) a aspoň 1. Dobře.")
    return f"CK{n},{m}", q, t, f"Je to {acc//f} možností"


def g_gcd():
    g = ri(1, 24)
    a, b = g * ri(1, 30), g * ri(1, 30)
    a, b = max(a, b), min(a, b)
    t, x, y = "Použiju Euklidův algoritmus: pořád dělím se zbytkem.\n", a, b
    while y:
        t += f"{y} se do {x} vejde {x//y}krát, {x//y}·{y}={x//y*y}, zbytek {x%y}\n"
        x, y = y, x % y
    t += f"Poslední nenulový dělitel je {x}."
    if R.random() < .5:
        tt = mysli(t, zk=f"{div(a, x)} beze zbytku a {div(b, x)} beze zbytku, a {a//x} s {b//x} už společného dělitele nemají. Sedí.",
                   pokus=((f"Honem bych tipl to menší číslo, {b}.",
                           f"Jenže {b} do {a} beze zbytku nejde: {mul(a//b, b)} a do {a} zbývá {a%b}. Dělitelem obou být nemůže."),) if a % b else (),
                   smysl=f"Dělitel nemůže být větší než menší z čísel, a {x} není větší než {b}. Dobře.")
        return f"G{a},{b}", ch(f"největší společný dělitel {a} a {b}", f"nsd({a},{b})", f"NSD {a} a {b}"), tt, f"NSD({a}, {b}) = {x}"
    t += f"\nNejmenší společný násobek je a·b:NSD.\n{div(a, x)}\n{mul(a//x, b)}"
    t = mysli(t, zk=f"{div(a//x*b, a)} beze zbytku a {div(a//x*b, b)} beze zbytku, takže je to opravdu společný násobek. Sedí.",
              smysl=f"Nejmenší společný násobek musí být aspoň {a} a nejvýš {a}·{b}={a*b}. {a//x*b} je mezi tím. Dobře.")
    return f"G{a},{b}", ch(f"nejmenší společný násobek {a} a {b}", f"nsn({a},{b})", f"NSN {a} a {b}"), t, f"NSN({a}, {b}) = {a//x*b}"


def g_mod():
    a, m, n = ri(2, 20), ri(3, 25), ri(5, 200)
    t = f"Mocnina je obrovská, tak počítám jen zbytky po dělení {m}. Hledám, kdy se začnou opakovat.\n"
    seen, x, i = {}, a % m, 1
    while x not in seen:
        seen[x] = i
        t += f"{a}^{i} zbytek {x}\n" if i == 1 else f"{a}^{i}: {px}·{a%m}={px*(a%m)}, zbytek {x}\n"
        px, x, i = x, x * (a % m) % m, i + 1
    s = seen[x]
    per = i - s
    t += f"{a}^{i} by dalo zase {x} jako {a}^{s}, takže se to opakuje po {per}.\n"
    if n < i:
        e = n
        t += f"Exponent {n} už mám v seznamu."
    else:
        e = s + (n - s) % per
        t += f"{n}-{s}={n-s}\n{div(n-s, per)}\nZbytek je {(n-s)%per}, takže stačí {a}^{s}+{(n-s)%per}, tedy {a}^{e}."
    r = pow(a, n, m)
    t = mysli(t, rozbor=f"Co vím: {a}^{n} je nepředstavitelně velké číslo. Co chci: jen zbytek po dělení {m}. Celou mocninu počítat nemusím, stačí sledovat zbytky.",
              pokus=((f"Honem bych chtěl spočítat celé {a}^{n}.",
                      f"To ale nejde, {a}^{n} má stovky cifer. Chytřejší je všímat si, že se zbytky po dělení {m} po chvíli začnou opakovat."),),
              zk=f"zbytek musí být menší než dělitel: {r} je menší než {m}. A vyšel ze stejného místa cyklu jako {a}^{e}. Sedí.")
    return f"M{a},{n},{m}", ch(f"jaký je zbytek po dělení {a}^{n} číslem {m}?", f"{a}^{n} mod {m}", f"zbytek {a}^{n} po dělení {m}", f"kolik je {a}^{n} mod {m}?"), t, f"Zbytek je {r}"


def g_sum():
    if R.random() < .5:
        n = ri(5, 200)
        x, y = (n // 2, n + 1) if n % 2 == 0 else (n, (n + 1) // 2)
        return f"U1,{n}", ch(f"součet čísel od 1 do {n}", f"1+2+3+...+{n}", f"sečti všechna čísla od 1 do {n}"), \
            mysli(f"Spáruju je jako Gauss: první s posledním dá vždy {n+1}. Vzorec je n·(n+1):2.\nSudé z nich vydělím dvěma, zbyde {x}·{y}.\n{mul(x, y)}",
                  pokus=((f"Honem bych čísla sčítal jedno po druhém od 1 do {n}.",
                          f"To by trvalo {n} kroků a snadno se v tom ztratím. Rychlejší je párování: 1+{n}={n+1}, 2+{n-1}={n+1}, pořád totéž."),),
                  zk=f"ten vzorec si ověřím na malém případu, kde to spočítám i ručně: 1+2+3=6 a vzorec dá 3·4=12, 12:2=6. Sedí, takže u {n} mu můžu věřit.",
                  smysl=f"Součet musí být větší než největší člen {n} a menší než {n}·{n}={n*n}. {x*y} je mezi tím. Dobře."), f"Součet je {x*y}"
    a, d, n = ri(1, 20), ri(1, 10), ri(5, 30)
    l = a + (n - 1) * d
    S = n * (a + l)
    return f"U{a},{d},{n}", ch(f"součet prvních {n} členů aritmetické posloupnosti, a1={a}, d={d}", f"aritmetická posloupnost začíná {a} a má diferenci {d}. Jaký je součet prvních {n} členů?"), \
        mysli(f"Poslední člen: {n}-1={n-1}\n{mul(n-1, d)}\n{add(a, (n-1)*d)}\nSoučet je n·(první+poslední):2.\n{add(a, l)}\n{mul(a+l, n)}\n{div(S, 2)}",
              rozbor=f"Co vím: první člen {a}, krok {d}, počet {n}. Co chci: součet. Potřebuju poslední člen, pak stačí vzorec.",
              zk=f"poslední člen zkontroluju: {mul(n-1, d)} a {add(a, (n-1)*d)}, takže opravdu {l}. Sedí.",
              smysl=f"Součet musí být mezi {n}·{a}={n*a} (kdyby se nic nepřičítalo) a {n}·{l}={n*l} (kdyby byly všechny členy největší). {S//2} je mezi tím. Dobře."), f"Součet je {S//2}"


def g_factor():
    n = 1
    while n < 12:
        n = 1
        for _ in range(ri(2, 6)):
            p = ch(2, 2, 2, 3, 3, 5, 7, 11, 13)
            if n * p <= 2000:
                n *= p
    t, x, fs = "Dělím nejmenšími prvočísly, dokud to jde.\n", n, []
    for p in (2, 3, 5, 7, 11, 13):
        while x % p == 0:
            t += f"{div(x, p)}\n"
            fs.append(p)
            x //= p
    if R.random() < .6:
        acc, zs = 1, []
        for f_ in fs:
            zs.append(f"{acc}·{f_}={acc*f_}")
            acc *= f_
        return f"R{n}", ch(f"rozlož {n} na prvočísla", f"prvočíselný rozklad {n}", f"rozklad čísla {n} na prvočinitele"), \
            mysli(t + "Zbyla 1, hotovo.", zk="vynásobím to zpátky: " + ", ".join(zs) + f", vyšlo {n}. Sedí.",
                  smysl="Všechny činitele musí být prvočísla, tj. " + ", ".join(map(str, sorted(set(fs)))) + " – a ta dál rozložit nejdou."), f"{n} = {'·'.join(map(str, fs))}"
    ex = [(p, fs.count(p)) for p in sorted(set(fs))]
    acc = 1
    t += f"{n}={'·'.join(f'{p}^{e}' for p, e in ex)}. Počet dělitelů: každý exponent zvětším o 1 a vynásobím.\n"
    for p, e in ex:
        t += f"{acc}·{e+1}={acc*(e+1)}\n"
        acc *= e + 1
    t = mysli(t, rozbor=f"Co chci: počet dělitelů, ne jejich součet. Každý dělitel vznikne výběrem exponentů z rozkladu.",
              smysl=f"Počítají se i 1 a samotné {n}, takže dělitelů musí být aspoň 2. {acc} je. Dobře.")
    return f"R{n}", ch(f"kolik dělitelů má číslo {n}?", f"počet dělitelů {n}"), t, f"Číslo {n} má {acc} dělitelů"


def g_hard_word():
    k = ri(0, 3)
    if k == 0:
        a, b = ri(1, 25), ri(1, 25)
        a, b = min(a, b), max(a, b)
        s, p = a + b, a * b
        t = f"Strany a, b: součet je půlka obvodu, {2*s}:2={s}, a součin je {p}. Hledám dvojici.\n"
        for d in range(1, isqrt(p) + 1):
            if p % d == 0:
                t += f"{d}·{p//d}={p}, součet {d+p//d}" + (", to sedí!" if d + p // d == s else ", ne\n")
                if d + p // d == s:
                    break
        t = mysli(t, rozbor=f"Co vím: obvod {2*s} a obsah {p}. Co chci: obě strany. Z obvodu dostanu součet stran, z obsahu jejich součin.",
                  zk=f"{add(a, b)}, dvakrát tolik je obvod {mul(a+b, 2)}; a obsah {mul(a, b)}. Obojí sedí.",
                  pokus=((f"Honem bych obvod jen vydělil čtyřmi: {div(2*s, 4) if 2*s % 4 == 0 else f'{2*s}:4'}.",
                          f"To by platilo u čtverce, ale tady musí sedět i obsah {p}. Strany budou různé."),) if a != b else ())
        return f"H0{s},{p}", ch(f"obdélník má obvod {2*s} a obsah {p}, jaké má strany?", f"obvod obdélníku je {2*s} cm a obsah {p} cm², najdi strany"), t, f"Strany jsou {a} a {b}"
    if k == 1:
        a, b = ri(2, 20), ri(2, 20)
        return f"H1{a},{b}", ch(f"první kohout naplní nádrž za {a} hodin, druhý za {b} hodin. Za jak dlouho ji naplní spolu?", f"jeden dělník udělá práci za {a} hodin, druhý za {b} hodin, jak dlouho jim to bude trvat dohromady?"), \
            mysli(f"Za hodinu udělají 1/{a}+1/{b} celku. Čas je převrácená hodnota: a·b:(a+b).\n{mul(a, b)}\n{add(a, b)}\n{sdiv(a*b, a+b)}",
                  rozbor=f"Co vím: sám to zvládne za {a} h, druhý za {b} h. Co chci: čas obou dohromady. Sčítat se dá výkon za hodinu, ne časy.",
                  pokus=((f"Honem bych časy sečetl: {add(a, b)} hodin.",
                          f"Jenže ve dvou je to rychlejší, ne pomalejší. Výsledek musí být menší než {min(a, b)} hodin, takže sčítat časy je špatně."),),
                  zk=f"za ten čas udělá první {frac(F(b, a+b))} práce a druhý {frac(F(a, a+b))}, dohromady {frac(F(b, a+b))}+{frac(F(a, a+b))}=1, tedy celou práci. Sedí.",
                  smysl=f"Výsledek musí být menší než {min(a, b)} h (to by to stihl sám ten rychlejší) a víc než polovina z {min(a, b)}. Sedí."), f"Společně za {frac(F(a*b, a+b))} hodin"
    if k == 2:
        s = ri(2, 12)
        L = [(i, s - i) for i in range(1, 7) if 1 <= s - i <= 6]
        return f"H2{s}", ch(f"jaká je pravděpodobnost, že na dvou kostkách padne součet {s}?", f"házím dvěma kostkami, pravděpodobnost součtu {s}"), \
            mysli(f"Všech možností je 6·6=36. Vypíšu ty dobré:\n{', '.join(f'{x}+{y}' for x, y in L)}\nJe jich {len(L)}, takže {len(L)}/36.",
                  rozbor="Co chci: kolik hodů dá tenhle součet, děleno počtem všech hodů. Kostky rozlišuju, takže 1+2 a 2+1 jsou dvě různé možnosti.",
                  zk=f"zkontroluju výpis: každá dvojice má součet {s} a je jich {len(L)}, víc jich s čísly 1 až 6 není. Sedí.",
                  smysl=f"Pravděpodobnost musí vyjít mezi 0 a 1, a {frac(F(len(L), 36))} je. Dobře."), f"Pravděpodobnost je {frac(F(len(L), 36))}"
    r, h = ri(1, 12), ri(1, 20)
    c, v = circ_area(r * r * h)
    return f"H3{r},{h}", ch(f"objem válce o poloměru {r} a výšce {h}", f"válec má poloměr {r} cm a výšku {h} cm, jaký má objem?"), \
        mysli(f"Objem válce je obsah podstavy krát výška: 3,14·r²·v.\n{mul(r, r)}\n{mul(r*r, h)}\n{c}",
              rozbor=f"Co vím: poloměr {r}, výška {h}. Co chci: objem. Představím si to jako {h} stejných koleček na sobě, každé má obsah 3,14·r².",
              odhad=f"3,14 je skoro 3, takže kolem 3·{r*r*h}={3*r*r*h}.",
              zk=f"vydělím zpátky výškou: {cz(v)}:{h} musí dát obsah podstavy 3,14·{r*r}={cz(F(314*r*r, 100))}. Sedí.",
              smysl="Objem je ve třetí mocnině délky (krychlové jednotky), obsah jen ve druhé. Tady počítám objem, takže násobím ještě výškou."), f"Objem válce je {cz(v)}"


VYTKA = ("to je špatně", "to nesedí", "zkontroluj si to", "to nedává smysl, zkus to znovu", "máš tam chybu",
         "ověř si to, mně to nevychází", "to je blbě, kde máš chybu?", "přepočítej to", "podle mě to máš špatně",
         "fakt? zkontroluj to", "to mi nesedí, ukaž postup znovu", "špatně, kde se stala chyba?", "hmm, to nebude ono")


def g_oprava():
    """Dialog: první odpověď je špatně (chybná metoda, ale správné počty), uživatel to vytkne
    a model si dosazením najde, kde se spletl, a opraví se. Učí se brát výtku vážně a hledat chybu."""
    k = ri(0, 3)
    if k == 0:  # rovnice: zapomenuté dělení
        a, x, b = ri(2, 12), ri(2, 20), ri(-20, 20)
        c = a * x + b
        v = V()
        q1 = solve_q(f"{lin(a, b, v)}={c}")
        t1 = f"Je to rovnice, hledám neznámou {v}.\n" + (f"{'Odečtu' if b > 0 else 'Přičtu'} {abs(b)} na obou stranách.\n{sadd(c, -b)}\n" if b else "") + f"Takže {v}={c-b}."
        a1 = f"{v} = {c - b}"
        t2 = (f"Mám si to zkontrolovat, tak dosadím svůj výsledek zpátky do {lin(a, b, v)}={c}.\n"
              f"{par(a)}·{par(c-b)}={a*(c-b)}" + (f", {a*(c-b)}{sg(b)}={a*(c-b)+b}" if b else "") + f"\nVyšlo {a*(c-b)+b}, ale vpravo má být {c}. Opravdu to nesedí.\n"
              f"Kde je chyba? Po úpravě mi zbylo {lin(a, 0, v)}={c-b}, a tam je {v} pořád krát {a}. Zapomněl jsem vydělit číslem {a}.\n"
              f"{sdiv(c-b, a)}\n{v}={x}\nZkouška: {zk_ax_b(a, b, c, v, x)}")
        key, a2 = f"@r{a},{b},{c}", f"{v} = {x}"
    elif k == 1:  # pořadí operací
        a, b, c = ri(2, 60), ri(2, 12), ri(2, 12)
        q1 = calc_q(f"{a}+{b}·{c}")
        t1 = f"Počítám zleva.\n{add(a, b)}\n{mul(a+b, c)}"
        a1 = f"{a}+{b}·{c} = {(a+b)*c}"
        t2 = (f"Mám to přepočítat. Koukám na pořadí operací: v {a}+{b}·{c} není žádná závorka, a násobení má přednost před sčítáním.\n"
              f"Já jsem ale nejdřív sečetl {a}+{b}, čímž jsem si tam závorku přimyslel. To je ta chyba – spočítal jsem ({a}+{b})·{c}.\n"
              f"Správně nejdřív součin:\n{mul(b, c)}\n{add(a, b*c)}\n"
              f"Zkouška: od výsledku odečtu {a}: {sub(a + b*c, a)}, zbylo {b*c}, a to je {b}·{c}. Sedí.")
        key, a2 = f"@e{a},{b},{c}", f"{a}+{b}·{c} = {a + b*c}"
    elif k == 2:  # obsah versus obvod
        a = ri(3, 30)
        u = R.choice(U)
        q1 = ch(f"obsah čtverce o straně {a}{u}", f"jaký je obsah čtverce o straně {a}{u}?", f"čtverec má stranu {a}{u}, jaký má obsah?")
        t1 = f"Čtverec má čtyři stejné strany.\n{mul(a, 4)}"
        a1 = f"Je to {4*a}{u}"
        t2 = (f"Mám si to ověřit. Čtu zadání znovu: ptá se na obsah, ne na obvod. Já jsem spočítal {a}·4={4*a}, a to je obvod – délka čáry dokola.\n"
              f"Obsah je plocha uvnitř, strana krát strana:\n{mul(a, a)}\n"
              f"Zkouška: vydělím zpátky stranou, {div(a*a, a)}, vyšla zase strana {a}. A obsah musí být ve čtverečních jednotkách, obvod v délkových. Sedí.")
        key, a2 = f"@o{a}", f"Obsah čtverce je {a*a}{u2(u)}"
    else:  # procenta: zapomenuté dělení stem
        pr = ch(10, 20, 25, 50, 5, 15, 30, 40, 60, 75)
        n = ch(ri(1, 20) * 100, ri(1, 50) * 10)
        val = F(pr * n, 100)
        q1 = ch(f"kolik je {pr}% z {n}", f"{pr}% z {n}", f"vypočítej {pr} procent z {n}")
        t1 = f"Vynásobím ta dvě čísla.\n{mul(n, pr)}"
        a1 = f"{pr} % z {n} = {n*pr}"
        t2 = (f"Mám to zkontrolovat, tak se na to podívám hlavou: {pr} % je {'méně' if pr < 100 else 'více'} než celek, takže výsledek musí být "
              f"{'menší' if pr < 100 else 'větší'} než {n}. Mně vyšlo {n*pr}, a to je {n*pr//n}krát víc než celek. To nedává smysl.\n"
              f"Kde je chyba? Procento je setina celku, takže po vynásobení musím ještě vydělit stem. To jsem vynechal.\n"
              f"{n*pr}:100={cz(val)}\n"
              f"Zkouška: 1 % z {n} je {n}:100={cz(F(n, 100))}, a {pr}krát tolik je {cz(val)}. Sedí.")
        key, a2 = f"@p{pr},{n}", f"{pr} % z {n} = {cz(val)}"
    q = noise(q1) + f"<|ai|><think>\n{t1}\n</think>\n\n{a1}<|end|><|user|>" + noise(ch(*VYTKA))
    return key, q, t2, a2


HARD = [(g_disc, 10), (g_sys, 10), (g_der, 8), (g_int, 9), (g_extr, 5), (g_ineq, 5), (g_log, 5), (g_comb, 6), (g_gcd, 5), (g_mod, 7), (g_sum, 5), (g_factor, 5), (g_hard_word, 8)]


GENS = [(g_add, 6), (g_sub, 6), (g_mul, 9), (g_div, 7), (g_expr, 7), (g_lin, 15), (g_lin_eval, 8), (g_sqrt, 7), (g_pow, 3), (g_sq_circle, 9),
        (g_circle, 5), (g_rect, 5), (g_tri, 5), (g_quad, 6), (g_pct, 5), (g_word, 7), (g_seq, 3), (g_frac, 4), (g_prime, 2), (g_non, 1)]
GENS += HARD + [(g_oprava, 7)]
_G, _W = zip(*GENS)


def noise(q):
    """lidé píšou různě: bez háčků, velká písmena, mezery, jiné znaky pro krát"""
    z = R.random()
    if z < .06:
        q = ch("prosím tě ", "prosím ", "hele ", "potřebuju ", "můžeš mi říct ", "pomoz mi: ", "úkol: ", "třeba ", "zkus ", "spočítej mi ") + q[:1].lower() + q[1:]
    elif z < .1:
        q = q.rstrip("?.") + ch(" prosím", " díky", " a vysvětli to", " a napiš postup", " co to je")
    if R.random() < .45:
        q = "".join(c for c in unicodedata.normalize("NFD", q) if not unicodedata.combining(c))
    r = R.random()
    if r < .25:
        q = q[:1].upper() + q[1:]
    elif r < .4:
        q = q.lower()
    if "·" in q:
        q = q.replace("·", R.choices(["*", "·", " krát ", "x", "×"], [60, 15, 5, 5 if not re.search("[a-z]", q) else 0, 10])[0])
    if R.random() < .3:
        q = re.sub(r"(?<=[\w²)])([+=*:-])(?=[\w(-])", r" \1 ", q)
    if R.random() < .1:
        q = q.rstrip("?.") + ch("", "?", ".", " ?")
    return q


def is_test(key):
    """5 % úloh model při tréninku nikdy nevidí"""
    return key != "n" and zlib.crc32(key.encode()) % 20 == 0


def sample(test=False, gen=None):
    while True:
        key, q, t, a = (gen or R.choices(_G, _W)[0])()
        hotovo = key[0] == "@"   # dialog s opravou: šum je už nanesený uvnitř, znovu by rozbil značky
        if key == "n" and test:
            return key, q if hotovo else noise(q), t, a
        if is_test(key) == test:
            return key, q if hotovo else noise(q), t.strip(), a


def fmt(q, t, a):
    return f"<|user|>{q}<|ai|>", f"<think>\n{t}\n</think>\n\n{a}<|end|>"


if __name__ == "__main__":
    for g, _ in GENS:
        k, q, t, a = sample(gen=g)
        print(f"### {q}\n{t}\n=> {a}\n")
