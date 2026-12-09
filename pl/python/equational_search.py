# Prototype: automatic proof search for goals l = r by rewriting (equational search, point 9).
#
# Each axiom (definition "& name expr." of a script) whose conclusion is
#     ^x1 ... ^xn (L = R)
# gives an equation L = R with variables x1 ... xn, usable in both directions (as a rewrite rule from
# one side to the other). A step rewrites one subterm of a term (in beta-eta normal form), possibly under
# lambdas; terms are compared modulo beta-eta.
# The search is bidirectional, from l and from r, and stops when both meet (improvement 3). By default it is
# best-first: each side expands the term of smallest priority (size of the term + number of steps from
# its end, an expansive step counting 20), the side whose best term is the smallest; the neighbours of a
# term by the expansive directions are produced only when the term comes out a second time, with its
# priority increased by 19. With --breadth: breadth-first, level by level (the side with the smaller
# frontier expands a whole level), which gives a shortest chain, but expansions make it much costlier.
# The proof has the form  $(l ; p1 ; ... ; pk)  where each pi is an axiom instance A t1 ... tn placed
# in a context (congruence): the generalized transitivity ";" chains the steps in either orientation.
# When r is [*], backward chaining (backward_chaining.py) is tried first.
# The search is EXTERNAL to the kernel: the proof found is checked again by faith.concl
# and, with --pl, by pl-v15.
# Expansive directions (improvement 1): a direction whose source side is a bare variable (x -> mul x e) is
# applied at every argument position (not to the function of an application); a variable of the target
# side that does not occur in the source side (e -> mul (inv ?x) ?x) takes as value each subterm in
# argument position of l and r (closed, not depending on the lambdas around it). So inv (inv a) = a and
# inv (mul a b) = mul (inv b) (inv a) are found from the group axioms. --no-expand: ordinary directions
# only (source not a bare variable, every variable of the target in the source), as before.
# Terms larger than --max-size nodes are not explored. A "no" is never definitive (other proofs than
# rewriting chains, or other values of the extra variables, may exist).
# --complete (improvement 2): Knuth-Bendix completion of the first-order equations (symbols applied to
# arguments, variables never applied, no lambda), with the lexicographic path order (LPO). Precedence
# (--precedence S1,S2,..., greatest first, otherwise by default): each axiom L = R oriented as written
# (head of L greater than the other symbols of R), then unary symbols, higher arities, constants. Each
# rule is a proved lemma & kbN (^v0 ... (proof)), checked once by faith; an axiom that needs no proof
# keeps its name. If the completion succeeds (complete system), the goal is decided by the normal forms
# of l and r: equal, proof $(l ; ... ; r); different, a definitive "no" (if every equation was used).
# Even when it fails (equation that cannot be oriented, --max-rules, --max critical pairs), equal normal
# forms give a proof; otherwise the rewriting search goes on, with the proved rules as extra equations.
#
# Usage (from python/):
#   python3 equational_search.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--max N] [--max-size N] [--trace]
#                                [--write OUT.prf] [--no-expand] [--breadth] [--complete]
#                                [--precedence S1,S2,...] [--max-rules N]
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
# La recherche est bidirectionnelle, depuis l et depuis r, et s'arrete quand elles se rejoignent (amelioration 3).
# Par defaut, meilleur d'abord : chaque cote developpe le terme de plus petite priorite (taille du terme
# + nombre d'etapes depuis son extremite, une etape expansive comptant 20), le cote dont le meilleur terme
# est le plus petit ; les voisins d'un terme par les sens expansifs ne sont produits que lorsqu'il ressort
# une seconde fois, avec sa priorite augmentee de 19. Avec --breadth : en largeur, niveau par niveau (le
# cote dont la frontiere est la plus petite developpe un niveau entier), ce qui donne une chaine la plus
# courte, mais les expansions la rendent beaucoup plus couteuse.
# La preuve a la forme  $(l ; p1 ; ... ; pk)  ou chaque pi est une instance d'axiome A t1 ... tn placee
# dans un contexte (congruence) : la transitivite generalisee ";" enchaine les etapes dans les deux sens.
# Quand r est [*], le chainage arriere (backward_chaining.py) est essaye d'abord.
# La recherche est EXTERIEURE au noyau : la preuve trouvee est reverifiee par faith.concl
# et, avec --pl, par pl-v15.
# Sens expansifs (amelioration 1) : un sens dont le cote source est une variable seule (x -> mul x e) est
# applique a toute position d'argument (pas a la fonction d'une application) ; une variable du cote cible
# absente du cote source (e -> mul (inv ?x) ?x) prend pour valeur chaque sous-terme en position
# d'argument de l et de r (clos, independant des lambdas qui l'entourent). Ainsi inv (inv a) = a et
# inv (mul a b) = mul (inv b) (inv a) sont trouves a partir des axiomes de groupe. --no-expand : sens
# ordinaires seulement (source non reduite a une variable, variables de la cible dans la source), comme
# avant. Les termes de plus de --max-size noeuds ne sont pas explores. Un "non" n'est jamais definitif
# (d'autres preuves que les chaines de reecriture, ou d'autres valeurs des variables en plus, peuvent
# exister).
# --complete (amelioration 2) : completion de Knuth-Bendix des equations du premier ordre (symboles
# appliques a des arguments, variables jamais appliquees, pas de lambda), avec l'ordre lexicographique sur
# les chemins (LPO). Precedence (--precedence S1,S2,..., le plus grand d'abord, sinon par defaut) : chaque
# axiome L = R oriente comme il est ecrit (tete de L plus grande que les autres symboles de R), puis
# symboles unaires, arites decroissantes, constantes. Chaque regle est un lemme demontre
# & kbN (^v0 ... (preuve)), verifie une fois par faith ; un axiome qui n'a pas besoin de preuve garde
# son nom. Si la completion reussit (systeme complet), le but est decide par les formes normales de l et
# de r : egales, preuve $(l ; ... ; r) ; differentes, un "non" definitif (si toutes les equations ont
# servi). Meme en cas d'echec (equation non orientable, --max-rules, --max paires critiques), des formes
# normales egales donnent une preuve ; sinon la recherche par reecriture continue, avec les regles
# demontrees comme equations en plus.
#
# Utilisation (depuis python/) :
#   python3 equational_search.py FICHIER.prf "l" "r" [--pl CHEMIN_DE_PL] [--max N] [--max-size N] [--trace]
#                                [--write SORTIE.prf] [--no-expand] [--breadth] [--complete]
#                                [--precedence S1,S2,...] [--max-rules N]
#   exemple : python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b"
import sys, heapq, re
from collections import deque
from itertools import product
import faith
from faith import parse, concl, nf, show, shift, equiv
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

