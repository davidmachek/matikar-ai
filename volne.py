"""Otázky psané volně (jinak než šablony v tréninku). Kontroluje, že odpověď obsahuje správný výsledek."""
import re, sys
from test import ask
Q = [("x+1=2 x+0=?", "1"), ("vyres 3x+5=20", "5"), ("odmocnit 10", "3"), ("odmocnina z 50", "7,1"), ("kolik je 17*23", "391"),
 ("mam ctverec o strane 10 a v nem kruh vypocitej obsah toho co nepohlcuje kruh", "21,5"),
 ("treba mam ctverec se stranou 6 cm a uvnitr kruh, chci obsah toho co nezakryva kruh", "7,74"),
 ("ctverec ma stranu 8 a v nem je kruh. kolik zbyva?", "13,76"), ("5+5", "10"), ("100-37", "63"), ("144/12", "12"), ("2x=10", "5"),
 ("x-7=3 kolik je x", "10"), ("kolik je 25% z 80", "20"), ("x^2-5x+6=0", "3"), ("obsah kruhu s polomerem 5", "78,5"),
 ("2+3*4", "14"), ("(2+3)*4", "20"), ("5x-3=2x+9", "4"), ("prosim te spocitej mi 345+678", "1023"), ("2 na 8", "256"),
 ("mam 15 jablek a 6 snim kolik mi zbyde", "9"), ("odmocnina ze 144", "12"), ("1/2+1/3", "5/6"), ("10-x=4", "6"), ("7*8", "56"),
 ("je 91 prvocislo", "7·13"), ("obdelnik 5 a 8 cm obsah", "40"), ("trojuhelnik zakladna 6 vyska 4 obsah", "12"), ("x/4=5", "20")]
ok = 0
for q, r in Q:
    a = ask(q, sys.argv[1] if len(sys.argv) > 1 else "matikar-1.1-3.7M")[1]
    g = bool(re.search(rf"(?<![\d,/]){re.escape(r)}(?![\d/]|,\d)", a.split("=", 1)[-1] if "=" in a else a)); ok += g
    print("✓" if g else "✗", q, "->", a)
print(f"{ok}/{len(Q)}")
