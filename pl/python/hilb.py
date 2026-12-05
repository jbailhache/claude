import itertools, sys
def imp(a,b): return ('imp',a,b)
BOT='bot'
def gen(atoms,depth):
    F=set(atoms)
    for _ in range(depth):
        F|={imp(a,b) for a in F for b in F}
    return F
def K(p,q): return imp(p,imp(q,p))
def S_ok(p,q,r): return imp(imp(p,imp(q,r)),imp(imp(p,q),imp(p,r)))
def S_bad(p,q,r): return imp(imp(p,imp(q,r)),imp(imp(p,r),imp(q,r)))
def RPA(p): return imp(imp(imp(p,BOT),BOT),p)
def closure(S,pool):
    T=set()
    for p in pool:
        T.add(RPA(p))
        for q in pool:
            T.add(K(p,q))
            for r in pool: T.add(S(p,q,r))
    changed=True
    while changed:
        changed=False
        for t in list(T):
            if t[0]=='imp' if isinstance(t,tuple) else False:
                if t[1] in T and t[2] not in T:
                    T.add(t[2]); changed=True
    return T
pool=gen(['p1',BOT],2)
print(len(pool))
Tok=closure(S_ok,pool)
print('S ok: imp p1 p1 :',imp('p1','p1') in Tok,' bot :',BOT in Tok)
Tbad=closure(S_bad,pool)
print('S bad: bot derivable :',BOT in Tbad, ' imp p1 p1:',imp('p1','p1') in Tbad)
