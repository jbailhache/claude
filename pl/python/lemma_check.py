# Verification mecanique des hypotheses et des conclusions des lemmes (normalisation, borne)
import sys, random
sys.setrecursionlimit(200000)
from deriv_lib import *
import faith
from faith import step, eta, occurs, nf, parse, concl, show, equiv, kids
I=('l',('v',1))

def spine(t):
    args=[]
    while t[0]=='a': args.append(t[2]); t=t[1]
    return t,args[::-1]
def is_delta(t,k):
    """donnee ouverte : t in Delta({x1..xk}) ; x_i = ('v',i), 1<=i<=k"""
    if t[0]=='s': return True
    if t[0]=='v': return 1<=t[1]<=k
    if t==I: return True
    if t[0]=='a':
        h,args=spine(t)
        return h[0]=='s' and all(is_delta(a,k) for a in args)
    return False
def is_lam_eta(t):
    k=0
    while t[0]=='l':
        t=t[1]; k+=1
    if not is_delta(t,k): return False
    if k>=1 and t[0]=='a' and t[2]==('v',1) and not occurs(1,t[1]): return False   # patron eta
    return True
def in_P(t):
    while True:
        if is_lam_eta(t): return True
        if t[0]=='a' and is_delta(t[2],0): t=t[1]; continue
        return False
def n_redex(t):
    c=0
    if t[0]=='a' and t[1][0]=='l': c+=1
    if t[0]=='l':
        b=t[1]
        if b[0]=='a' and b[2]==('v',1) and not occurs(1,b[1]): c+=1
    return c+sum(n_redex(u) for u in kids(t))
def run(t):
    """reduit t (une seule strategie suffit : on verifie <=1 redex a chaque etape) ; renvoie (pas, nf)"""
    h,args=spine(t); nargs=len(args) if h[0]=='l' else 0
    steps=0
    assert n_redex(t)<=1,('plusieurs redex',show(t))
    while True:
        r=step(t)
        if r is None:
            r=eta(t)
            if r is None: break
        t=r; steps+=1
        assert n_redex(t)<=1,('plusieurs redex apres pas',show(t))
    return steps,nargs,t

stats=dict(dol=0,maxsteps=0,maxargs=0,viol=[],semi=0,dist={})
memoC={}
def C(e):
    key=id(e)
    if key in memoC: return memoC[key][0]
    k=e[0]
    if k in('v','s'): r=(e,e)
    elif k=='l':
        L,R=C(e[1]); r=(('l',L),('l',R))
    elif k=='a':
        Lf,Rf=C(e[1]); Lx,Rx=C(e[2]); r=(('a',Lf,Lx),('a',Rf,Rx))
    elif k=='eq': r=(e[1],e[2])
    elif k=='dol':
        L,R=C(e[1]); out=[]
        for t in (L,R):
            if not in_P(t): stats['viol'].append(('hors classe P',show(t)[:80]))
            s,n,u=run(t); stats['dol']+=1
            stats['maxsteps']=max(stats['maxsteps'],s); stats['maxargs']=max(stats['maxargs'],n)
            stats['dist'][(s,n)]=stats['dist'].get((s,n),0)+1
            if s>n: stats['viol'].append(('pas>args',s,n))
            if not is_lam_eta(u): stats['viol'].append(('resultat hors Lambda_eta',show(u)[:80]))
            out.append(u)
        r=tuple(out)
    elif k=='semi':
        a,b=C(e[1]); c,d=C(e[2]); stats['semi']+=1
        if a==c: r=(b,d)
        elif b==c: r=(a,d)
        elif a==d: r=(b,c)
        elif b==d: r=(a,c)
        else: stats['viol'].append(('; echoue',)); r=(e,e)
        for t in r:
            if not is_lam_eta(t): stats['viol'].append(('composante de ; hors Lambda_eta',show(t)[:80]))
    memoC[key]=(r,e); return r

