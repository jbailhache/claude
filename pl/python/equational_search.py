# Prototype: automatic proof search for goals l = r by rewriting (equational search, point 9).
#
# Each axiom (definition "& name expr." of a script) whose conclusion is
#     ^x1 ... ^xn (L = R)
# gives an equation L = R with variables x1 ... xn, usable in both directions (as a rewrite rule from
# one side to the other). A step rewrites one subterm of a term (in beta-eta normal form), possibly under
# lambdas; terms are compared modulo beta-eta.
# The search is bidirectional and breadth-first, from l and from r, and stops when both meet.
# The proof has the form  $(l ; p1 ; ... ; pk)  where each pi is an axiom instance A t1 ... tn placed
# in a context (congruence): the generalized transitivity ";" chains the steps in either orientation.
# When r is [*], backward chaining (backward_chaining.py) is tried first.
# The search is EXTERNAL to the kernel: the proof found is checked again by faith.concl
# and, with --pl, by pl-v15.
# Restrictions: a direction of an equation is used only if its source side is not a bare variable and
# every variable of the target side occurs in the source side. Terms larger than --max-size nodes are
# not explored. A "no" is never definitive (other proofs than rewriting chains may exist).
#
# Usage (from python/):
#   python3 equational_search.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--max N] [--max-size N] [--trace]
#                                [--write OUT.prf]
#   example: python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b"
#
# ------------------------------------------------------------------------------------------------
#
# Prototype : recherche automatique de preuve de buts l = r par reecriture (recherche equationnelle, point 9).
#
# Chaque axiome (definition "& nom expr." d'un script) dont la conclusion est
#     ^x1 ... ^xn (L = R)
# donne une equation L = R de variables x1 ... xn, utilisable dans les deux sens (comme regle de
# reecriture d'un cote vers l'autre). Une etape reecrit un sous-terme d'un terme (en forme normale
# beta-eta), eventuellement sous des lambdas ; les termes sont compares a beta-eta pres.
# La recherche est bidirectionnelle et en largeur, depuis l et depuis r, et s'arrete quand elles se rejoignent.
# La preuve a la forme  $(l ; p1 ; ... ; pk)  ou chaque pi est une instance d'axiome A t1 ... tn placee
# dans un contexte (congruence) : la transitivite generalisee ";" enchaine les etapes dans les deux sens.
# Quand r est [*], le chainage arriere (backward_chaining.py) est essaye d'abord.
# La recherche est EXTERIEURE au noyau : la preuve trouvee est reverifiee par faith.concl
# et, avec --pl, par pl-v15.
# Restrictions : un sens d'une equation n'est utilise que si son cote source n'est pas une variable seule
# et si toutes les variables du cote cible apparaissent dans le cote source. Les termes de plus de
# --max-size noeuds ne sont pas explores. Un "non" n'est jamais definitif (d'autres preuves que les
# chaines de reecriture peuvent exister).
#
# Utilisation (depuis python/) :
#   python3 equational_search.py FICHIER.prf "l" "r" [--pl CHEMIN_DE_PL] [--max N] [--max-size N] [--trace]
#                                [--write SORTIE.prf]
#   exemple : python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b"
import sys
from collections import deque
import faith
from faith import parse, concl, nf, show, shift
import backward_chaining as bc

IDENT = bc.IDENT

# ---------------------------------------------------------------- formes normales
def nf_beta(t, essence=200000):
    """Forme normale beta (sans eta) : les termes explores gardent la forme ^w (X w), que
    l'eta-reduction transformerait en X et qu'un motif comme mul e x ne filtrerait plus."""
    for _ in range(essence):
        u = faith.step(t)
        if u is None:
            return t
        t = u
    raise Exception('fuel')

# ---------------------------------------------------------------- equations
def variables(t, acc):
    if t[0] == '?':
        acc.add(t[1])
    elif t[0] not in ('v', 's'):
        for u in t[1:]:
            variables(u, acc)
    return acc

def en_equation(nom, t):
    """(nom, n, L, R) : les lambdas de tete communes aux deux cotes deviennent les variables ?0 ... ?n-1."""
    L, R = concl(t)
    # les lambdas de tete sont retirees AVANT de normaliser : sinon l'eta-reduction de
    # ^x ^y ^z (mul (mul x y) z) en ^x ^y (mul (mul x y)) desequilibrerait les deux cotes
    n = 0
    while L[0] == 'l' and R[0] == 'l':
        L, R, n = L[1], R[1], n + 1
    L, R = nf_beta(L), nf_beta(R)
    if nf(L) == nf(R):
        return None                   # definition sans "=" (ou egalite triviale) : rien a reecrire
    return (nom, n, bc.vers_logique(L, n, 0), bc.vers_logique(R, n, 0))

