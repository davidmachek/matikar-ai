"""Benchmark ZŠ/SŠ/VŠ: 900 úloh přes Ollamu (výsledky v README).
   python3 benchmark_900.py test                     kontrola hodnocení
   python3 benchmark_900.py matikar-1.1-3.7M 1       celý test, výsledek v big_<model>.json"""
import random,re,json,sys,time,math
from fractions import Fraction as F
from math import comb,factorial,gcd,lcm,perm
from concurrent.futures import ThreadPoolExecutor
import os,urllib.request
OPT={"num_thread":int(os.environ["NT"])} if os.environ.get("NT") else {}
def ask(m,p):
    r=urllib.request.Request("http://localhost:11434/api/chat",json.dumps(dict(model=m,messages=[dict(role="user",content=p)],stream=False,options=OPT)).encode(),{"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(r,timeout=120))
N=r"-?\d+(?:[.,]\d+)?(?:/\d+)?"
def nums(s):
    o=[]
    for x in re.findall(N,s):
        x=x.replace(",",".")
        a,_,b=x.partition("/")
        try:o.append(F(a)/F(b) if b else F(a))
        except ZeroDivisionError:pass
    return o
def norm(s):
    for a,b in {"−":"-","–":"-","²":"^2","³":"^3","⁴":"^4","·":"*","\u00a0":" "}.items(): s=s.replace(a,b)
    return re.sub(r"(?<=\d) (?=\d{3}\b)","",s)
R=random.Random(2026); r=R.randint
nz=lambda a,b:R.choice([i for i in range(a,b+1) if i])
PER=20; T=[]
def poly(c): # koeficienty od nejvyššího
    n=len(c)-1;s=""
    for i,a in enumerate(c):
        if not a: continue
        e=n-i; v="" if e==0 else "x" if e==1 else f"x^{e}"
        s+=("+" if a>0 and s else "-" if a<0 else "")+(str(abs(a)) if abs(a)!=1 or e==0 else "")+v
    return s or "0"
def val(c,x):
    v=F(0)
    for a in c: v=v*x+a
    return v
der=lambda c:[a*(len(c)-1-i) for i,a in enumerate(c[:-1])]
mat=lambda M:"["+",".join("["+",".join(map(str,q))+"]" for q in M)+"]"
def det(M): return M[0][0] if len(M)==1 else sum((-1)**j*M[0][j]*det([q[:j]+q[j+1:] for q in M[1:]]) for j in range(len(M)))
def cat(level,name,f,kind="num"):
    seen=set();k=0
    while len(seen)<PER:
        k+=1; assert k<5000,name
        p,e=f()
        if p in seen: continue
        seen.add(p); T.append((level,name,p,kind,e))
def ev(f): 
    def g():
        s=f(); return s,eval(re.sub(r"\d+",lambda m:f"F({m[0]})",s))
    return g
Z,S,V="ZŠ","SŠ","VŠ"
cat(Z,"sčítání 1-2 cifry",ev(lambda:f"{r(1,99)}+{r(1,99)}"))
cat(Z,"odčítání 1-2 cifry",ev(lambda:f"{r(1,99)}-{r(1,99)}"))
cat(Z,"sčítání 3 cifry",ev(lambda:f"{r(100,999)}+{r(100,999)}"))
cat(Z,"odčítání 3 cifry",ev(lambda:f"{r(100,999)}-{r(100,999)}"))
cat(Z,"sčítání 4-6 cifer",ev(lambda:f"{r(1000,999999)}+{r(1000,999999)}"))
cat(Z,"násobilka",ev(lambda:f"{r(2,12)}*{r(2,12)}"))
cat(Z,"násobení 2x2 cifry",ev(lambda:f"{r(12,99)}*{r(12,99)}"))
cat(Z,"násobení 3x3 cifry",ev(lambda:f"{r(100,999)}*{r(100,999)}"))
def f():
    b=r(2,12);q=r(3,99);return f"{b*q}/{b}",F(q)
cat(Z,"dělení beze zbytku",f)
def f():
    b=r(3,12);q=r(3,99);z=r(1,b-1);return f"{b*q+z}/{b}",(q,z)
cat(Z,"dělení se zbytkem",f,"div")
cat(Z,"priorita a závorky",ev(lambda:R.choice(["{}+{}*{}","({}+{})*{}","{}*{}-{}"]).format(r(2,15),r(2,15),r(2,15))))
cat(Z,"složené závorky",ev(lambda:f"({r(2,20)}+{r(2,20)})*{r(2,9)}-{r(2,30)}"))
def fr():
    b=r(2,12);return f"{r(1,b-1)}/{b}"
cat(Z,"zlomky + -",ev(lambda:fr()+R.choice("+-")+fr()))
cat(Z,"zlomky násobení",ev(lambda:fr()+"*"+fr()))
def f(): p=r(1,19)*5;n=r(1,50)*20;return f"{p}% z {n}",F(p*n,100)
cat(Z,"procenta",f)
def f(): a,b=r(4,60),r(4,60);return f"NSD({a}, {b})",F(gcd(a,b))
cat(Z,"NSD",f)
def f(): a,b=r(3,20),r(3,20);return f"NSN({a}, {b})",F(lcm(a,b))
cat(Z,"NSN",f)
def w():
    a,b,c=r(3,20),r(2,9),r(2,12)
    return R.choice([(f"Petr má {a+b} jablek a {b} sní. Kolik mu zbylo?",a),(f"Jana má {a} korun a dostane {b} korun. Kolik má celkem?",a+b),(f"V {b} krabicích je po {c} tužkách. Kolik je tužek celkem?",b*c),(f"Auto jede rychlostí {a*10} km/h {b} hodiny. Kolik km ujede?",a*10*b),(f"{b} rohlíky stojí {b*c} Kč. Kolik stojí {a} rohlíků?",a*c)])
cat(Z,"slovní úlohy",w)
def f():
    a,x,b=r(2,12),nz(-12,15),nz(-30,30);return f"{poly([a,b])}={a*x+b}",F(x)
cat(S,"lineární rovnice",f)
def f():
    a=r(5,12);c=r(2,a-1);x=nz(-9,12);b=nz(-30,30);return f"{poly([a,b])}={poly([c,(a-c)*x+b])}",F(x)
cat(S,"rovnice s x na obou stranách",f)
def f():
    a,b=nz(-10,10),nz(-10,10);return poly([1,-a-b,a*b])+"=0",[F(a),F(b)]
cat(S,"kvadratické rovnice",f,"set")
def f():
    while 1:
        a,b,c,d=[nz(-6,6) for _ in "abcd"];a,c=abs(a),abs(c)
        if a*d-b*c: break
    x,y=nz(-8,8),nz(-8,8);g=lambda a,b,e:poly([a,0]) + ("+" if b>0 else "-")+(str(abs(b)) if abs(b)>1 else "")+f"y={e}"
    return g(a,b,a*x+b*y)+", "+g(c,d,c*x+d*y),[F(x),F(y)]
cat(S,"soustavy 2 rovnic",f,"sys")
def f(): a,b=r(2,12),r(2,6);return f"{a}^{b}",F(a**b)
cat(S,"mocniny",f)
def f(): a=r(4,45);return f"sqrt({a*a})",F(a)
cat(S,"odmocniny",f)
def f(): a=r(2,10);b=r(2,6);return f"log_{a}({a**b})",F(b)
cat(S,"logaritmy",f)
def f(): a,b=r(2,9),r(2,6);return f"{a}^x={a**b}",F(b)
cat(S,"exponenciální rovnice",f)
def f(): a,d,n=r(1,20),nz(-6,9),r(5,30);return f"Aritmetická posloupnost: a1={a}, d={d}. Kolik je a{n}?",F(a+(n-1)*d)
cat(S,"aritmetická posloupnost",f)
def f(): a,q,n=r(1,6),r(2,4),r(3,6);return f"Geometrická posloupnost: a1={a}, q={q}. Kolik je a{n}?",F(a*q**(n-1))
cat(S,"geometrická posloupnost",f)
def f(): n=r(4,14);k=r(2,min(n-1,5));return f"Kombinační číslo C({n}, {k})",F(comb(n,k))
cat(S,"kombinační čísla",f)
def f():
    a,b,c=R.choice([(3,4,5),(5,12,13),(8,15,17),(7,24,25),(20,21,29)]);k=r(1,6);return f"Pravoúhlý trojúhelník má odvěsny {a*k} a {b*k}. Jak dlouhá je přepona?",F(c*k)
cat(S,"Pythagorova věta",f)
# --- vysoká škola
pc=lambda n:[nz(-6,6)]+[r(-9,9) for _ in range(n)]
def f(): c=pc(r(2,4));return "derivace "+poly(c),der(c)
cat(V,"derivace polynomu",f,"poly")
def f(): c=pc(3);x=r(-3,4);return f"f(x)={poly(c)}. Kolik je f'({x})?",val(der(c),x)
cat(V,"derivace v bodě",f)
def f(): c=pc(3);return "druhá derivace "+poly(c),der(der(c))
cat(V,"druhá derivace",f,"poly")
def f(): c=der(pc(r(2,3)));return "integrál "+poly(c),c
cat(V,"neurčitý integrál",f,"integ")
def f(): c=pc(r(2,3));a=r(0,2);b=a+r(1,3);return f"určitý integrál od {a} do {b} z {poly(der(c))}",val(c,b)-val(c,a)
cat(V,"určitý integrál",f)
def f(): a,b=r(-9,9),r(-9,9);return f"lim x->{a} ({poly([1,-a-b,a*b])})/({poly([1,-a])})",F(a-b)
cat(V,"limity 0/0",f)
def f(): a,b=nz(-9,9),r(1,9);return f"lim x->nekonečno ({poly([a,r(-9,9),r(-9,9)])})/({poly([b,r(-9,9),r(-9,9)])})",F(a,b)
cat(V,"limity v nekonečnu",f)
M=lambda n,k=9:[[r(-k,k) for _ in range(n)] for _ in range(n)]
def f(): m=M(2);return "determinant "+mat(m),F(det(m))
cat(V,"determinant 2x2",f)
def f(): m=M(3,5);return "determinant "+mat(m),F(det(m))
cat(V,"determinant 3x3",f)
def f(): a,b=M(2,6),M(2,6);return f"{mat(a)}*{mat(b)}",[F(sum(a[i][k]*b[k][j] for k in (0,1))) for i in (0,1) for j in (0,1)]
cat(V,"násobení matic 2x2",f,"list")
def f():
    a,b=r(-6,8),r(-6,8);k=r(1,4);return f"vlastní čísla matice {mat([[a+k,k],[b-a-k,b-k]])}",[F(a),F(b)]
def g():
    while 1:
        p,e=f(); m=json.loads(p.split("matice ")[1]); t=m[0][0]+m[1][1]; d=det(m); q=t*t-4*d
        if q>=0 and math.isqrt(q)**2==q: s=math.isqrt(q); return p,[F(t+s,2),F(t-s,2)]
cat(V,"vlastní čísla 2x2",g,"set")
def f():
    a,b,c,d=[nz(-9,9) for _ in "abcd"];g=lambda a,b:f"({a}{b:+d}i)";return g(a,b)+"*"+g(c,d),(a*c-b*d,a*d+b*c)
cat(V,"komplexní čísla",f,"cplx")
def f(): a,b,m=r(2,12),r(3,12),r(5,23);return f"{a}^{b} mod {m}",F(pow(a,b,m))
cat(V,"modulární mocnění",f)
def f():
    n=r(3,7);k=r(1,n-1);return f"Hodím {n}krát mincí. Jaká je pravděpodobnost, že padne přesně {k}krát panna?",F(comb(n,k),2**n)
cat(V,"binomické rozdělení",f)
def f(): a=r(1,9);p=r(1,5);q=r(p+1,9);return f"součet nekonečné řady: a1={a}, q={p}/{q}",a/(1-F(p,q))
cat(V,"nekonečné řady",f)
assert len(T)==900,len(T)
def pe(s): # výraz v x -> funkce
    s=re.sub(r"\s","",norm(s)).split("+C")[0].split("+c")[0].replace("⁵","^5").replace("⁶","^6").rstrip(".")
    if not s or not re.fullmatch(r"[\dx+\-*/^(),.]+",s): return None
    s=re.sub(r"(?<=[\dx)])(?=[x(])","*",s.replace(",","."))
    if re.search(r"\^\D|\^\d\d",s): return None
    s=re.sub(r"(?<![\w.^])(\d+)(?![\w.])",r"F(\1)",s).replace("^","**")
    try: h=eval("lambda x:"+s,{"F":F}); h(F(2)); return h
    except Exception: return None
def ok(k,e,c):
    n=norm(c); rhs=re.split("[=≈]",n)[-1]; q=nums(rhs)
    if k=="num": return q[:1]==[e]
    if k=="div": return q==[F(e[0]),F(e[1])]
    if k=="list": return [F(x) for x in re.findall(r"-?\d+",rhs)]==e
    v=[nums(x)[0] for x in re.split("[=≈]",n)[1:] if nums(x)]
    if k=="set": return set(v or q)==set(e) or (len(q)==2 and set(q)==set(e))
    if k=="sys": return v==e
    if k=="cplx":
        m=re.fullmatch(r"(-?\d+)?(?:([+-]?\d*)i)?",re.sub(r"\s|\*","",rhs).rstrip("."))
        if not m or not rhs.strip(): return False
        b=m[2]; b=0 if b is None else int(b+"1") if b in("","+","-") else int(b)
        return (int(m[1] or 0),b)==e
    h=pe(rhs)
    if not h: return False
    xs=[F(i) for i in range(-4,8)]
    try:
        if k=="poly": return all(h(x)==val(e,x) for x in xs)
        n1=len(e); C=[a/F(n1-i) for i,a in enumerate(e)]+[F(0)]
        return len({h(x)-val(C,x) for x in xs})==1
    except Exception: return False
def fmt(k,e): # vzorová správná odpověď pro test hodnocení
    s=lambda x:str(x)
    if k=="num":return "a = "+s(e)
    if k=="div":return f"a = {e[0]}, zbytek {e[1]}"
    if k=="list":return "A = [["+",".join(map(s,e))+"]]"
    if k=="set":return " nebo ".join("x = "+s(x) for x in e)
    if k=="sys":return f"x = {e[0]}, y = {e[1]}"
    if k=="cplx":return f"z = {e[0]}{e[1]:+d}i"
    if k=="poly":return "f' = "+poly(e)
    if k=="integ":
        n=len(e);return "F = "+"".join(f"+{F(a,n-i)}*x^{n-i}".replace("+-","-") for i,a in enumerate(e)if a).lstrip("+")+" + C" if any(e) else "F = 5"
if __name__=="__main__":
    if sys.argv[1]=="test":
        bad=[(t,fmt(t[3],t[4])) for t in T if not ok(t[3],t[4],fmt(t[3],t[4]))]
        print("správné vzory odmítnuté:",len(bad),bad[:5]); print("špatné přijaté:",sum(ok(t[3],t[4],"x = 987654") for t in T))
        for i in range(0,900,20): print(T[i][1],"|",T[i][2],"|",T[i][4])
        sys.exit()
    m,w=sys.argv[1],int(sys.argv[2]); sub=T[::int(sys.argv[3])] if len(sys.argv)>3 else T
    t=time.time()
    def go(t):
        try:c=ask(m,t[2])["message"]["content"];er=None
        except Exception as x:c="";er=repr(x)
        return dict(level=t[0],cat=t[1],p=t[2],e=str(t[4]),c=c,ok=bool(ok(t[3],t[4],c)),err=er)
    with ThreadPoolExecutor(w) as ex: o=list(ex.map(go,sub))
    if len(sub)==900: json.dump(o,open(f"big_{m}.json","w"),ensure_ascii=False,indent=1)
    print(m,len(o),"úloh",sum(x["ok"] for x in o),"správně, chyb API",sum(bool(x["err"]) for x in o),round(time.time()-t,1),"s",flush=True)
