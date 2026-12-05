from faith import *
import faith
defs=[]  # (name, source, (L,R))
def define(name,src):
    e=parse(src); L,R=concl(e)
    faith.macros[name]=e
    defs.append((name,src,(L,R)))
    return name,(L,R)
def sh(t): return show(t)
# clauses
define('MP',"^a ^b (thm (imp a b) (thm a (thm b = [*])))")
define('AK',"^a ^b (prop a (prop b (thm (imp a (imp b a)) = [*])))")
define('AS',"^a ^b ^c (prop a (prop b (prop c (thm (imp (imp a (imp b c)) (imp (imp a b) (imp a c))) = [*]))))")
define('PIMP',"^a ^b (prop a (prop b (prop (imp a b) = [*])))")
define('P1',"prop p1 = [*]")
cnt=[0]
def fresh(p):
    cnt[0]+=1; return f"{p}{cnt[0]}"
def discharge(name0, guards):
    """name0 : macro whose conclusion is (G1(G2..(XA)), G1(G2..(XB))) ; guards: names with conclusion (Gi, I)"""
    cur=name0
    A,B=[d for d in defs if d[0]==cur][0][2]
    for g in guards:
        G,_=[d for d in defs if d[0]==g][0][2]
        assert A[0]=='a' and B[0]=='a' and equiv(A[1],G) and equiv(B[1],G),(sh(A),sh(G))
        YA,YB=A[2],B[2]
        n1=fresh('s'); define(n1,f"({cur}) ; $({g} ({sh(YA)}))")
        n2=fresh('s'); define(n2,f"({n1}) ; $({g} ({sh(YB)}))")
        cur=n2; A,B=[d for d in defs if d[0]==cur][0][2]
    return cur
def imp(a,b): return ('imp',a,b)
def S(f): return f if isinstance(f,str) else f"(imp {S(f[1])} {S(f[2])})"
def S2(f): return f if isinstance(f,str) else f"(imp {S2(f[1])} {S2(f[2])})"
wp={}
def prop(f):
    if f in wp: return wp[f]
    if f=='p1': wp[f]='P1'; return 'P1'
    a=prop(f[1]); b=prop(f[2])
    c=fresh('c'); define(c,f"$(PIMP {S(f[1])} {S(f[2])})")
    r=discharge(c,[a,b]); wp[f]=r; return r
def ax_k(a,b):
    pa,pb=prop(a),prop(b); c=fresh('c'); define(c,f"$(AK {S(a)} {S(b)})")
    return discharge(c,[pa,pb])
def ax_s(a,b,cc):
    ps=[prop(a),prop(b),prop(cc)]; c=fresh('c'); define(c,f"$(AS {S(a)} {S(b)} {S(cc)})")
    return discharge(c,ps)
def mp(m1,m2,a,b):
    # MP n'a pas de garde prop : seulement thm (imp a b) et thm a
    c=fresh('c'); define(c,f"$(MP {S(a)} {S(b)})")
    return discharge(c,[m1,m2])
p='p1'
pp=imp(p,p); ppp=imp(p,pp)
t1=ax_s(p,pp,p)                    # (p->((p->p)->p)) -> ((p->(p->p)) -> (p->p))
a1=imp(p,imp(pp,p)); b1=imp(imp(p,pp),pp)
t2=ax_k(p,pp)                      # p->((p->p)->p)
t3=mp(t1,t2,a1,b1)                 # (p->(p->p))->(p->p)
t4=ax_k(p,p)                       # p->(p->p)
t5=mp(t3,t4,ppp,pp)
for n,src,(L,R) in defs: pass
L,R=[d for d in defs if d[0]==t5][0][2]
print("FINAL",t5,sh(L),'=',sh(R))
open('deriv_out.txt','w').write('\n'.join(f"& {n} {s}" for n,s,_ in defs[5:]))
print(len(defs))
for n,s,(L,R) in defs[5:]:
    if n in (t1,t2,t3,t4,t5): print(n,sh(L),'|',sh(R))