def regles(equations):
    """Les sens utilisables : (nom, n, source, cible, sens) avec sens '->' (L vers R) ou '<-'."""
    res = []
    for nom, n, L, R in equations:
        for src, dst, sens in ((L, R, '->'), (R, L, '<-')):
            if src[0] != '?' and variables(dst, set()) <= variables(src, set()):
                res.append((nom, n, src, dst, sens))
    return res

# ---------------------------------------------------------------- filtrage (sous k lieurs)
def libre_sous(t, k, prof=0):
    """Vrai si t contient un indice de De Bruijn qui designe l'un des k lieurs englobants."""
    if t[0] == 'v':
        return prof < t[1] <= prof + k
    if t[0] == 's':
        return False
    if t[0] == 'l':
        return libre_sous(t[1], k, prof + 1)
    return any(libre_sous(u, k, prof) for u in t[1:])

def filtre(p, t, s, k=0):
    """Filtrage du motif p (variables ?i) sur le terme t, sous k lieurs du motif ; s : {i : terme}."""
    if p[0] == '?':
        if libre_sous(t, k):
            return None               # le terme depend d'un lieur du motif : pas une instance
        b = shift(-k, 1, t) if k else t
        if p[1] in s:
            return s if s[p[1]] == b else None
        s = dict(s); s[p[1]] = b
        return s
    if p[0] != t[0]:
        return None
    if p[0] in ('v', 's'):
        return s if p == t else None
    if p[0] == 'l':
        return filtre(p[1], t[1], s, k + 1)
    s = filtre(p[1], t[1], s, k)
    return None if s is None else filtre(p[2], t[2], s, k)

def instancie(p, s, k=0):
    if p[0] == '?':
        return shift(k, 1, s[p[1]]) if k else s[p[1]]
    if p[0] in ('v', 's'):
        return p
    if p[0] == 'l':
        return ('l', instancie(p[1], s, k + 1))
    return (p[0], instancie(p[1], s, k), instancie(p[2], s, k))

# ---------------------------------------------------------------- positions et contextes
def positions(t, chemin=(), k=0):
    """Les sous-termes de t : (chemin, sous-terme, nombre de lieurs au-dessus)."""
    yield chemin, t, k
    if t[0] == 'l':
        yield from positions(t[1], chemin + (1,), k + 1)
    elif t[0] == 'a':
        yield from positions(t[1], chemin + (1,), k)
        yield from positions(t[2], chemin + (2,), k)

def remplace(t, chemin, u):
    """t avec le sous-terme designe par chemin remplace par u. Sert aussi a placer une preuve dans
    son contexte : les autres parties du terme y sont des preuves reflexives (congruence)."""
    if not chemin:
        return u
    i = chemin[0]
    if t[0] == 'l':
        return ('l', remplace(t[1], chemin[1:], u))
    return ('a', remplace(t[1], chemin[1:], u), t[2]) if i == 1 else ('a', t[1], remplace(t[2], chemin[1:], u))

def taille_terme(t):
    return 1 if t[0] in ('v', 's') else 1 + sum(taille_terme(u) for u in t[1:])

def voisins(t, regles_):
    """Les reecritures en une etape de t : (nouveau terme, preuve de l'etape, nom, sens)."""
    for chemin, u, k in positions(t):
        for nom, n, src, dst, sens in regles_:
            s = filtre(src, u, {})
            if s is None:
                continue
            # les valeurs des variables sont exprimees au niveau du sous-terme u : la ou elles sont placees
            nouveau = nf_beta(remplace(t, chemin, instancie(dst, s)))
            # instance de l'axiome : A t1 ... tn (variables inutilisees : [*]), a la place du sous-terme
            inst = ('s', nom)
            for i in range(n):
                inst = ('a', inst, s.get(i, IDENT))
            yield nouveau, remplace(t, chemin, inst), nom, sens

