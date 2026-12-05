# Implementation fidele (autant que je la comprends) de left/right de la logique demonstrative
import re, sys
sys.setrecursionlimit(20000)
# noeuds: ('v',n) ('s',nom) ('l',b) ('a',f,x) ('eq',a,b) ('semi',x,y) ('dol',x)
def kids(t):
    k=t[0]
    if k in('v','s'): return []
    if k in('l','dol'): return [t[1]]
    return [t[1],t[2]]
def rebuild(t,ks):
    k=t[0]
    if k in('l','dol'): return (k,ks[0])
    return (k,ks[0],ks[1])
def shift(d,c,t):
    if t[0]=='v': return ('v',t[1]+d) if t[1]>=c else t
    if t[0]=='s': return t
    if t[0]=='l': return ('l',shift(d,c+1,t[1]))
    return rebuild(t,[shift(d,c,u) for u in kids(t)])
def subst(j,s,t):
    if t[0]=='v': return s if t[1]==j else t
    if t[0]=='s': return t
    if t[0]=='l': return ('l',subst(j+1,shift(1,1,s),t[1]))
    return rebuild(t,[subst(j,s,u) for u in kids(t)])
def beta(b,a): return shift(-1,1,subst(1,shift(1,1,a),b))
def occurs(j,t):
    if t[0]=='v': return t[1]==j
    if t[0]=='s': return False
    if t[0]=='l': return occurs(j+1,t[1])
    return any(occurs(j,u) for u in kids(t))
def step(t):
    if t[0]=='a' and t[1][0]=='l': return beta(t[1][1],t[2])
    ks=kids(t)
    for i,u in enumerate(ks):
        r=step(u)
        if r is not None:
            n=list(ks); n[i]=r; return rebuild(t,n)
    return None
def eta(t):
    if t[0]=='l':
        b=t[1]
        if b[0]=='a' and b[2]==('v',1) and not occurs(1,b[1]): return shift(-1,1,b[1])
    ks=kids(t)
    for i,u in enumerate(ks):
        r=eta(u)
        if r is not None:
            n=list(ks); n[i]=r; return rebuild(t,n)
    return None
def nf(t,fuel=200000):
    for _ in range(fuel):
        r=step(t)
        if r is None:
            r=eta(t)
            if r is None: return t
        t=r
    raise Exception('fuel')
def equiv(a,b):
    try: return nf(a)==nf(b)
    except Exception: return False
# ---- affichage
def show(t):
    k=t[0]
    if k=='v': return "'"*(t[1]-1)+'*'
    if k=='s': return t[1]
    if k=='l': return '['+show(t[1])+']'
    if k=='a':
        f,x=t[1],t[2]
        fs=show(f)
        if f[0] in('eq','semi','dol'): fs='('+fs+')'
        xs=show(x)
        if x[0] in('a','eq','semi','dol'): xs='('+xs+')'
        return fs+' '+xs
    if k=='eq': return show(t[1])+' = '+show(t[2]) if False else '('+show(t[1])+' = '+show(t[2])+')'
    if k=='semi': return '('+show(t[1])+' ; '+show(t[2])+')'
    if k=='dol': return '$('+show(t[1])+')'
# ---- conclusion
def concl(e):
    k=e[0]
    if k in('v','s'): return (e,e)
    if k=='l':
        L,R=concl(e[1]); return (('l',L),('l',R))
    if k=='a':
        Lf,Rf=concl(e[1]); Lx,Rx=concl(e[2]); return (('a',Lf,Lx),('a',Rf,Rx))
    if k=='eq': return (e[1],e[2])
    if k=='dol':
        L,R=concl(e[1]); return (nf(L),nf(R))
    if k=='semi':
        a,b=concl(e[1]); c,d=concl(e[2])
        if equiv(a,c): return (b,d)
        if equiv(b,c): return (a,d)
        if equiv(a,d): return (b,c)
        if equiv(b,d): return (a,c)
        return (e,e)
# ---- parseur (variables nommees via ^x ; macros via &)
macros={}
def tok(s): return re.findall(r"\[|\]|\(|\)|\*|'|=|;|\$|\^|[A-Za-z_][A-Za-z0-9_]*",s)
def parse(s):
    ts=tok(s); pos=[0]
    def peek(): return ts[pos[0]] if pos[0]<len(ts) else None
    def nxt(): p=pos[0]; pos[0]+=1; return ts[p]
    def atom(env):
        t=peek()
        if t=="'":
            n=1
            while peek()=="'": nxt(); n+=1
            assert nxt()=='*'; return ('v',n)
        if t=='*': nxt(); return ('v',1)
        if t=='[': nxt(); e=seq(['*']+env); assert nxt()==']'; return ('l',e)
        if t=='(': nxt(); e=seq(env); assert nxt()==')'; return e
        nxt()
        if t in env: return ('v',env.index(t)+1)
        if t in macros: return macros[t]
        return ('s',t)
    def prefix(env):
        t=peek()
        if t=='$': nxt(); return ('dol',prefix(env))
        if t=='^': nxt(); x=nxt(); return ('l',prefix([x]+env))
        return atom(env)
    def app(env):
        e=prefix(env)
        while peek() not in (None,']',')','=',';'): e=('a',e,prefix(env))
        return e
    def eq(env):
        e=app(env)
        if peek()=='=': nxt(); return ('eq',e,app(env))
        return e
    def seq(env):
        e=eq(env)
        while peek()==';': nxt(); e=('semi',e,eq(env))
        return e
    e=seq([]); assert pos[0]==len(ts),(ts,pos[0]); return e