def regles(equations, expand=True):
    """Les sens utilisables : (nom, n, source, cible, sens, extra) avec sens '->' (L vers R) ou '<-' et
    extra la liste des variables de la cible absentes de la source. Sans expand : seulement les sens
    dont la source n'est pas une variable seule et dont extra est vide (reecriture ordinaire). Avec
    expand (amelioration 1) : aussi les sens expansifs, source variable seule (x -> mul x e, applique a toute
    position d'argument) ou variables en plus dans la cible (e -> mul (inv ?x) ?x, ?x pris parmi les
    sous-termes du but)."""
    res = []
    for nom, n, L, R in equations:
        for src, dst, sens in ((L, R, '->'), (R, L, '<-')):
            extra = sorted(variables(dst, set()) - variables(src, set()))
            if expand or (src[0] != '?' and not extra):
                res.append((nom, n, src, dst, sens, extra))
    return res

# ---------------------------------------------------------------- filtrage (sous k lieurs)
def libre_sous(t, k, prof=0):
    """Vrai si t contient un indice de De Bruijn qui designe l'un des k lieurs englobants."""
    if t[0] == 'v':
        return prof < t[1] <= prof + k
    if t[0] in ('s', '?'):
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
def positions(t, chemin=(), k=0, tete=False):
    """Les sous-termes de t : (chemin, sous-terme, nombre de lieurs au-dessus, tete) ; tete : le
    sous-terme est la fonction d'une application (mul dans mul a, mul a dans mul a b)."""
    yield chemin, t, k, tete
    if t[0] == 'l':
        yield from positions(t[1], chemin + (1,), k + 1)
    elif t[0] == 'a':
        yield from positions(t[1], chemin + (1,), k, True)
        yield from positions(t[2], chemin + (2,), k)

def candidats(*termes):
    """Valeurs des variables en plus d'un sens expansif : les sous-termes en position d'argument (ou
    racine) de l et de r, sans indice de De Bruijn libre (independants des lieurs englobants)."""
    vus = {}
    for t in termes:
        for _, u, k, tete in positions(t):
            if not tete and u != IDENT and not libre_sous(u, k):
                vus.setdefault(nf(u), shift(-k, 1, u) if k else u)
    return sorted(vus.values(), key=lambda u: (taille_terme(u), show(u)))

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
    return 1 if t[0] in ('v', 's', '?') else 1 + sum(taille_terme(u) for u in t[1:])