# --- appartenance de l'expression au fragment E
memoM={}
def pure(e):
    k=e[0]
    if k in('v','s'): return True
    if k in('dol','semi'): return False
    return all(pure(u) for u in kids(e))
def data_expr(e):
    return e[0] in('v','s','l','a') and pure(e) and ('eq' not in repr(e)) and is_delta(e,0)
def M(e):
    key=id(e)
    if key in memoM: return memoM[key]
    k=e[0]
    if k in('l','eq'):
        L,R=C(e); ok=pure(e) and is_lam_eta(L) and is_lam_eta(R)
    elif k=='dol':
        h,args=spine(e[1]); ok=M(h) and all(data_expr(a) for a in args) and h[0] in('l','eq','dol','semi')
    elif k=='semi': ok=M(e[1]) and M(e[2])
    else: ok=False
    memoM[key]=ok; return ok

# --- clauses
define('RPA',"^a (prop a (thm (imp (imp (imp a bot) bot) a) = [*]))")
define('PBOT',"prop bot = [*]"); define('P2',"prop p2 = [*]"); define('P3',"prop p3 = [*]")
print("clauses/axiomes : composantes dans Lambda_eta ?")
for n,src,_ in defs:
    L,R=concl(parse(src)); print(' ',n,is_lam_eta(L),is_lam_eta(R))
# --- derivation p -> p
p='p1'; pp=imp(p,p); ppp=imp(p,pp)
t1=ax_s(p,pp,p); a1=imp(p,imp(pp,p)); b1=imp(imp(p,pp),pp)
t2=ax_k(p,pp); t3=mp(t1,t2,a1,b1); t4=ax_k(p,p); t5=mp(t3,t4,ppp,pp)
# --- derivations aleatoires (meme generateur que typrun2)
wp['p2']='P2'; wp['p3']='P3'; wp['bot']='PBOT'
random.seed(7); atoms=['p1','p2','p3','bot']
def rw(d):
    if d==0 or random.random()<0.3: return random.choice(atoms)
    return imp(rw(d-1),rw(d-1))
def ax_r(a):
    pa=prop(a); c=fresh('c'); define(c,f"$(RPA {S(a)})"); return discharge(c,[pa])
pool={}
for it in range(30):
    k=random.choice('KSRMMM'); a=rw(2); b=rw(1); c=rw(1)
    if k=='K': pool[imp(a,imp(b,a))]=ax_k(a,b)
    elif k=='S': pool[imp(imp(a,imp(b,c)),imp(imp(a,b),imp(a,c)))]=ax_s(a,b,c)
    elif k=='R': pool[imp(imp(imp(a,'bot'),'bot'),a)]=ax_r(a)
    elif pool:
        X=random.choice(list(pool.keys())); bb=rw(1); kk=ax_k(X,bb)
        pool[imp(bb,X)]=mp(kk,pool[X],X,imp(bb,X))
    for f,nm in list(pool.items()):
        if isinstance(f,tuple) and f[1] in pool and f[2] not in pool:
            pool[f[2]]=mp(nm,pool[f[1]],f[1],f[2])
# --- verification : chaque definition (sauf les clauses) est dans le fragment E et verifie les invariants
nonE=[]; total=0
mismatch=[]
for n,src,LR in defs:
    e=faith.macros[n]; total+=1
    if not M(e): nonE.append(n)
    r=C(e)
    if r!=LR: mismatch.append(n)
print("definitions :",total,"; hors fragment E :",nonE,"; conclusion differente de faith.concl :",mismatch)
print("noeuds $ evalues :",stats['dol'],"; ; evalues :",stats['semi'])
print("pas max :",stats['maxsteps'],"; nb d'arguments max :",stats['maxargs'])
print("repartition (pas, arguments) :",sorted(stats['dist'].items()))
print("violations :",stats['viol'][:5],len(stats['viol']))
