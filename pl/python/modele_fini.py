# Verification finie du §3 : valeurs I ou B (bottom), application I x = x, B x = B
import itertools
ATOMS=['p1','p2']
def wffs(d):
    S=['bot']+ATOMS
    for _ in range(d):
        S=list(set(S+[('imp',a,b) for a in S for b in S]))
    return S
def val(t,v):
    if t=='bot': return 0
    if isinstance(t,str): return v[t]
    return int((not val(t[1],v)) or val(t[2],v))
def taut(t): return all(val(t,dict(zip(ATOMS,b))) for b in itertools.product([0,1],repeat=len(ATOMS)))
J='junk'                       # element non wff (r(d) non total ou autre symbole)
def isw(x): return x!=J
def imp(a,b): return ('imp',a,b) if isw(a) and isw(b) else J
def prop(x): return 'I' if isw(x) else 'B'
def thm(x): return 'I' if isw(x) and taut(x) else 'B'
def app(f,x): return x if f=='I' else 'B'
def A(*xs):
    r=xs[0]
    for x in xs[1:]: r=app(r,x)
    return r
pool=wffs(2)+[J]
print('elements:',len(pool))
bad=0; n=0
def chk(nom,l,r):
    global bad,n
    n+=1
    if l!=r:
        bad+=1
        if bad<10: print('ECHEC',nom,l,r)
assert prop('bot')=='I'
for a in pool:
    for b in pool:
        chk('PIMP',A(prop(a),prop(b),prop(imp(a,b))),A(prop(a),prop(b),'I'))
        chk('AK',A(prop(a),prop(b),thm(imp(a,imp(b,a)))),A(prop(a),prop(b),'I'))
        chk('MP',A(thm(imp(a,b)),thm(a),thm(b)),A(thm(imp(a,b)),thm(a),'I'))   # MP : gardes thm seulement
    chk('RPA',A(prop(a),thm(imp(imp(imp(a,'bot'),'bot'),a))),A(prop(a),'I'))
    for b in pool:
        for c in pool:
            S=imp(imp(a,imp(b,c)),imp(imp(a,b),imp(a,c)))
            chk('AS',A(prop(a),prop(b),prop(c),thm(S)),A(prop(a),prop(b),prop(c),'I'))
print('equations testees:',n,' echecs:',bad)
# contre-tests : le test doit discriminer
c1=sum(1 for b in pool if thm(b)!='I')
print("contre-test 1 : 'thm b = I' pris isolement faux pour",c1,"elements sur",len(pool))
c2=sum(1 for a in pool for b in pool if A(thm(imp(a,b)),thm(a),thm(b))!='I')
print("contre-test 2 : conclusion de MP sans hypotheses (thm (imp a b) (thm a (thm b)) = I) fausse pour",c2,"couples")
c3=sum(1 for a in pool for b in pool if A(thm(a),thm(b))!=A(thm(a),'I'))
print("contre-test 3 : MP sans la garde thm (imp a b) (thm a seul) : echecs",c3)
# variante : MP a quatre gardes (prop a, prop b, thm (imp a b), thm a) ; meme resultat
v4=sum(1 for a in pool for b in pool
       if A(prop(a),prop(b),thm(imp(a,b)),thm(a),thm(b))!=A(prop(a),prop(b),thm(imp(a,b)),thm(a),'I'))
print("variante a quatre gardes : echecs",v4,"(les gardes prop de MP sont redondantes dans ce modele)")