def voisins(t, regles_, cands=(), quels=None):
    """Les reecritures en une etape de t : (nouveau terme, preuve de l'etape, nom, sens, expansif).
    cands : les valeurs essayees pour les variables en plus des sens expansifs. quels : None (tous les
    sens), False (ordinaires seulement) ou True (expansifs seulement)."""
    for chemin, u, k, tete in positions(t):
        for nom, n, src, dst, sens, extra in regles_:
            if quels is not None and quels != (src[0] == '?' or bool(extra)):
                continue
            if src[0] == '?' and tete:
                continue              # source variable seule : pas a la place d'une fonction
            s = filtre(src, u, {})
            if s is None:
                continue
            for vals in product(cands, repeat=len(extra)):
                s2 = dict(s)
                s2.update(zip(extra, (shift(k, 1, v) if k else v for v in vals)))
                # les valeurs des variables sont exprimees au niveau du sous-terme u : la ou elles sont placees
                nouveau = nf_beta(remplace(t, chemin, instancie(dst, s2)))
                # instance de l'axiome : A t1 ... tn (variables inutilisees : [*]), a la place du sous-terme
                inst = ('s', nom)
                for i in range(n):
                    inst = ('a', inst, s2.get(i, IDENT))
                yield nouveau, remplace(t, chemin, inst), nom, sens, src[0] == '?' or bool(extra)

# ---------------------------------------------------------------- recherche bidirectionnelle
# cout d'une etape expansive dans la priorite (meilleur d'abord) : au-dela de 20, plus de changement
# sur les exemples de groupe.prf ; une expansion n'est essayee que si rien de moins cher ne reste
POIDS = 20

def cherche(l, r, regles_, max_termes=20000, max_taille=60, trace=False, largeur=False):
    """Renvoie (chaine, nb de termes) ou (None, raison). chaine : liste de (terme, preuve, nom, sens)
    de l a r, le premier element etant (l, None, None, None) ; le sens est celui du parcours de l vers r.
    Recherche bidirectionnelle (amelioration 3) : par defaut meilleur d'abord, chaque cote developpant le terme de
    plus petite priorite (taille du terme + nombre d'etapes depuis son extremite), le cote dont le
    meilleur terme est le plus petit ; avec largeur, en largeur niveau par niveau (le cote dont la
    frontiere est la plus petite developpe un niveau entier) : chaine la plus courte."""
    # termes en forme normale beta ; deux termes sont identifies s'ils ont la meme forme beta-eta (cle)
    l, r = nf_beta(l), nf_beta(r)
    if nf(l) == nf(r):
        return [(l, None, None, None)], 1
    cands = candidats(l, r) if any(e for *_, e in regles_) else ()
    vus = ({nf(l): None}, {nf(r): None})   # cle -> (terme, cle du precedent, preuve, nom, sens), par cote
    etapes = ({nf(l): 0}, {nf(r): 0})
    cout = ({nf(l): 0}, {nf(r): 0})       # etapes, une etape expansive comptant POIDS
    explores = [2]

    def developpe(cote, t, quels=None):
        """Les voisins nouveaux de t, ajoutes a vus ; renvoie (nouveaux, rencontres)."""
        nouveaux, rencontres = [], []
        ct = nf(t)
        for nouveau, preuve, nom, sens, expansif in voisins(t, regles_, cands, quels):
            if taille_terme(nouveau) > max_taille:
                continue
            cle = nf(nouveau)
            if cle in vus[cote]:
                continue
            vus[cote][cle] = (nouveau, ct, preuve, nom, sens)
            etapes[cote][cle] = etapes[cote][ct] + 1
            cout[cote][cle] = cout[cote][ct] + (POIDS if expansif else 1)
            explores[0] += 1
            if trace:
                print('%s %s' % ('l:' if cote == 0 else 'r:', show(nouveau)))
            if cle in vus[1 - cote]:
                rencontres.append(cle)
                if not largeur:
                    break
            nouveaux.append(nouveau)
            if explores[0] >= max_termes:
                break
        return nouveaux, rencontres

    limite = 'no proof found (limit of %d terms reached)' % max_termes
    if largeur:
        niveaux = ([l], [r])
        while niveaux[0] or niveaux[1]:
            cote = 0 if niveaux[0] and (not niveaux[1] or len(niveaux[0]) <= len(niveaux[1])) else 1
            suivant, rencontres = [], []
            for t in niveaux[cote]:
                n, m = developpe(cote, t)
                suivant += n; rencontres += m
                if explores[0] >= max_termes:
                    break
            if rencontres:            # le niveau est fini : la rencontre de longueur totale minimale
                m = min(rencontres, key=lambda c: etapes[0][c] + etapes[1][c])
                return chaine(m, vus, l, r), explores[0]
            if explores[0] >= max_termes:
                return None, limite
            niveaux = (suivant, niveaux[1]) if cote == 0 else (niveaux[0], suivant)
    else:
        # entree (priorite, rang, terme, expansif) : un terme est developpe d'abord par les sens ordinaires ;
        # ses voisins par les sens expansifs (qui coutent POIDS) ne sont produits qu'a la sortie d'une
        # seconde entree, de priorite augmentee de POIDS - 1
        avec_exp = bool(cands) or any(src[0] == '?' for _, _, src, _, _, _ in regles_)
        rang = [0]
        def entree(cote, t, plus=0, expansif=False):
            rang[0] += 1
            return (taille_terme(t) + cout[cote][nf(t)] + plus, rang[0], t, expansif)
        tas = ([entree(0, l)], [entree(1, r)])
        while tas[0] or tas[1]:
            cote = 0 if tas[0] and (not tas[1] or tas[0][0] <= tas[1][0]) else 1
            _, _, t, expansif = heapq.heappop(tas[cote])
            n, m = developpe(cote, t, expansif if avec_exp else None)
            if m:
                return chaine(m[0], vus, l, r), explores[0]
            if explores[0] >= max_termes:
                return None, limite
            for u in n:
                heapq.heappush(tas[cote], entree(cote, u))
            if avec_exp and not expansif:
                heapq.heappush(tas[cote], entree(cote, t, POIDS - 1, True))
    return None, ('no proof found (search space exhausted: %d terms of at most %d nodes reachable from l and r)'
                  % (explores[0], max_taille))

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

