# Implementation fidele (autant que je la comprends) de left/right de la logique demonstrative
import re, sys
sys.setrecursionlimit(20000)
# noeuds: ('v',n) ('s',nom) ('l',b) ('a',f,x) ('eq',a,b) ('semi',x,y) ('dol',x) ('red',x)
def kids(t):
    k=t[0]
    if k in('v','s'): return []
    if k in('l','dol','red'): return [t[1]]
    return [t[1],t[2]]
def rebuild(t,ks):
    k=t[0]
    if k in('l','dol','red'): return (k,ks[0])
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
        if f[0] in('eq','semi','dol','red'): fs='('+fs+')'
        xs=show(x)
        if x[0] in('a','eq','semi','dol','red'): xs='('+xs+')'
        return fs+' '+xs
    if k=='eq': return show(t[1])+' = '+show(t[2]) if False else '('+show(t[1])+' = '+show(t[2])+')'
    if k=='semi': return '('+show(t[1])+' ; '+show(t[2])+')'
    if k=='dol': return '$('+show(t[1])+')'
    if k=='red': return '@('+show(t[1])+')'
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
    if k=='red':   # @ (RED of pl-v12 to pl-v15): conclusion of the reduced proof
        return concl(nf(e[1]))
    if k=='semi':
        a,b=concl(e[1]); c,d=concl(e[2])
        if equiv(a,c): return (b,d)
        if equiv(b,c): return (a,d)
        if equiv(a,d): return (b,c)
        if equiv(b,d): return (a,c)
        return (e,e)
# ---- abstraction ^v b, as lambda in pl-v15: v is any expression (a symbol, a defined name, a term); every
# occurrence of v in b is replaced by the index of the new binder, also inside the definitions used in b
# (the symbol x of ^x is captured in a name defined before); ^v (f v) with v not in f is f (eta, as pl).
# ---- abstraction ^v b comme lambda de pl-v15 : toute occurrence de v dans b, aussi dans les definitions.
def contient(t,v):
    if t==v: return True
    return any(contient(u,v) for u in kids(t))
def abstrait(v,t,k):
    if t==v: return ('v',k)
    if t[0] in('v','s'): return t
    if t[0]=='l': return ('l',abstrait(v,t[1],k+1))
    return rebuild(t,[abstrait(v,u,k) for u in kids(t)])
def abstraction(v,b):
    if b[0]=='a' and b[2]==v and not contient(b[1],v): return b[1]
    return ('l',abstrait(v,b,1) if contient(b,v) else b)
# ---- parseur (variables nommees via ^x ; macros via &)
macros={}
def tok(s): return re.findall(r"\[|\]|\(|\)|\*|'|=|;|\$|@|\^|\|\||\||[A-Za-z_][A-Za-z0-9_]*",s)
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
        if t=='@': nxt(); return ('red',prefix(env))
        if t=='^': nxt(); v=prefix(env); return abstraction(v,prefix(env))
        if t=='|': nxt(); S=prefix(env); P=prefix(env); return assertion(S,P)
        if t=='||': nxt(); S=prefix(env); P=prefix(env); return assertion(S,P,True)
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

# ---- assertions | S P (as in pl-v15): S (usually the statement, an axiom a = b) and P (its proof) must
# have the same conclusion, exactly ($ S and $ P compare them after reduction). Checked while parsing; the
# result is P, a proof of something true even if the assertion fails. Verdicts: 'true', 'false'
# (different conclusions in normal form), 'not verified' (different, not in normal form, or a reduction
# that does not end within the fuel of nf).
# Sealed assertions || S P: same check; if true, the result is the axiom l = r (the common conclusion:
# opacity, P is not used any more); otherwise P, as for | S P.
# ---- assertions | S P (comme dans pl-v15), verifiees a la lecture ; le resultat est P.
# ---- assertions scellees || S P : si vraie, le resultat est l'axiome l = r (conclusion commune), sinon P.
assertions=[]        # (verdict, S, P, conclusion of S, conclusion of P, sealed), in reading order
AFFICHE=[False]      # True: print each assertion when it is read (python3 faith.py)
SILENCE_VRAIES=[False]   # -a: do not print the assertions that are true
def normale(t): return step(t) is None and eta(t) is None
def assertion(S,P,scelle=False):
    try: cs=concl(S); cp=concl(P)
    except Exception: cs=cp=None
    if cs is not None and cs==cp: v='true'
    elif cs is not None and all(normale(u) for u in cs+cp): v='false'
    else: v='not verified'
    assertions.append((v,S,P,cs,cp,scelle))
    if AFFICHE[0] and not (v=='true' and SILENCE_VRAIES[0]): print(message_assertion(assertions[-1]))
    if scelle and v=='true': return ('eq',cs[0],cs[1])
    return P
def message_assertion(a):
    v,S,P,cs,cp,scelle=a
    a_=('Sealed a' if scelle else 'A')
    if v=='true':
        return ('%sssertion true : same conclusion for\n    %s\nand %s\nBoth prove :\n       %s\nequals %s%s'
                % (a_,show(S),show(P),show(cs[0]),show(cs[1]),
                   '\nSealed : reads as the statement, not as the proof' if scelle else ''))
    tete=(a_+'ssertion false :' if v=='false' else
          a_+'ssertion not verified (conclusions differ, not in normal form; use $ to compare after reduction) :')
    fin='\nNot sealed : reads as the proof' if scelle else ''
    if cs is None:
        return tete+'\n(a conclusion could not be computed: reduction without end within the fuel)'+fin
    d=[cs[0]!=cp[0],cs[1]!=cp[1]]
    m=lambda u,i: show(u)+(' <===' if d[i] else '')
    return '%s\n%s proves :\n       %s\nequals %s\n%s proves :\n       %s\nequals %s%s' % (
        tete,show(S),m(cs[0],0),m(cs[1],1),show(P),m(cp[0],0),m(cp[1],1),fin)
def code_assertions():
    """2 if an assertion is false, otherwise 3 if one is not verified, otherwise 0 (as pl-v15)."""
    vs=[a[0] for a in assertions]
    return 2 if 'false' in vs else 3 if 'not verified' in vs else 0
def verifie_script(texte):
    """Reads the definitions '& name expr.' and expressions 'expr.' of a script (comments # removed),
    checking its assertions; returns the exit code (1 if a statement cannot be read)."""
    code=0
    for enonce in re.sub(r'#[^\n]*','',texte).split('.'):
        enonce=enonce.strip()
        if not enonce: continue
        m=re.match(r'[&{]\s*([A-Za-z_][A-Za-z0-9_]*)\s+(.*)$',enonce,re.S)
        try:
            if m: macros[m.group(1)]=parse(m.group(2))
            else: parse(enonce)
        except Exception:
            print('cannot read: '+' '.join(enonce.split())); code=1
    return code or code_assertions()
if __name__=='__main__':
    args=[x for x in sys.argv[1:] if x!='-a']
    if len(args)!=1:
        print('usage: python3 faith.py [-a] FILE.prf   (checks the assertions | S P and || S P of the script)'); sys.exit(1)
    SILENCE_VRAIES[0]='-a' in sys.argv[1:]; AFFICHE[0]=True
    try: texte=open(args[0]).read()
    except OSError: print('Cannot open file %s.' % args[0]); sys.exit(1)
    sys.exit(verifie_script(texte))