# ---------------------------------------------------------------- recherche bidirectionnelle
def cherche(l, r, regles_, max_termes=20000, max_taille=60, trace=False):
    """Renvoie (chaine, nb de termes) ou (None, raison). chaine : liste de (terme, preuve, nom, sens)
    de l a r, le premier element etant (l, None, None, None) ; le sens est celui du parcours de l vers r."""
    # termes en forme normale beta ; deux termes sont identifies s'ils ont la meme forme beta-eta (cle)
    l, r = nf_beta(l), nf_beta(r)
    if nf(l) == nf(r):
        return [(l, None, None, None)], 1
    vus = ({nf(l): None}, {nf(r): None})   # cle -> (terme, cle du precedent, preuve, nom, sens), par cote
    files = (deque([l]), deque([r]))
    explores = 2
    cote = 0
    while files[0] or files[1]:
        if not files[cote]:
            cote = 1 - cote
        t = files[cote].popleft()
        for nouveau, preuve, nom, sens in voisins(t, regles_):
            cle = nf(nouveau)
            if cle in vus[cote] or taille_terme(nouveau) > max_taille:
                continue
            vus[cote][cle] = (nouveau, nf(t), preuve, nom, sens)
            explores += 1
            if trace:
                print('%s %s' % ('l:' if cote == 0 else 'r:', show(nouveau)))
            if cle in vus[1 - cote]:
                return chaine(cle, vus, l, r), explores
            if explores >= max_termes:
                return None, 'no proof found (limit of %d terms reached)' % max_termes
            files[cote].append(nouveau)
        cote = 1 - cote
    return None, ('no proof found (search space exhausted: %d terms of at most %d nodes reachable from l and r)'
                  % (explores, max_taille))

def chaine(m, vus, l, r):
    """Chemin de l a m (cote 0) puis de m a r (cote 1, parcouru a l'envers) ; m est une cle."""
    gauche, c = [], m
    while vus[0][c] is not None:
        terme, prec, preuve, nom, sens = vus[0][c]
        gauche.append((terme, preuve, nom, sens)); c = prec
    res = [(l, None, None, None)] + gauche[::-1]
    c = m
    while vus[1][c] is not None:
        terme, prec, preuve, nom, sens = vus[1][c]
        # l'etape reecrit le precedent en terme ; dans la chaine on va de terme vers le precedent
        suivant = vus[1][prec][0] if vus[1][prec] is not None else r
        res.append((suivant, preuve, nom, '<-' if sens == '->' else '->')); c = prec
    return res

def preuve_chaine(ch):
    """$(l ; p1 ; ... ; pk) ; commencer par l (preuve reflexive l = l) oriente la conclusion l = ..."""
    p = ch[0][0]
    for _, q, _, _ in ch[1:]:
        p = ('semi', p, q)
    return ('dol', p)

# ---------------------------------------------------------------- programme principal
def main(argv):
    args, opts, i = [], {'pl': None, 'trace': False, 'max': 20000, 'taille': 60, 'write': None}, 0
    while i < len(argv):
        if argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--max': opts['max'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--max-size': opts['taille'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--trace': opts['trace'] = True; i += 1
        else: args.append(argv[i]); i += 1
    if len(args) != 3:
        print('usage: python3 equational_search.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--max N] [--max-size N] '
              '[--trace] [--write OUT.prf]'); return 2
    fichier, l_txt, r_txt = args
    if opts['write'] and bc.os.path.exists(opts['write']) and bc.os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return 2
    with open(fichier) as f:
        axiomes = bc.lire_axiomes(f.read())
    l, noms = bc.lire_but(l_txt)
    r, noms_r = bc.lire_but(r_txt)
    if noms or noms_r:
        print('goal variables (?x) are not handled by equational_search.py'); return 2
    preuve = None
    if r == IDENT:
        # but C = [*] : chainage arriere d'abord
        clauses = [c for c in (bc.en_clause(nom, t) for nom, t in axiomes) if c is not None]
        arbre, info = bc.Tabulation(clauses).cherche(l)
        if arbre is not None:
            preuve = bc.texte_preuve(arbre, {})
            print('proof (backward chaining, depth %d): %s' % (bc.profondeur(arbre), preuve))
        else:
            print('backward chaining: ' + info)
    if preuve is None:
        equations = [e for e in (en_equation(nom, t) for nom, t in axiomes) if e is not None]
        try:
            ch, info = cherche(l, r, regles(equations), opts['max'], opts['taille'], opts['trace'])
        except RecursionError:
            ch, info = None, 'no proof found (terms nested too deeply)'
        if ch is None:
            print(info); return 1
        preuve = show(preuve_chaine(ch))
        print('proof (%d rewriting steps, %d terms explored): %s' % (len(ch) - 1, info, preuve))
        print('  ' + show(ch[0][0]))
        for t, _, nom, sens in ch[1:]:
            print('  = %s   [%s %s]' % (show(t), nom, sens))
    code = 0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl']) else 3
    if opts['write'] and code == 0:
        if not bc.ecrit_script(fichier, opts['write'], '%s = %s' % (l_txt, r_txt), [('', l_txt, r_txt, preuve)],
                               opts['pl'], '', 'equational_search.py'):
            code = 3
    return code

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