# ---------------------------------------------------------------- completion de Knuth-Bendix (amelioration 2)
def decompose(t):
    """t = h a1 ... an (application curryfiee) : renvoie (h, [a1, ..., an])."""
    args = []
    while t[0] == 'a':
        args.append(t[2]); t = t[1]
    return t, args[::-1]

def premier_ordre(t):
    """Terme du premier ordre : variable ?i, ou symbole applique a des termes du premier ordre."""
    if t[0] == '?':
        return True
    h, args = decompose(t)
    return h[0] == 's' and all(premier_ordre(a) for a in args)

def symboles(t, acc):
    """Ajoute a acc (dict ordonne) les symboles de t avec leur arite (la plus grande rencontree)."""
    if t[0] == '?':
        return acc
    h, args = decompose(t)
    acc[h[1]] = max(acc.get(h[1], 0), len(args))
    for a in args:
        symboles(a, acc)
    return acc

def map_vars(t, f):
    """t (terme ou preuve) avec chaque variable ?i remplacee par f(i)."""
    if t[0] == '?':
        return f(t[1])
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(map_vars(u, f) for u in t[1:])

def vars_ordre(t, acc):
    """Les variables de t dans l'ordre de premiere apparition (ajoutees a la liste acc)."""
    if t[0] == '?':
        if t[1] not in acc:
            acc.append(t[1])
    elif t[0] not in ('v', 's'):
        for u in t[1:]:
            vars_ordre(u, acc)
    return acc

def applique(t, sigma):
    """t avec la substitution (triangulaire) sigma appliquee jusqu'au bout."""
    if t[0] == '?':
        return applique(sigma[t[1]], sigma) if t[1] in sigma else t
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(applique(u, sigma) for u in t[1:])

def unifie_po(a, b, sigma):
    """Unification syntaxique (premier ordre, avec test d'occurrence) ; renvoie sigma etendue ou None."""
    a, b = applique(a, sigma), applique(b, sigma)
    if a == b:
        return sigma
    if a[0] == '?' or b[0] == '?':
        if a[0] != '?':
            a, b = b, a
        if a[1] in vars_ordre(b, []):
            return None
        s2 = dict(sigma); s2[a[1]] = b
        return s2
    if a[0] != b[0] or a[0] in ('v', 's'):
        return None
    for u, v in zip(a[1:], b[1:]):
        sigma = unifie_po(u, v, sigma)
        if sigma is None:
            return None
    return sigma

