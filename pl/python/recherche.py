# Prototype : recherche automatique d'une demonstration d telle que left(d)=l et right(d)=r.
# La recherche est EXTERIEURE au noyau : tout resultat est reverifie par faith.concl.
#
# Partie A : theories equationnelles (exemple du monoide, section 3.1) par reecriture
#            en largeur ; la demonstration est une chaine de ';' d'instances d'axiomes
#            placees dans un contexte par application d'un lambda puis '$'.
# Partie B : logique D+T (fragment imp) : fermeture sous MP des instances de K et S,
#            puis fabrication de la demonstration avec deriv_lib.
#
# Utilisation : python3 recherche.py
import sys, itertools
from collections import deque
import faith
from faith import parse, concl, equiv, show, nf

# ---------------------------------------------------------------- Partie A
def app(f, *xs):
    for x in xs: f = ('a', f, x)
    return f
def sym_(n): return ('s', n)
def size(t):
    if t[0] == 'a': return 1 + size(t[1]) + size(t[2])
    return 1
def match(p, t, sub):
    """filtrage du premier ordre de p (variables ('p',i)) contre t"""
    if p[0] == 'p':
        if p[1] in sub: return sub if sub[p[1]] == t else None
        s = dict(sub); s[p[1]] = t; return s
    if p[0] != t[0]: return None
    if p[0] == 's': return sub if p[1] == t[1] else None
    if p[0] == 'a':
        s = match(p[1], t[1], sub)
        return None if s is None else match(p[2], t[2], s)
    return None
def inst(p, sub):
    if p[0] == 'p': return sub[p[1]]
    if p[0] == 'a': return ('a', inst(p[1], sub), inst(p[2], sub))
    return p
def pvars(p):
    if p[0] == 'p': return {p[1]}
    if p[0] == 'a': return pvars(p[1]) | pvars(p[2])
    return set()
def positions(t, path=()):
    yield path, t
    if t[0] == 'a':
        yield from positions(t[1], path + (1,))
        yield from positions(t[2], path + (2,))
def plug(t, path, new):
    if not path: return new
    if path[0] == 1: return ('a', plug(t[1], path[1:], new), t[2])
    return ('a', t[1], plug(t[2], path[1:], new))
def context(t, path):
    """terme avec trou ('v',1) a la position path (le terme est clos : pas de lambda)"""
    return plug(t, path, ('v', 1))

class Equations:
    def __init__(self, axioms):
        # axioms : liste (nom, nb_variables, source_nommee, lhs, rhs)
        self.ax = axioms
        for nom, n, src, l, r in axioms:
            faith.macros[nom] = parse(src)
    def steps(self, t, bound):
        """voisins de t : (t', preuve de (t, t'))"""
        out = []
        for nom, n, src, L, R in self.ax:
            for (a, b, rev) in ((L, R, False), (R, L, True)):
                if not pvars(b) <= pvars(a): continue      # variables non determinees
                for path, sub_t in positions(t):
                    s = match(a, sub_t, {})
                    if s is None or len(s) != n: continue
                    new = inst(b, s)
                    t2 = plug(t, path, new)
                    if t2 == t or size(t2) > bound: continue
                    args = [s[i] for i in range(n)]
                    I = ('dol', app(faith.macros[nom], *args))        # (sL, sR)
                    if rev:                                           # symetrie : I ; (sL = sL)
                        sl = inst(L, s)
                        I = ('semi', I, ('eq', sl, sl))
                    if path:                                          # congruence dans le contexte
                        ctx = context(t, path)
                        I = ('dol', ('a', ('l', ctx), I))
                    out.append((t2, I))
        return out
    def prouve(self, l, r, profondeur=6, bornes=None, maxnoeuds=200000):
        l, r = nf(l), nf(r)
        bound = (bornes if bornes else max(size(l), size(r)) + 5)
        seen = {l: None}; q = deque([(l, 0)])
        while q:
            t, d = q.popleft()
            if t == r: break
            if d >= profondeur: continue
            for t2, I in self.steps(t, bound):
                if t2 not in seen:
                    seen[t2] = (t, I); q.append((t2, d + 1))
                    if len(seen) > maxnoeuds: return None
        if r not in seen: return None
        chain = []; t = r
        while seen[t] is not None:
            p, I = seen[t]; chain.append(I); t = p
        chain.reverse()
        if not chain: return ('eq', l, l)
        e = chain[0]
        for I in chain[1:]: e = ('semi', e, I)
        return e

def verifie(e, l, r):
    L, R = concl(e)
    return equiv(L, l) and equiv(R, r)

def tests_monoide():
    m, e, e2 = sym_('m'), sym_('e'), sym_('e2')
    a, b, c, d = map(sym_, 'abcd')
    M = lambda x, y: app(m, x, y)
    P = lambda i: ('p', i)
    axioms = [
        ('lid',  1, '^x (m e x = x)',           M(e, P(0)), P(0)),
        ('rid',  1, '^x (m x e = x)',           M(P(0), e), P(0)),
        ('assoc',3, '^x ^y ^z (m (m x y) z = m x (m y z))', M(M(P(0), P(1)), P(2)), M(P(0), M(P(1), P(2)))),
        ('rid2', 1, '^x (m x e2 = x)',          M(P(0), e2), P(0)),
    ]
    th = Equations(axioms)
    cas = [
        ('unicite du neutre : e = e2',            e, e2),
        ('m e (m e a) = a',                       M(e, M(e, a)), a),
        ('m (m a e) e = a',                       M(M(a, e), e), a),
        ('m (m (m a b) c) d = m a (m b (m c d))', M(M(M(a, b), c), d), M(a, M(b, M(c, d)))),
        ('m (m a e) (m e b) = m a b',             M(M(a, e), M(e, b)), M(a, b)),
        ('a = b (non demontrable)',               a, b),
    ]
    print("== Partie A : monoide ==")
    for nom, l, r in cas:
        res = th.prouve(l, r, profondeur=5)
        if res is None:
            print(f"  {nom} : pas de demonstration trouvee"); continue
        ok = verifie(res, l, r)
        print(f"  {nom} : trouvee ({size_expr(res)} noeuds), verifiee par le noyau : {ok}")
        if nom.startswith('unicite') or nom.startswith('m e (m e a)'):
            print("     d =", show(res))
