# Test of the higher-order unification of backward_chaining.py --higher-order (Miller patterns): for each
# pair of terms (?x: logic variables, ^x: lambdas), the unifier found (each variable with its value in
# beta-eta normal form), "no unifier", and whether the case was incomplete (outside the patterns).
# Usage (from python/): python3 ../tests/scripts/ordre_sup.py
# ----------------------------------------------------------------------------------------------------
# Test de l'unification d'ordre superieur de backward_chaining.py --higher-order (motifs de Miller) : pour
# chaque paire de termes (?x : variables logiques, ^x : lambdas), l'unificateur trouve (chaque variable avec
# sa valeur en forme normale beta-eta), "no unifier", et si le cas etait incomplet (hors motif).
import sys, re
sys.path.insert(0, '.')
import backward_chaining as bc
from faith import show

paires = [
    ('all (^x (?P x))', 'all (^x (and (p x) (q x)))'),        # motif sous un lieur
    ('all (^x (and (?P x) (?Q x)))', 'all (^x (and (p x) (q x)))'),   # solutions eta-reduites
    ('all (^x (all (^y (?F y x))))', 'all (^x (all (^y (r x y))))'),  # arguments dans l'autre ordre
    ('all (^x (?Y))', 'all (^x (p x))'),                     # echappement : pas de solution
    ('all (^x (?F x x))', 'all (^x (p x))'),                 # pas un motif (argument repete) : incomplet
    ('all (^x (all (^y (?F x y))))', 'all (^x (all (^y (?F y x))))'),  # meme variable : elagage
    ('all (^x (all (^y (?F x))))', 'all (^x (all (^y (?G y))))'),      # deux variables : intersection vide
    ('all (^x (?F x))', 'all p'),                            # eta : ^x (?F x) est ?F
    ('ex ?F', 'ex (^x (r x a))'),                            # variable seule (premier ordre)
    ('?F a', 'p a'),                                         # hors motif : premier ordre, incomplet
    ('all (^x (?F x))', 'all (^x (?F (f x)))'),              # meme variable, argument hors motif : incomplet (?F constante)
    ('pair ?F (?F a)', 'pair (^x (g x x)) ?Z'),              # beta-reduction apres substitution
]

def lit(txt, noms):
    t, ns = bc.lire_but(txt)
    # numeros des variables : communs aux deux termes (noms de lire_but dans l'ordre d'apparition)
    table = {}
    for i, x in enumerate(ns):
        table[i] = noms.setdefault(x, len(noms))
    def ren(u):
        if u[0] == '?':
            return ('?', table[u[1]])
        if u[0] in ('v', 's'):
            return u
        return (u[0],) + tuple(ren(x) for x in u[1:])
    return ren(t)

bc.ORDRE_SUP[0] = True
for a_txt, b_txt in paires:
    noms = {}
    a, b = lit(a_txt, noms), lit(b_txt, noms)
    bc.INCOMPLET[0] = False
    bc.FRAIS_OS[0] = 10 ** 9
    s = bc.unifie(a, b, {})
    if s is None:
        res = 'no unifier'
    else:
        res = ', '.join('%s = %s' % (x, re.sub(r'\?10*(\d+)', lambda m: '?H%d' % int(m.group(1)), show(bc.sans_variables(bc.resout(('?', i), s), None))))
                        for x, i in sorted(noms.items(), key=lambda p: p[1]))
        res = res or 'equal'
        if bc.resout(a, s) != bc.resout(b, s):
            res += '   [ERROR: instances differ]'
    print('%s  =?=  %s\n  %s%s' % (a_txt, b_txt, res, '   (incomplete case)' if bc.INCOMPLET[0] else ''))