class Completion:
    """Completion de Knuth-Bendix d'equations du premier ordre, ordre lexicographique sur les chemins (LPO).
    Chaque regle est un lemme demontre : & kbN (^v0 ... (preuve)), dont la preuve est une chaine
    $(s ; p1 ; ...) d'instances d'axiomes et de lemmes precedents placees dans leur contexte. Pour faith,
    un lemme verifie une fois est ensuite enregistre comme l'axiome ^v0 ... (L = R) qu'il demontre (sa
    conclusion), pour ne pas recalculer sa preuve a chaque usage ; pl relit les vraies definitions."""

    def __init__(self, equations, termes_but, precedence_txt, mots, trace=False):
        self.trace = trace
        self.regles = []                  # (nom, n, gauche, droite) : gauche > droite (LPO)
        self.lemmes = []                  # (nom, texte) dans l'ordre de creation
        self.paires = []                  # tas des equations a traiter : (taille, rang, chaine)
        self.rang = 0
        self.mots = mots
        self.pre = 'v'
        while any(m.startswith(self.pre) and m[len(self.pre):].isdigit() for m in mots):
            self.pre += 'v'               # noms des variables abstraites, distincts des symboles du script
        self.num = 0
        syms = {}
        for _, _, L, R in equations:
            symboles(L, syms); symboles(R, syms)
        for t in termes_but:
            symboles(t, syms)
        ordre = list(syms)
        # precedence par defaut : les axiomes s'orientent comme ils sont ecrits, de gauche a droite (la tete
        # de L plus grande que les autres symboles de R : alors L > R), puis, entre symboles sans
        # contrainte, symboles unaires (les plus grands), puis d'arite decroissante, constantes en dernier,
        # a egalite dans l'ordre de premiere apparition (axiomes, puis but) ; une contrainte qui ferait un
        # cycle est ignoree
        cle = lambda f: (0 if syms[f] == 1 else 1 if syms[f] > 1 else 2, -syms[f], ordre.index(f))
        plus_grands = {f: set() for f in ordre}      # f -> symboles qui doivent etre plus grands que f
        for _, _, L, R in equations:
            h = decompose(L)[0]
            if h[0] == 's':
                for g in symboles(R, {}):
                    if g != h[1]:
                        plus_grands[g].add(h[1])
        donnes = [f for f in precedence_txt if f]
        liste = list(donnes)
        reste = [f for f in ordre if f not in donnes]
        while reste:
            libres = [f for f in reste if not (plus_grands[f] - set(liste))] or reste
            f = min(libres, key=cle)
            liste.append(f); reste.remove(f)
        self.prec = {f: len(liste) - i for i, f in enumerate(liste)}
        self.precedence = liste
        for nom, n, L, R in equations:
            inst = ('s', nom)
            for i in range(n):
                inst = ('a', inst, ('?', i))
            self.ajoute_paire([(L, None), (R, inst)])

    # -------------------------------------------------------- ordre
    def rang_symbole(self, h):
        return self.prec.get(h[1], 0)

    def lpo(self, s, t):
        """s > t pour l'ordre lexicographique sur les chemins."""
        if t[0] == '?':
            return s != t and t[1] in vars_ordre(s, [])
        if s[0] == '?':
            return False
        f, ss = decompose(s)
        g, ts = decompose(t)
        if any(si == t or self.lpo(si, t) for si in ss):
            return True
        pf, pg = (self.rang_symbole(f), len(ss)), (self.rang_symbole(g), len(ts))
        if pf > pg:
            return all(self.lpo(s, tj) for tj in ts)
        if f == g and len(ss) == len(ts):
            for si, ti in zip(ss, ts):
                if si != ti:
                    return self.lpo(si, ti) and all(self.lpo(s, tj) for tj in ts)
        return False

    # -------------------------------------------------------- chaines et lemmes
    def ajoute_paire(self, chaine):
        s, t = chaine[0][0], chaine[-1][0]
        if s == t:
            return
        self.rang += 1
        heapq.heappush(self.paires, (taille_terme(s) + taille_terme(t), self.rang, chaine))

    def instance(self, regle, sigma, decalage=0, filtrage=False):
        """Preuve de gauche = droite de la regle instanciee : A t0 ... t(n-1). sigma : unificateur
        (triangulaire, applique jusqu'au bout) ou, si filtrage, resultat d'un filtrage (applique une fois ;
        une variable sans valeur, absente du cote gauche, recoit [*])."""
        nom, n, _, _ = regle
        inst = ('s', nom)
        for i in range(n):
            v = sigma.get(decalage + i, IDENT) if filtrage else applique(('?', decalage + i), sigma)
            inst = ('a', inst, v)
        return inst

    def normalise(self, t, regles=None):
        """Chaine [(t, None), (t1, p1), ...] de t a sa forme normale par les regles."""
        regles = self.regles if regles is None else regles
        ch = [(t, None)]
        while True:
            for chemin, u, k, tete in positions(t):
                if tete or u[0] == '?':
                    continue
                for regle in regles:
                    s = filtre(regle[2], u, {})
                    if s is not None:
                        break
                else:
                    continue
                t = remplace(t, chemin, instancie(regle[3], s))
                ch.append((t, remplace(ch[-1][0], chemin, self.instance(regle, s, filtrage=True))))
                break
            else:
                return ch

    def lemme(self, chaine):
        """Nouvelle regle a partir d'une chaine s = ... = t (s et t comparables) ; renvoie la regle."""
        s, t = chaine[0][0], chaine[-1][0]
        corps = preuve_chaine([(t, q, None, None) for t, q in chaine])
        ordre = vars_ordre(corps, vars_ordre(t, vars_ordre(s, [])))
        m = {v: i for i, v in enumerate(ordre)}
        ren = lambda x: map_vars(x, lambda i: ('?', m[i]))
        s, t, corps = ren(s), ren(t), ren(corps)
        if not self.lpo(s, t):
            s, t = t, s
        n = len(ordre)
        # chaine d'une seule etape, instance identique d'un axiome ou d'un lemme : on le reprend tel quel
        if len(chaine) == 2:
            h, args = decompose(ren(chaine[1][1]))
            if h[0] == 's' and args == [('?', i) for i in range(n)]:
                regle = (h[1], n, s, t)
                return regle
        self.num += 1
        while 'kb%d' % self.num in faith.macros or 'kb%d' % self.num in self.mots:
            self.num += 1
        nom = 'kb%d' % self.num
        vs = ['%s%d' % (self.pre, i) for i in range(n)]
        nomme = lambda x: map_vars(x, lambda i: ('s', vs[i]))
        lieurs = ''.join('^%s ' % v for v in vs)
        texte = lieurs + '(%s)' % show(nomme(corps))
        L, R = concl(parse(texte))
        attendu_l, attendu_r = parse(lieurs + '(%s)' % show(nomme(s))), parse(lieurs + '(%s)' % show(nomme(t)))
        if not ((equiv(L, attendu_l) and equiv(R, attendu_r)) or (equiv(L, attendu_r) and equiv(R, attendu_l))):
            raise Exception('lemma %s: faith check failed' % nom)
        faith.macros[nom] = parse(lieurs + '(%s = %s)' % (show(nomme(s)), show(nomme(t))))
        self.lemmes.append((nom, texte))
        return (nom, n, s, t)

    def oriente(self, chaine):
        """Normalise les deux cotes de la chaine ; renvoie (chaine s' = ... = t', resultat) avec resultat
        'trivial', 'ok' ou 'unorientable'."""
        s, t = chaine[0][0], chaine[-1][0]
        cs, ct = self.normalise(s), self.normalise(t)
        ch = inverse(cs) + chaine[1:] + ct[1:]
        s2, t2 = cs[-1][0], ct[-1][0]
        if s2 == t2:
            return ch, 'trivial'
        if self.lpo(s2, t2) or self.lpo(t2, s2):
            return ch, 'ok'
        return ch, 'unorientable'

    def paires_critiques(self, a, b):
        """Paires critiques de la regle a (gauche l1) avec la regle b (renommee) en une position de l1."""
        nom_a, na, l1, r1 = a
        nom_b, nb, l2, r2 = b
        l2r, r2r = map_vars(l2, lambda i: ('?', na + i)), map_vars(r2, lambda i: ('?', na + i))
        for chemin, u, k, tete in positions(l1):
            if tete or u[0] == '?' or (a is b and chemin == ()):
                continue
            sigma = unifie_po(u, l2r, {})
            if sigma is None:
                continue
            pic = applique(l1, sigma)
            gauche = applique(r1, sigma)
            droite = remplace(pic, chemin, applique(r2r, sigma))
            self.ajoute_paire([(gauche, None), (pic, self.instance(a, sigma)),
                               (droite, remplace(pic, chemin, self.instance(b, sigma, na)))])

    def complete(self, max_regles=200, max_paires=20000):
        """Renvoie (True, message) si le systeme obtenu est complet (confluent et terminant), sinon
        (False, raison)."""
        traitees = 0
        crees = 0
        while self.paires:
            traitees += 1
            if traitees > max_paires:
                return False, 'limit of %d critical pairs reached' % max_paires
            _, _, chaine = heapq.heappop(self.paires)
            ch, res = self.oriente(chaine)
            if res == 'trivial':
                continue
            if res == 'unorientable':
                return False, 'equation that cannot be oriented: %s = %s' % (montre(ch[0][0]), montre(ch[-1][0]))
            regle = self.lemme(ch)
            crees += 1
            if crees > max_regles:
                return False, 'limit of %d rules reached' % max_regles
            if self.trace:
                print('rule %s: %s -> %s' % (regle[0], montre(regle[2]), montre(regle[3])))
            # inter-reduction : une regle dont la gauche se reecrit par la nouvelle redevient une equation ;
            # sinon sa droite est normalisee
            gardees = []
            for r in self.regles:
                if any(not tete and filtre(regle[2], u, {}) is not None for _, u, _, tete in positions(r[2])):
                    self.ajoute_paire([(r[2], None), (r[3], self.instance(r, {}))])
                    continue
                cd = self.normalise(r[3], self.regles + [regle])
                if len(cd) > 1:
                    r = self.lemme([(r[2], None), (r[3], self.instance(r, {}))] + cd[1:])
                gardees.append(r)
            self.regles = gardees + [regle]
            for r in self.regles:
                self.paires_critiques(regle, r)
                if r is not regle:
                    self.paires_critiques(r, regle)
        return True, 'complete system of %d rules, %d critical pairs processed, %d rules made' % (
            len(self.regles), traitees, crees)

    def lemmes_utiles(self, texte):
        """Definitions (& kbN (...).) des lemmes dont depend le texte, dans l'ordre de creation."""
        defs = dict(self.lemmes)
        utiles, a_voir = set(), [texte]
        while a_voir:
            for m in re.findall(r'[A-Za-z0-9_]+', a_voir.pop()):
                if m in defs and m not in utiles:
                    utiles.add(m); a_voir.append(defs[m])
        return ''.join('& %s (%s).\n' % (nom, t) for nom, t in self.lemmes if nom in utiles)

