# Test of the function recherche_preuve of the three search programs (backward_chaining.py,
# forward_chaining.py, equational_search.py) and of its result (bc.Resultat): exit code, state (proof,
# definitive no, not found, not handled), number of proofs, axioms not used by the method, start of the
# first proof, message. The programs' own output is not shown (redirected).
# Usage (from python/): python3 ../tests/scripts/recherche_preuve.py [PATH_TO_PL]
# ----------------------------------------------------------------------------------------------------
# Test de la fonction recherche_preuve des trois programmes de recherche et de son resultat (bc.Resultat) :
# code de sortie, etat (preuve, non definitif, pas trouve, non traite), nombre de preuves, axiomes non
# utilises par la methode, debut de la premiere preuve, message. La sortie des programmes n'est pas affichee.
import sys, io, contextlib
sys.path.insert(0, '.')
import backward_chaining as bc, forward_chaining as fc, equational_search as es

T = '../tests/scripts/'
pl = sys.argv[1] if len(sys.argv) > 1 else None
cas = [
    (bc, 'axioms_famille.prf', 'grandparent allan charles', '[*]', {}),
    (bc, 'axioms_famille.prf', 'parent charles allan', '[*]', {}),
    (bc, 'axioms_famille.prf', 'ancestor allan ?x', '[*]', {}),
    (bc, T + 'axioms_partage.prf', 'common brenda charles eve', '[*]', {'share': True}),
    (bc, T + 'axioms_groupe.prf', 'mul a b', '[*]', {}),
    (bc, T + 'axioms_peano.prf', 'plus ?a ?b (s (s zero))', '[*]', {'prof_termes': 1}),
    (bc, 'axioms_famille.prf', 'ancestor allan ?x', 'a', {}),
    (fc, 'axioms_famille.prf', 'parent charles allan', '[*]', {}),
    (fc, 'axioms_famille.prf', 'ancestor allan ?x', '[*]', {'magic': True}),
    (fc, T + 'axioms_peano.prf', 'plus ?a ?b (s (s zero))', '[*]', {'prof_termes': 3}),
    (es, T + 'axioms_groupe.prf', 'inv (inv a)', 'a', {}),
    (es, T + 'axioms_groupe.prf', 'mul a b', 'mul b a', {'max': 500}),
    (es, T + 'axioms_groupe.prf', 'mul a b', 'mul b a', {'complete': True}),
    (es, T + 'axioms_groupe.prf', 'mul ?x a', 'e', {'complete': True}),
    (es, T + 'axioms_groupe.prf', 'mul ?x a', '[*]', {}),
    (es, T + 'axioms_groupe.prf', 'mul (mul a ?x) ?y', 'b', {'complete': True, 'reponses': 3, 'share': True}),
    (es, T + 'axioms_monoide_commutatif.prf', 'plus a b', 'plus b a', {'ordered': True}),
    (es, 'axioms_famille.prf', 'grandparent allan charles', '[*]', {}),
]
for m, f, l, r, o in cas:
    o = dict(o, pl=pl)
    with contextlib.redirect_stdout(io.StringIO()):
        res = m.recherche_preuve(f, l, r, o)
    preuve = res.preuve or ''
    print('%s %s "%s" "%s" %s' % (m.__name__, f.replace(T, ''), l, r,
                                   ' '.join('%s=%s' % kv for kv in sorted(o.items()) if kv[0] != 'pl')))
    print('  code %s, %s, %d proof(s), ignored: %s, lemmas: %s' % (res.code, res.etat, len(res.preuves),
          ', '.join(res.ignores) or 'none', 'yes' if res.lemmes else 'no'))
    print('  proof: %s' % (preuve[:70] + ('...' if len(preuve) > 70 else '') or '-'))
    print('  info: %s' % (res.info or '-'))