def size_expr(e):
    if e[0] in ('v', 's'): return 1
    if e[0] in ('l', 'dol'): return 1 + size_expr(e[1])
    return 1 + size_expr(e[1]) + size_expr(e[2])

# ---------------------------------------------------------------- Partie B
def imp(a, b): return ('imp', a, b)
def K(p, q): return imp(p, imp(q, p))
def Sx(p, q, r): return imp(imp(p, imp(q, r)), imp(imp(p, q), imp(p, r)))
def fsize(f): return 1 if isinstance(f, str) else 1 + fsize(f[1]) + fsize(f[2])
def sous_formules(f, acc):
    acc.add(f)
    if not isinstance(f, str):
        sous_formules(f[1], acc); sous_formules(f[2], acc)
    return acc
def cherche_hilbert(cible, atomes=('p1',), profondeur_pool=2, maxtaille=None):
    """fermeture en largeur sous MP des instances de K et S sur un pool de formules.
       retourne dict formule -> origine ('K',p,q) | ('S',p,q,r) | ('MP',a_imp_b,a)"""
    pool = set(atomes)
    for _ in range(profondeur_pool):
        pool |= {imp(a, b) for a in pool for b in pool}
    pool |= sous_formules(cible, set())
    origine = {}
    meilleur = {}          # formule -> ensemble des formules de sa demonstration (avec partage)
    for p in pool:
        for q in pool:
            f = K(p, q)
            if f not in origine: origine[f] = ('K', p, q); meilleur[f] = frozenset([f])
            for r in pool:
                f = Sx(p, q, r)
                if f not in origine: origine[f] = ('S', p, q, r); meilleur[f] = frozenset([f])
    # relaxation : on garde, pour chaque formule, la demonstration qui utilise le moins de formules distinctes
    changed = True
    while changed:
        changed = False
        for f in list(meilleur):
            if not (isinstance(f, tuple) and f[1] in meilleur): continue
            g = f[2]
            cand = meilleur[f] | meilleur[f[1]] | {g}
            if g not in meilleur or len(cand) < len(meilleur[g]):
                meilleur[g] = cand; origine[g] = ('MP', f, f[1]); changed = True
    return origine
def fabrique(cible, origine, D):
    """construit la demonstration avec deriv_lib (D) ; retourne le nom de l'expression"""
    memo = {}
    def go(f):
        if f in memo: return memo[f]
        o = origine[f]
        if o[0] == 'K': r = D.ax_k(o[1], o[2])
        elif o[0] == 'S': r = D.ax_s(o[1], o[2], o[3])
        else:
            m1 = go(o[1]); m2 = go(o[2])
            r = D.mp(m1, m2, o[2], f)
        memo[f] = r; return r
    return go(cible)
def sh(f): return f if isinstance(f, str) else f"(imp {sh(f[1])} {sh(f[2])})"
def tests_hilbert():
    import importlib
    print("== Partie B : D+T, fragment imp ==")
    cibles = [
        ('imp p1 p1', imp('p1', 'p1')),
        ('imp p1 (imp p1 p1)', imp('p1', imp('p1', 'p1'))),
        ('imp (imp p1 p1) (imp p1 p1)', imp(imp('p1', 'p1'), imp('p1', 'p1'))),
        ('imp (imp p1 (imp p1 p1)) (imp p1 p1)', imp(imp('p1', imp('p1', 'p1')), imp('p1', 'p1'))),
        ('p1 (non demontrable)', 'p1'),
    ]
    for nom, f in cibles:
        orig = cherche_hilbert(f, profondeur_pool=1 if fsize(f) > 7 else 2)
        if f not in orig:
            print(f"  {nom} : pas de demonstration trouvee dans le pool ({len(orig)} formules derivees)"); continue
        import deriv_lib as D
        D.defs.clear(); D.wp.clear(); D.cnt[0] = 0
        D.define('MP', "^a ^b (thm (imp a b) (thm a (thm b = [*])))")
        D.define('AK', "^a ^b (prop a (prop b (thm (imp a (imp b a)) = [*])))")
        D.define('AS', "^a ^b ^c (prop a (prop b (prop c (thm (imp (imp a (imp b c)) (imp (imp a b) (imp a c))) = [*]))))")
        D.define('PIMP', "^a ^b (prop a (prop b (prop (imp a b) = [*])))")
        D.define('P1', "prop p1 = [*]")
        nom_exp = fabrique(f, orig, D)
        L, R = [d for d in D.defs if d[0] == nom_exp][0][2]
        attendu = (nf(parse(f"thm {sh(f)}")), nf(parse("[*]")))
        ok = equiv(L, attendu[0]) and equiv(R, attendu[1])
        nsemi = sum(src.count(';') for _, src, _ in D.defs)
        print(f"  {nom} : trouvee ; {len(D.defs)} definitions, {nsemi} pas ';' ; verifiee par le noyau : {ok}")
if __name__ == '__main__':
    tests_monoide()
    tests_hilbert()