def inverse(ch):
    """La chaine parcourue a l'envers : chaque preuve d'etape vaut dans les deux sens."""
    termes = [t for t, _ in ch]
    preuves = [p for _, p in ch[1:]]
    return [(termes[-1], None)] + [(termes[i], preuves[i]) for i in range(len(preuves) - 1, -1, -1)]

def montre(t):
    """Affichage d'un terme a variables ?i."""
    return show(map_vars(t, lambda i: ('s', '?%d' % i)))

# ---------------------------------------------------------------- programme principal
def affiche_lemmes(texte):
    if texte:
        print('lemmas used (%d):' % texte.count('\n'))
        print(texte, end='')

def nom_etape(p):
    """Le nom de l'axiome ou du lemme utilise par une preuve d'etape (le premier symbole defini)."""
    if p[0] == 's':
        return p[1] if p[1] in faith.macros else None
    if p[0] in ('v', '?'):
        return None
    for u in p[1:]:
        n = nom_etape(u)
        if n:
            return n
    return None

def completion(equations, l, r, opts, texte_script):
    """--complete (amelioration 2). Renvoie (comp, preuve, code) : preuve trouvee par les formes normales
    (code None), ou code de sortie (1 : non definitif... ou definitif), ou (comp, None, None) pour continuer
    par la recherche avec les regles demontrees en plus."""
    po = [e for e in equations if premier_ordre(e[2]) and premier_ordre(e[3])]
    exclues = [e[0] for e in equations if e not in po]
    but_po = premier_ordre(l) and premier_ordre(r)
    mots = set(re.findall(r'[A-Za-z0-9_]+', texte_script))
    comp = Completion(po, [l, r] if but_po else [], opts['precedence'], mots, opts['trace'])
    try:
        complet, info = comp.complete(opts['max_regles'], opts['max'])
    except RecursionError:
        complet, info = False, 'terms nested too deeply'
    print('completion: ' + (info if complet else 'failed (%s)' % info))
    print('precedence: ' + ' > '.join(comp.precedence))
    if exclues:
        print('equations not used by completion (not first-order): ' + ', '.join(exclues))
    for k, (nom, _, g, d) in enumerate(comp.regles):
        if k == 40:
            print('  ... (%d rules)' % len(comp.regles)); break
        print('  %s: %s -> %s' % (nom, montre(g), montre(d)))
    if not but_po:
        print('goal not first-order: rewriting search with the rules')
        return comp, None, None
    # les regles obtenues sont demontrees et terminent (LPO) : meme si la completion a echoue, deux formes
    # normales egales donnent une preuve ; des formes normales differentes ne prouvent rien dans ce cas
    cl, cr = comp.normalise(l), comp.normalise(r)
    if cl[-1][0] != cr[-1][0]:
        print('normal forms: %s and %s' % (show(cl[-1][0]), show(cr[-1][0])))
        if not complet:
            print('incomplete system: rewriting search with the rules')
            return comp, None, None
        if not exclues:
            print('no proof: different normal forms in a complete system, l = r does not follow from the'
                  ' equations')
            return comp, None, 1
        print('different normal forms (not definitive: some equations are not used by completion)')
        return comp, None, None
    ch = cl + inverse(cr)[1:]
    preuve = show(preuve_chaine([(t, q, None, None) for t, q in ch]))
    opts_lemmes = comp.lemmes_utiles(preuve)
    affiche_lemmes(opts_lemmes)
    print('proof (completion, normal form %s, %d rewriting steps): %s' % (show(cl[-1][0]), len(ch) - 1, preuve))
    print('  ' + show(ch[0][0]))
    for k, (t, p) in enumerate(ch[1:]):     # de l vers la forme normale, puis de la forme normale vers r
        print('  = %s   [%s %s]' % (show(t), nom_etape(p), '->' if k < len(cl) - 1 else '<-'))
    opts['lemmes_completion'] = opts_lemmes
    return comp, preuve, None

def main(argv):
    args, opts, i = [], {'pl': None, 'trace': False, 'max': 20000, 'taille': 60, 'write': None,
                         'expand': True, 'largeur': False, 'complete': False, 'precedence': [],
                         'max_regles': 200}, 0
    while i < len(argv):
        if argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--max': opts['max'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--max-size': opts['taille'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--trace': opts['trace'] = True; i += 1
        elif argv[i] == '--no-expand': opts['expand'] = False; i += 1
        elif argv[i] == '--breadth': opts['largeur'] = True; i += 1
        elif argv[i] == '--complete': opts['complete'] = True; i += 1
        elif argv[i] == '--precedence': opts['precedence'] = argv[i + 1].split(','); opts['complete'] = True; i += 2
        elif argv[i] == '--max-rules': opts['max_regles'] = int(argv[i + 1]); opts['complete'] = True; i += 2
        elif argv[i].startswith('--'):
            print('unknown option: %s' % argv[i]); return 2
        else: args.append(argv[i]); i += 1
    if len(args) != 3:
        print('usage: python3 equational_search.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--max N] [--max-size N] '
              '[--trace] [--write OUT.prf] [--no-expand] [--breadth] [--complete] [--precedence S1,S2,...] '
              '[--max-rules N]'); return 2
    fichier, l_txt, r_txt = args
    if opts['write'] and bc.os.path.exists(opts['write']) and bc.os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return 2
    with open(fichier) as f:
        texte_script = f.read()
    axiomes = bc.lire_axiomes(texte_script)
    l, noms = bc.lire_but(l_txt)
    r, noms_r = bc.lire_but(r_txt)
    if noms or noms_r:
        print('goal variables (?x) are not handled by equational_search.py'); return 2
    preuve, lemmes_txt, comp = None, '', None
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
        if opts['complete']:
            comp, preuve, code = completion(equations, l, r, opts, texte_script)
            if code is not None:
                return code
            lemmes_txt = opts.get('lemmes_completion', '')
            if preuve is None:            # pas de decision : recherche avec, en plus, les regles demontrees
                deja = {e[0] for e in equations}
                equations += [rg for rg in comp.regles if rg[0] not in deja]
    if preuve is None:
        try:
            ch, info = cherche(l, r, regles(equations, opts['expand']), opts['max'], opts['taille'], opts['trace'],
                                opts['largeur'])
        except RecursionError:
            ch, info = None, 'no proof found (terms nested too deeply)'
        if ch is None:
            print(info); return 1
        preuve = show(preuve_chaine(ch))
        if comp is not None:
            lemmes_txt = comp.lemmes_utiles(preuve)
            affiche_lemmes(lemmes_txt)
        print('proof (%d rewriting steps, %d terms explored): %s' % (len(ch) - 1, info, preuve))
        print('  ' + show(ch[0][0]))
        for t, _, nom, sens in ch[1:]:
            print('  = %s   [%s %s]' % (show(t), nom, sens))
    code = 0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl'], lemmes_txt) else 3
    if opts['write'] and code == 0:
        if not bc.ecrit_script(fichier, opts['write'], '%s = %s' % (l_txt, r_txt), [('', l_txt, r_txt, preuve)],
                               opts['pl'], lemmes_txt, 'equational_search.py',
                               'lemmas proved by completion (--complete)'):
            code = 3
    return code

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
