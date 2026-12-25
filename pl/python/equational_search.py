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
# --ordered (improvement 5, implies --complete): ordered (unfailing) completion. An equation that cannot be
# oriented (commutativity) is kept as a proved equation, used in both directions on the instances that
# decrease for the LPO (ordered rewriting), also in the critical pairs; a ground joinable equation (joinable
# for every order between the values of its variables) is not kept. With no critical pair left, the
# system is ground complete: closed goals are decided by their normal forms. With --ordered, --max-rules
# is 25 by default (200 otherwise): the ordered completion may not end (abelian groups).
# Options taken from the other prototypes (improvement 6): --share, repeated parts of the proof (terms of the
# contexts and sub-proofs) defined once as lemmas & lemmaN (...). when this makes the text shorter; --why, on
# failure of the rewriting search, terms reached from each side, closest pair, rewritings cut by --max-size,
# directions not used, values tried for extra variables. A script written by --write (or --dump) can be read
# back as input: its lemmas are equations like the axioms (library).
# Speed (improvement 7): directions indexed by the signature of their source (IndexSens), terms without lambda
# not normalised again (they are their own key), sizes computed once; in narrowing, unification that follows
# bindings only at the root (deref) and, after a step, only the parts of the values changed by it checked
# for reducibility. Same results, 2 to 3.5 times faster.
# Goal variables ?x (improvement 4, first-order goal, r not [*]): values found by narrowing (unification of
# a non-variable subterm with the left side of a rule, answer when both sides unify), with the rules of the
# completion (--complete; normalising narrowing if the system is complete) or the ordinary directions.
# Each answer is printed with its proof, checked again; --answers N answers at most (10), 2000 states
# unless --max is given. The list of answers is never claimed complete.
#
# Usage (from python/):
#   python3 equational_search.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--max N] [--max-size N] [--trace]
#                                [--write OUT.prf] [--no-expand] [--breadth] [--complete]
#                                [--precedence S1,S2,...] [--max-rules N] [--ordered] [--answers N]
#                                [--share] [--why]
#   example: python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b"
#
# From Python: recherche_preuve(file, l, r, opts) does what the command line does (same output) and returns
# a bc.Resultat (code, etat 'proof'/'no'/'not_found'/'not_handled'/'check_failed', info, preuves, lemmes,
# ignores: axioms the method does not use), so that another program can chain the search programs.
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
# --ordered (amelioration 5, implique --complete) : completion ordonnee (unfailing). Une equation non
# orientable (commutativite) est gardee comme equation demontree, utilisee dans les deux sens sur les
# instances qui decroissent pour la LPO (reecriture ordonnee), aussi dans les paires critiques ; une
# equation joignable sur les termes clos (pour chaque ordre entre les valeurs de ses variables) n'est pas
# gardee. Sans paire critique restante, le systeme est complet sur les termes clos : les buts clos sont
# decides par leurs formes normales. Avec --ordered, --max-rules vaut 25 par defaut (200 sinon) : la
# completion ordonnee peut ne pas terminer (groupes abeliens).
# Options reprises des autres prototypes (amelioration 6) : --share, parties repetees de la preuve (termes des
# contextes et sous-preuves) definies une fois comme lemmes & lemmaN (...). quand le texte est plus court ;
# --why, en cas d'echec de la recherche par reecriture, termes atteints de chaque cote, paire la plus proche,
# reecritures coupees par --max-size, sens non utilises, valeurs essayees pour les variables en plus. Un script
# ecrit par --write (ou --dump) peut etre relu en entree : ses lemmes sont des equations comme les axiomes
# (bibliotheque).
# Vitesse (amelioration 7) : sens indexes par la signature de leur source (IndexSens), termes sans lambda pas
# renormalises (ils sont leur propre cle), tailles calculees une fois ; en surreduction, unification qui ne
# suit les liaisons qu'a la racine (deref) et, apres une etape, seules les parties des valeurs qu'elle a
# changees reverifiees. Memes resultats, 2 a 3,5 fois plus vite.
# Variables ?x dans le but (amelioration 4, but du premier ordre, r different de [*]) : valeurs trouvees par
# surreduction (unification d'un sous-terme non variable avec le cote gauche d'une regle, reponse quand les
# deux cotes s'unifient), avec les regles de la completion (--complete ; surreduction normalisante si le
# systeme est complet) ou les sens ordinaires. Chaque reponse est affichee avec sa preuve, reverifiee ;
# --answers N reponses au plus (10), 2000 etats sauf si --max est donne. La liste n'est jamais donnee
# pour complete.
#
# Utilisation (depuis python/) :
#   python3 equational_search.py FICHIER.prf "l" "r" [--pl CHEMIN_DE_PL] [--max N] [--max-size N] [--trace]
#                                [--write SORTIE.prf] [--no-expand] [--breadth] [--complete]
#                                [--precedence S1,S2,...] [--max-rules N] [--ordered] [--answers N]
#                                [--share] [--why]
#   exemple : python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b"
# Depuis Python : recherche_preuve(fichier, l, r, opts) fait ce que fait la ligne de commande (meme sortie)
# et renvoie un bc.Resultat (code, etat 'proof'/'no'/'not_found'/'not_handled'/'check_failed', info,
# preuves, lemmes, ignores : axiomes non utilises par la methode), pour enchainer les programmes de recherche.
import sys, heapq, re, functools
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
    L, R = bc.nf_axiome(nom, L, nf_beta), bc.nf_axiome(nom, R, nf_beta)
    if L is None or R is None:
        return None                   # sans forme normale (bc.PAS_AXIOME) : ignore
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
        if k and libre_sous(t, k):    # (sans lieur du motif au-dessus, rien a tester)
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

def contient_l(t):
    """Vrai si t contient une lambda : sinon t est en forme normale beta-eta (pas de redex possible)."""
    pile = [t]
    while pile:
        u = pile.pop()
        if u[0] == 'l':
            return True
        if u[0] not in ('s', 'v', '?'):
            pile.extend(u[1:])
    return False

class IndexSens:
    """Index des sens par signature (symbole de tete, nombre d'arguments) de leur source (amelioration 7) :
    une source de tete symbolique ne filtre qu'un sous-terme de meme signature ; les autres sources (variable
    seule, tete variable ou lambda) sont essayees partout. Pour chaque signature, les sens sont gardes dans
    leur ordre d'origine : memes voisins, dans le meme ordre, qu'en essayant tous les sens."""
    def __init__(self, regles_):
        self.par_cle, self.generales, self.cache = {}, [], {}
        for i, r in enumerate(regles_):
            h, args = decompose(r[2])
            if h[0] == 's':
                self.par_cle.setdefault((h[1], len(args)), []).append((i, r))
            else:
                self.generales.append((i, r))
        self.dst_l = [contient_l(r[3]) for r in regles_]
    def sens(self, u):
        h, args = decompose(u)
        cle = (h[1], len(args)) if h[0] == 's' else None
        if cle not in self.cache:
            self.cache[cle] = sorted(self.par_cle.get(cle, []) + self.generales, key=lambda x: x[0])
        return self.cache[cle]

def voisins(t, regles_, cands=(), quels=None, index=None, beta=True):
    """Les reecritures en une etape de t : (nouveau terme, preuve de l'etape, nom, sens, expansif).
    cands : les valeurs essayees pour les variables en plus des sens expansifs. quels : None (tous les
    sens), False (ordinaires seulement) ou True (expansifs seulement). index : IndexSens de regles_.
    beta : faux si ni t ni les valeurs essayees ne contiennent de lambda (alors seule une cible avec une
    lambda peut creer un redex). Le dernier element produit est la taille du nouveau terme quand il est
    sans lambda (deduite de celle de t), sinon None."""
    index = index or IndexSens(regles_)
    t_taille = None if beta else taille_terme(t)
    for chemin, u, k, tete in positions(t):
        u_taille = None
        for i, (nom, n, src, dst, sens, extra) in index.sens(u):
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
                sous = instancie(dst, s2)
                nouveau = remplace(t, chemin, sous)
                if beta or index.dst_l[i]:
                    nouveau, tn = nf_beta(nouveau), None
                else:
                    # sans lambda : pas de redex ; taille deduite de celle de t (amelioration 7)
                    if u_taille is None:
                        u_taille = taille_terme(u)
                    tn = t_taille - u_taille + taille_terme(sous)
                # instance de l'axiome : A t1 ... tn (variables inutilisees : [*]), a la place du sous-terme
                inst = ('s', nom)
                for i in range(n):
                    inst = ('a', inst, s2.get(i, IDENT))
                yield nouveau, remplace(t, chemin, inst), nom, sens, src[0] == '?' or bool(extra), tn

# ---------------------------------------------------------------- recherche bidirectionnelle
# cout d'une etape expansive dans la priorite (meilleur d'abord) : au-dela de 20, plus de changement
# sur les exemples de axioms_groupe.prf ; une expansion n'est essayee que si rien de moins cher ne reste
POIDS = 20

def cherche(l, r, regles_, max_termes=20000, max_taille=60, trace=False, largeur=False, diag=None):
    """Renvoie (chaine, nb de termes) ou (None, raison). chaine : liste de (terme, preuve, nom, sens)
    de l a r, le premier element etant (l, None, None, None) ; le sens est celui du parcours de l vers r.
    Recherche bidirectionnelle (amelioration 3) : par defaut meilleur d'abord, chaque cote developpant le terme de
    plus petite priorite (taille du terme + nombre d'etapes depuis son extremite), le cote dont le
    meilleur terme est le plus petit ; avec largeur, en largeur niveau par niveau (le cote dont la
    frontiere est la plus petite developpe un niveau entier) : chaine la plus courte. diag (--why) : dict
    rempli avec les termes atteints (vus), le nombre de reecritures ecartees par max_taille (trop_grands)
    et les valeurs essayees pour les variables en plus (cands)."""
    # termes en forme normale beta ; deux termes sont identifies s'ils ont la meme forme beta-eta (cle)
    l, r = nf_beta(l), nf_beta(r)
    if nf(l) == nf(r):
        return [(l, None, None, None)], 1
    cands = candidats(l, r) if any(e for *_, e in regles_) else ()
    # amelioration 7 : index des sens par signature ; un terme sans lambda est sa propre cle (deja en forme
    # normale beta-eta) ; la taille de chaque terme est calculee une fois (taille[cote][cle])
    index = IndexSens(regles_)
    cands_l = any(contient_l(c) for c in cands)
    def cle_de(t):
        return nf(t) if contient_l(t) else t
    vus = ({cle_de(l): None}, {cle_de(r): None})   # cle -> (terme, cle du precedent, preuve, nom, sens), par cote
    etapes = ({cle_de(l): 0}, {cle_de(r): 0})
    cout = ({cle_de(l): 0}, {cle_de(r): 0})       # etapes, une etape expansive comptant POIDS
    cles = ({}, {})                     # id d'un terme developpe ou a developper -> (cle, taille)
    explores = [2]
    if diag is not None:
        diag.update(vus=vus, trop_grands=0, cands=list(cands))

    def developpe(cote, t, quels=None):
        """Les voisins nouveaux de t, ajoutes a vus ; renvoie (nouveaux, rencontres)."""
        nouveaux, rencontres = [], []
        ct = cles[cote][id(t)][0] if id(t) in cles[cote] else cle_de(t)
        beta = cands_l or contient_l(t)
        for nouveau, preuve, nom, sens, expansif, tn in voisins(t, regles_, cands, quels, index, beta):
            sans_l = tn is not None       # ni t ni la cible sans lambda : le terme est sa propre cle
            if tn is None:
                tn = taille_terme(nouveau)
            if tn > max_taille:
                if diag is not None:
                    diag['trop_grands'] += 1
                continue
            cle = nouveau if sans_l else cle_de(nouveau)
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
            cles[cote][id(nouveau)] = (cle, tn)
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
            c, tn = cles[cote][id(t)] if id(t) in cles[cote] else (cle_de(t), taille_terme(t))
            return (tn + cout[cote][c] + plus, rang[0], t, expansif)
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

def deref(t, sigma):
    """t, ou la valeur de la variable t en suivant les liaisons de sigma (a la racine seulement)."""
    while t[0] == '?' and t[1] in sigma:
        t = sigma[t[1]]
    return t

def apparait(i, t, sigma):
    """La variable ?i apparait dans t, liaisons de sigma suivies (test d'occurrence)."""
    t = deref(t, sigma)
    if t[0] == '?':
        return t[1] == i
    if t[0] in ('v', 's'):
        return False
    return any(apparait(i, u, sigma) for u in t[1:])

def unifie_po(a, b, sigma):
    """Unification syntaxique (premier ordre, avec test d'occurrence) ; renvoie sigma etendue ou None.
    Les liaisons ne sont suivies qu'a la racine (deref), sans appliquer sigma aux sous-termes a chaque
    niveau (amelioration 7 : avant, applique a chaque niveau, cout quadratique) ; meme unificateur."""
    a, b = deref(a, sigma), deref(b, sigma)
    if a == b:
        return sigma
    if a[0] == '?' or b[0] == '?':
        if a[0] != '?':
            a, b = b, a
        if apparait(a[1], b, sigma):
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

@functools.lru_cache(maxsize=100000)
def vars_fs(t):
    """Les variables de t (ensemble fige, avec cache)."""
    return frozenset(vars_ordre(t, []))

@functools.lru_cache(maxsize=100000)
def decompose_c(t):
    h, args = decompose(t)
    return h, tuple(args)

MAX_REGLES_ORDONNEE = 25            # --max-rules par defaut avec --ordered (200 sinon)

class Completion:
    """Completion de Knuth-Bendix d'equations du premier ordre, ordre lexicographique sur les chemins (LPO).
    Chaque regle est un lemme demontre : & kbN (^v0 ... (preuve)), dont la preuve est une chaine
    $(s ; p1 ; ...) d'instances d'axiomes et de lemmes precedents placees dans leur contexte. Pour faith,
    un lemme verifie une fois est ensuite enregistre comme l'axiome ^v0 ... (L = R) qu'il demontre (sa
    conclusion), pour ne pas recalculer sa preuve a chaque usage ; pl relit les vraies definitions."""

    def __init__(self, equations, termes_but, precedence_txt, mots, trace=False, ordonne=False):
        self.trace = trace
        self.ordonne = ordonne            # completion ordonnee (amelioration 5) : equations non orientables gardees
        self.regles = []                  # (nom, n, gauche, droite) : gauche > droite (LPO)
        self.equations = []               # (nom, n, L, R) non orientables, utilisees dans le sens decroissant
        self.douteux = False              # une equation dont les deux cotes n'ont pas les memes variables
        self.rang_vars = None             # test de joignabilite close : ordre suppose entre les variables
        self.cache_lpo = {}               # (s, t) -> s > t, vide a chaque changement de rang_vars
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
        cle = (s, t)
        if cle not in self.cache_lpo:
            if len(self.cache_lpo) > 200000:
                self.cache_lpo.clear()
            self.cache_lpo[cle] = self.lpo_calcul(s, t)
        return self.cache_lpo[cle]

    def lpo_calcul(self, s, t):
        if t[0] == '?':
            if s == t:
                return False
            vs = vars_fs(s)
            if t[1] in vs:
                return True
            # ordre suppose entre les variables (joignabilite close) : s contient une variable plus grande
            return self.rang_vars is not None and any(self.rang_vars[y] > self.rang_vars[t[1]] for y in vs)
        if s[0] == '?':
            return False
        f, ss = decompose_c(s)
        g, ts = decompose_c(t)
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

    def pas(self, u, regles, equations):
        """Une reecriture de u a la racine : par une regle, ou par une equation dans le sens ou l'instance
        decroit (reecriture ordonnee : u > v pour la LPO) ; renvoie (v, preuve de l'etape) ou None."""
        for regle in regles:
            s = filtre(regle[2], u, {})
            if s is not None:
                return instancie(regle[3], s), self.instance(regle, s, filtrage=True)
        for eq in equations:
            for src, dst in ((eq[2], eq[3]), (eq[3], eq[2])):
                s = filtre(src, u, {})
                if s is None or not vars_fs(dst) <= vars_fs(src):
                    continue
                v = instancie(dst, s)
                if self.lpo(u, v):
                    return v, self.instance(eq, s, filtrage=True)
        return None

    def normalise(self, t, regles=None, equations=None):
        """Chaine [(t, None), (t1, p1), ...] de t a sa forme normale par les regles (et, en completion
        ordonnee, par les equations dans le sens decroissant)."""
        regles = self.regles if regles is None else regles
        equations = self.equations if equations is None else equations
        ch = [(t, None)]
        while True:
            for chemin, u, k, tete in positions(t):
                if tete or u[0] == '?':
                    continue
                res = self.pas(u, regles, equations)
                if res is None:
                    continue
                t = remplace(t, chemin, res[0])
                ch.append((t, remplace(ch[-1][0], chemin, res[1])))
                break
            else:
                return ch

    def reductible_par(self, t, regles, equations):
        return any(not tete and u[0] != '?' and self.pas(u, regles, equations) is not None
                   for _, u, _, tete in positions(t))

    def joignable_clos(self, s, t, max_vars=4):
        """Joignabilite close (Martin et Nipkow) : pour chaque ordre possible entre les valeurs des variables
        (egalites comprises : partitions ordonnees), les variables egales sont identifiees, la LPO compare
        les variables selon cet ordre (valable pour toute instance close qui le respecte) et s, t sont
        normalises par reecriture ordonnee ; vrai si les formes normales sont egales dans tous les cas :
        chaque instance close de s = t se demontre alors par des etapes decroissantes."""
        vs = vars_ordre(t, vars_ordre(s, []))
        if not vs or len(vs) > max_vars:
            return False
        def partitions_ordonnees(xs):
            if not xs:
                yield []
                return
            x, reste = xs[0], xs[1:]
            for p in partitions_ordonnees(reste):
                for i in range(len(p)):                  # x egal aux variables d'un bloc
                    yield p[:i] + [[x] + p[i]] + p[i + 1:]
                for i in range(len(p) + 1):              # x dans un nouveau bloc, a la place i
                    yield p[:i] + [[x]] + p[i:]
        try:
            for p in partitions_ordonnees(vs):
                sigma = {x: ('?', bloc[0]) for bloc in p for x in bloc[1:]}
                self.rang_vars = {bloc[0]: i for i, bloc in enumerate(p)}
                self.cache_lpo = {}
                s1, t1 = applique(s, sigma), applique(t, sigma)
                if self.normalise(s1)[-1][0] != self.normalise(t1)[-1][0]:
                    return False
            return True
        finally:
            self.rang_vars = None
            self.cache_lpo = {}

    def subsume_eq(self, s, t):
        """s = t est une instance d'une equation gardee, en une meme position de s et de t (le reste
        identique) : inutile de la garder."""
        for e in self.equations:
            for src, dst in ((e[2], e[3]), (e[3], e[2])):
                sg = filtre(src, s, {})
                if sg is not None and filtre(dst, t, sg) is not None:
                    return True
        hs, args_s = decompose(s)
        ht, args_t = decompose(t)
        if hs == ht and hs[0] == 's' and len(args_s) == len(args_t):
            diff = [(x, y) for x, y in zip(args_s, args_t) if x != y]
            if len(diff) == 1:
                return self.subsume_eq(*diff[0])
        return False

    def lemme(self, chaine):
        """Nouvelle regle a partir d'une chaine s = ... = t (s et t comparables) ; renvoie la regle."""
        chaine = sans_boucles(chaine)
        s, t = chaine[0][0], chaine[-1][0]
        corps = preuve_chaine([(t, q, None, None) for t, q in chaine])
        ordre = vars_ordre(corps, vars_ordre(t, vars_ordre(s, [])))
        m = {v: i for i, v in enumerate(ordre)}
        ren = lambda x: map_vars(x, lambda i: ('?', m[i]))
        s, t, corps = ren(s), ren(t), ren(corps)
        if self.lpo(t, s):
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

    def paires_critiques(self, a, b, ea=False, eb=False):
        """Paires critiques de la regle a (gauche l1) avec la regle b (renommee) en une position de l1.
        ea, eb : a, b sont une equation (dans un de ses deux sens) ; la paire n'est gardee que si chaque
        etape au pic peut decroitre (paire critique ordonnee : pas de droite > gauche pour l'instance)."""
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
            if ea and self.lpo(gauche, pic):
                continue
            if eb and self.lpo(applique(r2r, sigma), applique(l2r, sigma)):
                continue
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
            est_eq = res == 'unorientable'
            if est_eq and not self.ordonne:
                return False, 'equation that cannot be oriented: %s = %s' % (montre(ch[0][0]), montre(ch[-1][0]))
            if (est_eq and self.subsume_eq(ch[0][0], ch[-1][0])) or (
                    self.equations and self.joignable_clos(ch[0][0], ch[-1][0])):
                if self.trace:
                    print('ground joinable: %s = %s' % (montre(ch[0][0]), montre(ch[-1][0])))
                continue
            regle = self.lemme(ch)
            crees += 1
            if crees > max_regles:
                return False, 'limit of %d rules reached' % max_regles
            if self.trace:
                print('%s %s: %s %s %s' % ('equation' if est_eq else 'rule', regle[0], montre(regle[2]),
                                           '=' if est_eq else '->', montre(regle[3])))
            nouv_r, nouv_e = ([], [regle]) if est_eq else ([regle], [])
            # inter-reduction : une regle dont la gauche se reecrit par la nouvelle regle (ou equation)
            # redevient une equation a traiter ; sinon sa droite est normalisee ; une equation dont un cote
            # se reecrit redevient aussi une equation a traiter
            gardees = []
            for r in self.regles:
                if self.reductible_par(r[2], nouv_r, nouv_e):
                    self.ajoute_paire([(r[2], None), (r[3], self.instance(r, {}))])
                    continue
                cd = self.normalise(r[3], self.regles + nouv_r, self.equations + nouv_e)
                if len(cd) > 1:
                    r = self.lemme([(r[2], None), (r[3], self.instance(r, {}))] + cd[1:])
                gardees.append(r)
            eqs = []
            for e in self.equations:
                if self.reductible_par(e[2], nouv_r, nouv_e) or self.reductible_par(e[3], nouv_r, nouv_e):
                    self.ajoute_paire([(e[2], None), (e[3], self.instance(e, {}))])
                    continue
                eqs.append(e)
            self.regles = gardees + nouv_r
            self.equations = eqs + nouv_e
            if est_eq and variables(regle[2], set()) != variables(regle[3], set()):
                self.douteux = True
            # paires critiques de la nouvelle regle (ou des deux sens de la nouvelle equation) avec toutes
            orientees = [(r, False) for r in self.regles]
            for e in self.equations:
                orientees += [(e, True), ((e[0], e[1], e[3], e[2]), True)]
            nouvelles = [x for x in orientees if x[0] is regle or (est_eq and x[0][0] == regle[0]
                                                                  and x[0][2] == regle[3])]
            faites = set()
            for x in nouvelles:
                for y in orientees:
                    for a, b in ((x, y), (y, x)):
                        if (id(a[0]), id(b[0])) not in faites:
                            faites.add((id(a[0]), id(b[0])))
                            self.paires_critiques(a[0], b[0], a[1], b[1])
        if self.equations:
            return True, 'ground complete system of %d rules and %d equations (ordered completion), %d critical' \
                ' pairs processed, %d rules and equations made' % (len(self.regles), len(self.equations),
                                                                    traitees, crees)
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

def sans_boucles(ch):
    """La chaine sans ses boucles : quand un terme revient, les etapes entre ses deux occurrences sont
    retirees. Sinon la transitivite generalisee ";" peut apparier une etape du mauvais cote (une chaine
    t1 -> t2 -> t1 conclurait t2 = t2 au lieu de t1 = t1)."""
    res, pos = [], {}
    for t, p in ch:
        if t in pos:
            del res[pos[t] + 1:]
            pos = {u: i for i, (u, _) in enumerate(res)}
        else:
            pos[t] = len(res)
            res.append((t, p))
    return res

def inverse(ch):
    """La chaine parcourue a l'envers : chaque preuve d'etape vaut dans les deux sens."""
    termes = [t for t, _ in ch]
    preuves = [p for _, p in ch[1:]]
    return [(termes[-1], None)] + [(termes[i], preuves[i]) for i in range(len(preuves) - 1, -1, -1)]

def montre(t):
    """Affichage d'un terme a variables ?i."""
    return show(map_vars(t, lambda i: ('s', '?%d' % i)))

# ---------------------------------------------------------------- programme principal
# ---------------------------------------------------------------- variables dans le but : surreduction (amelioration 4)
def instance_regle(regle, theta, decalage):
    """Preuve de l'etape : instance A t0 ... t(n-1) de la regle renommee (variables decalees)."""
    nom, n, _, _ = regle
    inst = ('s', nom)
    for i in range(n):
        inst = ('a', inst, applique(('?', decalage + i), theta))
    return inst

def signature(t):
    """(symbole de tete, nombre d'arguments) d'un terme du premier ordre (None pour une variable)."""
    h, args = decompose(t)
    return (h[1], len(args)) if h[0] == 's' else None

def index_regles(regles_):
    """Les regles rangees par signature de leur cote gauche."""
    idx = {}
    for regle in regles_:
        idx.setdefault(signature(regle[2]), []).append(regle)
    return idx

def reductible(t, idx):
    """Vrai si une regle (index par signature) s'applique a un sous-terme (position d'argument, pas une
    variable) de t."""
    return any(not tete and u[0] != '?' and any(filtre(g, u, {}) is not None
                                                for _, _, g, _ in idx.get(signature(u), ()))
               for _, u, _, tete in positions(t))

def surreduit(l, r, k, regles_, max_etats=20000, max_taille=60, max_reponses=10, trace=False, comp=None):
    """Surreduction (narrowing) du but l = r a variables ?0 ... ?k-1 : un etat est une paire de termes
    (s, t) avec leurs chaines depuis l et r ; une etape unifie un sous-terme (position d'argument, pas une
    variable) de s ou de t avec le cote gauche d'une regle renommee et le remplace par le cote droit ; une
    reponse est trouvee quand s et t s'unifient. Meilleur d'abord (taille de s et t + nombre d'etapes).
    Les chaines (listes chainees) ne sont pas instanciees a chaque etape : l'etat garde la substitution
    cumulee (triangulaire), appliquee aux seules reponses. Avec comp (systeme complet), surreduction
    normalisante : chaque terme est mis en forme normale, et un etat ou une reponse dont une valeur des
    variables du but n'est pas en forme normale est ecarte (les valeurs en forme normale suffisent, les
    autres leur sont egales). Renvoie (reponses, raison) ; chaque reponse est (valeurs des variables du
    but, chaine de l instancie a r instancie)."""
    rang = [0]
    def entree(etat):
        rang[0] += 1
        return (taille_terme(etat[0]) + taille_terme(etat[1]) + etat[6], rang[0], etat)
    def normalise(t, hist):
        if comp is None:
            return t, hist
        ch = comp.normalise(t, None, [])        # regles seulement (les equations : etapes de surreduction)
        for u, p in ch[1:]:
            hist = (hist, u, p)
        return ch[-1][0], hist
    def deroule(hist, sigma):
        ch = []
        while hist is not None:
            hist, u, p = hist
            ch.append((applique(u, sigma), None if p is None else applique(p, sigma)))
        return ch[::-1]
    idx = index_regles(regles_)
    idx_comp = index_regles(comp.regles) if comp is not None else None
    def subsume(w, v):
        """Avec comp : v est une instance de la reponse w, a normalisation pres (w t, mis en forme
        normale, donne v) : v n'apprend rien de plus."""
        if comp is None:
            return False
        theta = {}
        for wi, vi in zip(w, v):
            t2 = filtre(wi, vi, theta)
            if t2 is not None:
                theta = t2
        if not set(vars_ordre(('t',) + tuple(w), [])) <= set(theta):
            return False
        return all(comp.normalise(instancie(wi, theta))[-1][0] == vi for wi, vi in zip(w, v))
    def red_nouveau(w, theta):
        """w (valeur d'avant, irreductible, resolue par la substitution precedente) devient-elle reductible
        une fois instanciee par theta ? Seuls les sous-termes contenant une variable que theta vient de lier
        peuvent l'etre (amelioration 7 : avant, chaque valeur changee etait reverifiee en entier)."""
        def rec(w):
            """(reductible, instance de w par theta), construite de bas en haut (sans reappliquer theta)."""
            if w[0] == '?':
                if w[1] not in theta:
                    return False, w
                v = applique(w, theta)
                return reductible(v, idx_comp), v
            h, args = decompose(w)
            insts = []
            for a in args:
                red, ia = rec(a)
                if red:
                    return True, None
                insts.append(ia)
            if all(ia is a for ia, a in zip(insts, args)):
                return False, w               # inchange : deja irreductible
            wi = h
            for ia in insts:
                wi = ('a', wi, ia)
            return any(filtre(g, wi, {}) is not None for _, _, g, _ in idx_comp.get(signature(wi), ())), wi
        return rec(w)[0]
    def irreductibles(vals, avant=None, theta=None):
        """Valeurs en forme normale (seulement celles qui ont change depuis avant, ou theta les a obtenues
        en instanciant avant)."""
        if comp is None:
            return True
        if theta is not None:
            return not any(red_nouveau(avant[j], theta) for j, x in enumerate(vals) if x != avant[j])
        return not any(reductible(x, idx_comp) for j, x in enumerate(vals) if avant is None or x != avant[j])
    but = [('?', i) for i in range(k)]
    s0, hs = normalise(l, (None, l, None))
    t0, ht = normalise(r, (None, r, None))
    tas = [entree((s0, t0, hs, ht, {}, k, 0))]
    vus, reponses, deja, etats = set(), [], set(), 1
    while tas:
        _, _, (s, t, hs, ht, sigma, libre, n_etapes) = heapq.heappop(tas)
        v_etat = [applique(x, sigma) for x in but]
        mu = unifie_po(s, t, sigma)
        if mu is not None:
            v = [applique(x, mu) for x in but]
            cle = tuple(canonique_vars(v))
            if cle not in deja and irreductibles(v, v_etat, mu) and not any(subsume(w, v) for w, _ in reponses):
                deja.add(cle)
                # une reponse deja trouvee, instance de la nouvelle, est retiree
                reponses = [(w, c) for w, c in reponses if not subsume(v, w)]
                reponses.append((v, sans_boucles(deroule(hs, mu) + inverse(deroule(ht, mu))[1:])))
                if trace:
                    print('answer: ' + ', '.join(montre(x) for x in v))
                if len(reponses) >= max_reponses:
                    return reponses, 'limit of %d answers reached' % max_reponses
        for cote in (0, 1):
            u0, autre0 = (s, t) if cote == 0 else (t, s)
            for chemin, u, _, tete in positions(u0):
                if tete or u[0] == '?':
                    continue
                for regle in idx.get(signature(u), ()):
                    nom, n, g, d = regle
                    gr = map_vars(g, lambda i: ('?', libre + i))
                    theta = unifie_po(u, gr, sigma)
                    if theta is None:
                        continue
                    v2 = [applique(x, theta) for x in but]
                    if not irreductibles(v2, v_etat, theta):
                        continue
                    dr = map_vars(d, lambda i: ('?', libre + i))
                    base = applique(u0, theta)
                    nouveau = applique(remplace(u0, chemin, dr), theta)
                    autre = applique(autre0, theta)
                    if taille_terme(nouveau) > max_taille or taille_terme(autre) > max_taille:
                        continue
                    h = ((hs, ht)[cote], nouveau, remplace(base, chemin, instance_regle(regle, theta, libre)))
                    nouveau, h = normalise(nouveau, h)
                    if cote == 0:
                        etat = (nouveau, autre, h, ht, theta, libre + n, n_etapes + 1)
                    else:
                        etat = (autre, nouveau, hs, h, theta, libre + n, n_etapes + 1)
                    cle = tuple(canonique_vars([etat[0], etat[1]] + v2))
                    if cle in vus:
                        continue
                    vus.add(cle)
                    etats += 1
                    if trace:
                        print('%s %s = %s' % ('l:' if cote == 0 else 'r:', montre(etat[0]), montre(etat[1])))
                    if etats >= max_etats:
                        return reponses, 'limit of %d states reached' % max_etats
                    heapq.heappush(tas, entree(etat))
    return reponses, 'search space exhausted: %d states with terms of at most %d nodes' % (etats, max_taille)

def canonique_vars(termes):
    """Les termes avec leurs variables renumerotees dans l'ordre d'apparition (cle d'egalite a renommage pres)."""
    ordre = []
    for t in termes:
        vars_ordre(t, ordre)
    m = {v: i for i, v in enumerate(ordre)}
    return [map_vars(t, lambda i: ('?', m[i])) for t in termes]

def reponses_but(l, r, noms, l_txt, r_txt, regles_, comp, fichier, opts, res=None):
    """Affiche les reponses du but a variables, chacune avec sa preuve verifiee ; renvoie le code de sortie.
    res : Resultat a completer (message, preuves, lemmes)."""
    try:
        reps, info = surreduit(l, r, len(noms), regles_, opts['max'] if opts['max_donne'] else 2000,
                               opts['taille'], opts['reponses'],
                               opts['trace'], comp if comp is not None and comp.complet_clos else None)
    except RecursionError:
        reps, info = [], 'terms nested too deeply'
    ok, ecrits, lemmes_txt = True, [], ''
    preuves = []
    for vals, ch in reps:
        preuves.append(show(map_vars(preuve_chaine([(t, q, None, None) for t, q in ch]), lambda i: IDENT)))
    if comp is not None:
        lemmes_txt = comp.lemmes_utiles(' '.join(preuves))
        affiche_lemmes(lemmes_txt)
    if opts['share'] and preuves:
        mots = set(re.findall(r'[A-Za-z0-9_]+', bc.lit_script(fichier) + lemmes_txt))
        preuves, texte = partage_preuves(preuves, mots)
        lemmes_txt += texte
    for i, ((vals, ch), preuve) in enumerate(zip(reps, preuves), 1):
        libres = canonique_vars(vals + [ch[0][0], ch[-1][0]])
        nomme = lambda t: show(map_vars(t, lambda j: ('s', '_%d' % (j + 1))))
        valeurs = ', '.join('%s = %s' % (x, nomme(v)) for x, v in zip(noms, libres))
        general = '%s = %s' % (nomme(libres[-2]), nomme(libres[-1]))
        nb_libres = len(vars_ordre(ch[0][0], vars_ordre(ch[-1][0], [])))
        inst_l, inst_r = map_vars(ch[0][0], lambda j: IDENT), map_vars(ch[-1][0], lambda j: IDENT)
        print('answer %d: %s   (%s)' % (i, general, valeurs))
        if nb_libres:
            print('(%s: any value; proof given for [*])' % ', '.join('_%d' % (k + 1) for k in range(nb_libres)))
        print('proof (narrowing, %d rewriting steps): %s' % (len(ch) - 1, preuve))
        ok = bc.verifie(preuve, inst_l, inst_r, show(inst_l), show(inst_r), fichier, opts['pl'], lemmes_txt) and ok
        ecrits.append(('answer %d: %s' % (i, general), show(inst_l), show(inst_r), preuve))
    print('%d answer(s), list possibly incomplete (%s)' % (len(reps), info))
    if res is not None:
        res.info, res.preuves, res.lemmes = info, ecrits, lemmes_txt
    if not reps:
        return 1
    code = 0 if ok else 3
    if opts['write'] and code == 0:
        if not bc.ecrit_script(fichier, opts['write'], '%s = %s' % (l_txt, r_txt), ecrits, opts['pl'],
                               lemmes_txt, 'equational_search.py', titre_lemmes(comp, opts)):
            code = 3
    return code

def lire_but_eq(l_txt, r_txt):
    """Lit l et r ; les variables ?x des deux cotes sont communes. Renvoie (l, r, noms)."""
    l, noms = bc.lire_but(l_txt)
    r, noms_r = bc.lire_but(r_txt)
    if noms_r:
        tous = noms + [x for x in noms_r if x not in noms]
        r = map_vars(r, lambda i: ('?', tous.index(noms_r[i])))
        noms = tous
    return l, r, noms

# ---------------------------------------------------------------- --share et --why (amelioration 6)
def sous_expressions(t, tete=False):
    """Les sous-expressions de t (terme ou preuve) avec leur indicateur tete (fonction d'une application)."""
    yield t, tete
    if t[0] == 'a':
        yield from sous_expressions(t[1], True)
        yield from sous_expressions(t[2])
    elif t[0] in ('l', 'dol'):
        yield from sous_expressions(t[1])
    elif t[0] in ('semi', 'eq'):
        yield from sous_expressions(t[1])
        yield from sous_expressions(t[2])

def partage_preuves(preuves, mots):
    """--share : les sous-expressions (termes et sous-preuves, hors fonction d'une application, sans
    indice de De Bruijn libre, d'au moins 3 noeuds) qui apparaitraient au moins deux fois dans le texte
    final sont definies une fois (& lemma1 (...).) et remplacees par leur nom, comme le --share de
    backward_chaining.py. Renvoie (nouvelles preuves, texte des definitions), apres affichage."""
    macros, faith.macros = faith.macros, {}  # lecture sans developper les definitions (noms gardes)
    try:
        termes = [parse(p) for p in preuves]
    finally:
        faith.macros = macros
    uniques = {}
    for t in termes:
        for u, tete in sous_expressions(t):
            if not tete:
                uniques.setdefault(u, None)
    apparitions = dict.fromkeys(uniques, 0)
    for t in termes:
        apparitions[t] += 1
    def directs(u):
        """Sous-expressions immediates (hors tete), en descendant a travers les fonctions d'application."""
        res = []
        def va(v, tete):
            if not tete:
                res.append(v); return
            if v[0] == 'a':
                va(v[1], True); va(v[2], False)
        if u[0] == 'a':
            va(u[1], True); va(u[2], False)
        elif u[0] in ('l', 'dol'):
            res.append(u[1])
        elif u[0] in ('semi', 'eq'):
            res += [u[1], u[2]]
        return res
    nommees = []
    for u in sorted(uniques, key=lambda u: -taille_terme(u)):
        c = apparitions[u]
        # nommer u fait gagner c fois son texte moins le nom, et coute sa definition & lemmaN (...).
        long_u = len(show(u))
        if c >= 2 and taille_terme(u) >= 3 and not libre_sous(u, 10 ** 9) and \
                c * (long_u - 7) > long_u + 15:
            nommees.append(u); c = 1
        for v in directs(u):
            apparitions[v] += c
    noms, n = {}, 0
    for u in reversed(nommees):             # les plus petites d'abord : chacune n'utilise que les precedentes
        n += 1
        while 'lemma%d' % n in faith.macros or 'lemma%d' % n in mots:
            n += 1
        noms[u] = 'lemma%d' % n
    def remplace_noms(u, racine=True):
        if not racine and u in noms:
            return ('s', noms[u])
        if u[0] in ('s', 'v', '?'):
            return u
        if u[0] == 'a':
            return ('a', remplace_noms_tete(u[1]), remplace_noms(u[2], False))
        return (u[0],) + tuple(remplace_noms(v, False) for v in u[1:])
    def remplace_noms_tete(u):
        if u[0] == 'a':
            return ('a', remplace_noms_tete(u[1]), remplace_noms(u[2], False))
        return u
    texte = ''
    for u in reversed(nommees):
        d = show(remplace_noms(u))
        print('& %s (%s).' % (noms[u], d))
        faith.macros[noms[u]] = parse(d)
        texte += '& %s (%s).\n' % (noms[u], d)
    nouvelles = [show(remplace_noms(t, t not in noms)) for t in termes]
    if not nommees:
        print('sharing: no repeated sub-proof worth naming')
        return list(preuves), ''
    avant = sum(len(p) for p in preuves)
    apres = sum(len(p) for p in nouvelles) + sum(len(l) - 4 for l in texte.splitlines())
    print('sharing: %d lemma(s), %d characters instead of %d' % (len(nommees), apres, avant))
    return nouvelles, texte

def ecart(a, b):
    """Nombre de noeuds qui different entre a et b (sous-termes differents comptes en entier)."""
    if a == b:
        return 0
    if a[0] == b[0] == 'a':
        return ecart(a[1], b[1]) + ecart(a[2], b[2])
    return taille_terme(a) + taille_terme(b)

def pourquoi(diag, l, r, equations, axiomes, opts, lignes_max=200):
    """--why : explication d'un echec de la recherche par reecriture."""
    lignes = []
    vus = diag.get('vus')
    if vus is not None:
        termes = [sorted((v[0] if v is not None else (l, r)[c] for v in vus[c].values()),
                         key=lambda t: (taille_terme(t), show(t))) for c in (0, 1)]
        for c, cote in enumerate(('l', 'r')):
            lignes.append('terms reached from %s: %d%s' % (cote, len(termes[c]), '' if len(termes[c]) > 8 else
                                                          ' (all listed)'))
            for t in termes[c][:8]:
                lignes.append('  ' + show(t))
        a, b = termes[0][:200], termes[1][:200]
        if a and b:
            d, _, t, u = min(((ecart(t, u), taille_terme(t) + taille_terme(u), show(t), show(u))
                              for t in a for u in b))
            lignes.append('closest terms (among the 200 smallest of each side, %d nodes differ):' % d)
            lignes.append('  from l: ' + t)
            lignes.append('  from r: ' + u)
        if diag.get('trop_grands'):
            lignes.append('rewritings not explored (terms larger than --max-size %d): %d'
                          % (opts['taille'], diag['trop_grands']))
    toutes = regles(equations, True)
    if not opts['expand']:
        exp = [x for x in toutes if x[2][0] == '?' or x[5]]
        if exp:
            lignes.append('expansive directions not used (--no-expand): ' + ', '.join(
                '%s %s' % (x[0], x[4]) for x in exp))
    elif diag.get('cands') is not None and any(x[5] for x in toutes):
        lignes.append('values tried for the variables only in the target of a direction: ' +
                      (', '.join(show(c) for c in diag['cands'][:10]) or 'none') +
                      (' ...' if len(diag['cands']) > 10 else ''))
    noms_eq = {e[0] for e in equations}
    autres = [nom for nom, _ in axiomes if nom not in noms_eq]
    if autres:
        lignes.append('definitions not used as equations (no "=" or trivial): ' + ', '.join(autres))
    print('why:')
    for x in lignes[:lignes_max]:
        print('  ' + x)
    if len(lignes) > lignes_max:
        print('  ... (%d lines)' % len(lignes))

def titre_lemmes(comp, opts):
    if not opts['share']:
        return 'lemmas proved by completion (--complete)'
    return 'lemmas proved by completion (--complete), then shared sub-proofs (--share)' if comp else \
        'shared sub-proofs (--share)'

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

def completion(equations, l, r, opts, texte_script, decide=True):
    """--complete (amelioration 2). Renvoie (comp, preuve, code) : preuve trouvee par les formes normales
    (code None), ou code de sortie (1 : non definitif... ou definitif), ou (comp, None, None) pour continuer
    par la recherche avec les regles demontrees en plus."""
    po = [e for e in equations if premier_ordre(e[2]) and premier_ordre(e[3])]
    exclues = [e[0] for e in equations if e not in po]
    but_po = premier_ordre(l) and premier_ordre(r)
    mots = set(re.findall(r'[A-Za-z0-9_]+', texte_script))
    comp = Completion(po, [l, r] if but_po else [], opts['precedence'], mots, opts['trace'], opts['ordered'])
    try:
        complet, info = comp.complete(opts['max_regles'], opts['max'])
    except RecursionError:
        complet, info = False, 'terms nested too deeply'
    # comp.complet : systeme convergent (sans equation), pour la surreduction normalisante ; complet : le
    # systeme decide les buts clos (avec des equations : seulement si chacune a les memes variables des
    # deux cotes, sinon des instances closes ne seraient pas reecrites)
    comp.complet = complet and not comp.equations
    if complet and comp.douteux:
        info += '; not decisive: an equation has different variables on its two sides'
        complet = False
    comp.complet_clos = complet
    print('completion: ' + (info if complet else 'failed (%s)' % info))
    print('precedence: ' + ' > '.join(comp.precedence))
    if exclues:
        print('equations not used by completion (not first-order): ' + ', '.join(exclues))
    for k, (nom, _, g, d) in enumerate(comp.regles):
        if k == 40:
            print('  ... (%d rules)' % len(comp.regles)); break
        print('  %s: %s -> %s' % (nom, montre(g), montre(d)))
    for k, (nom, _, g, d) in enumerate(comp.equations):
        if k == 40:
            print('  ... (%d equations)' % len(comp.equations)); break
        print('  %s: %s = %s   (ordered)' % (nom, montre(g), montre(d)))
    if not decide:                    # but a variables : seulement les regles (pour la surreduction)
        return comp, None, None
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
            print('no proof: different normal forms in a %scomplete system, l = r does not follow from the'
                  ' equations' % ('ground ' if comp.equations else ''))
            return comp, None, 1
        print('different normal forms (not definitive: some equations are not used by completion)')
        return comp, None, None
    ch = sans_boucles(cl + inverse(cr)[1:])
    preuve = show(preuve_chaine([(t, q, None, None) for t, q in ch]))
    opts_lemmes = comp.lemmes_utiles(preuve)
    affiche_lemmes(opts_lemmes)
    print('proof (completion, normal form %s, %d rewriting steps): %s' % (show(cl[-1][0]), len(ch) - 1, preuve))
    print('  ' + show(ch[0][0]))
    for k, (t, p) in enumerate(ch[1:]):     # de l vers la forme normale, puis de la forme normale vers r
        print('  = %s   [%s %s]' % (show(t), nom_etape(p), '->' if k < len(cl) - 1 else '<-'))
    opts['lemmes_completion'] = opts_lemmes
    return comp, preuve, None

def options_defaut():
    """Options par defaut (les memes que sans option sur la ligne de commande)."""
    return {'pl': None, 'trace': False, 'max': 20000, 'taille': 60, 'write': None,
            'expand': True, 'largeur': False, 'complete': False, 'precedence': [],
            'max_regles': 200, 'reponses': 10, 'max_donne': False, 'ordered': False,
            'max_regles_donne': False, 'share': False, 'why': False,
            'lemma': None, 'library': None, 'generalize': [], 'simp': False}

def main(argv):
    args, opts, i = [], options_defaut(), 0
    while i < len(argv):
        if argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--max': opts['max'] = int(argv[i + 1]); opts['max_donne'] = True; i += 2
        elif argv[i] == '--max-size': opts['taille'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--trace': opts['trace'] = True; i += 1
        elif argv[i] == '--no-expand': opts['expand'] = False; i += 1
        elif argv[i] == '--breadth': opts['largeur'] = True; i += 1
        elif argv[i] == '--complete': opts['complete'] = True; i += 1
        elif argv[i] == '--ordered': opts['ordered'] = True; opts['complete'] = True; i += 1
        elif argv[i] == '--share': opts['share'] = True; i += 1
        elif argv[i] == '--why': opts['why'] = True; i += 1
        elif argv[i] == '--simp': opts['simp'] = True; i += 1
        elif argv[i] == '--lemma': opts['lemma'] = argv[i + 1]; i += 2
        elif argv[i] == '--library': opts['library'] = argv[i + 1]; i += 2
        elif argv[i] == '--generalize': opts['generalize'] = [x for x in argv[i + 1].split(',') if x]; i += 2
        elif argv[i] == '--answers': opts['reponses'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--precedence': opts['precedence'] = argv[i + 1].split(','); opts['complete'] = True; i += 2
        elif argv[i] == '--max-rules': opts['max_regles'] = int(argv[i + 1]); opts['complete'] = True; opts['max_regles_donne'] = True; i += 2
        elif argv[i].startswith('--'):
            print('unknown option: %s' % argv[i]); return 2
        else: args.append(argv[i]); i += 1
    if len(args) != 3:
        print('usage: python3 equational_search.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--max N] [--max-size N] '
              '[--trace] [--write OUT.prf] [--no-expand] [--breadth] [--complete] [--precedence S1,S2,...] '
              '[--max-rules N] [--ordered] [--answers N] [--share] [--why] [--simp] [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]'); return 2
    return recherche_preuve(*args, opts).code

def recherche_preuve(fichier, l_txt, r_txt, opts=None):
    """Cherche une preuve de l = r (ou les reponses d'un but a variables) par reecriture, affiche comme le
    programme et renvoie un bc.Resultat. opts : options (celles qui manquent : par defaut ; 'complete',
    'max_donne', 'max_regles_donne' comme les fixent --ordered, --max, --max-rules)."""
    o = options_defaut()
    o.update(opts or {})
    opts, res = o, bc.Resultat()
    if opts['ordered'] and not opts['max_regles_donne']:
        # la completion ordonnee peut ne pas terminer (groupes abeliens) et chaque regle coute davantage
        # (test de joignabilite close) : limite plus basse par defaut
        opts['max_regles'] = MAX_REGLES_ORDONNEE
    if opts['write'] and bc.os.path.exists(opts['write']) and bc.os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return res.fin(2)
    erreur = bc.prepare_bibliotheque(fichier, opts, l_txt, r_txt)
    if erreur:
        print(erreur); return res.fin(2)
    texte_script = bc.lit_script(fichier)
    try:
        axiomes = bc.lemmes_d_abord(bc.lire_axiomes(texte_script))
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    bc.fige_bibliotheque()
    # axiomes qui ne sont pas des equations : pas utilises par la reecriture (sauf chainage arriere d'abord)
    res.ignores = [nom for nom, t in axiomes if en_equation(nom, t) is None]
    try:
        l, r, noms = lire_but_eq(l_txt, r_txt)
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    if noms and opts['lemma']:
        print('--lemma: the goal must be closed (no ?x variable)'); return res.fin(2)
    if noms:
        # variables dans le but (amelioration 4) : surreduction avec les regles completees (--complete) ou
        # les sens ordinaires des equations
        if r == IDENT:
            print('goal variables with r = [*]: use backward_chaining.py or forward_chaining.py'); return res.fin(2)
        equations = [e for e in (en_equation(nom, t) for nom, t in axiomes) if e is not None]
        comp = None
        if opts['complete']:
            comp, _, _ = completion(equations, l, r, opts, texte_script, decide=False)
            # equations gardees par la completion ordonnee : utilisees dans les deux sens
            regles_ = comp.regles + [x for nom, n, g, d in comp.equations
                                     for x in ((nom, n, g, d), (nom, n, d, g))]
        else:
            regles_ = [(nom, n, src, dst) for nom, n, src, dst, _, extra in regles(equations, False)]
        if not all(premier_ordre(t) for t in (l, r)):
            print('goal with variables not first-order: not handled'); return res.fin(2)
        return res.fin(reponses_but(l, r, noms, l_txt, r_txt, regles_, comp, fichier, opts, res))
    preuve, lemmes_txt, comp = None, '', None
    # --simp : but simplifie d'abord (regles orientees par la LPO, simp.py), preuve recollee a la fin
    l0, r0, cl, cr = l, r, None, None
    if opts['simp'] and premier_ordre(l) and premier_ordre(r):
        import simp as sp
        s = sp.Simp(axiomes, [l, r], set(re.findall(r'[A-Za-z0-9_]+', texte_script)))
        cl, cr = s.normalise(l)[0], s.normalise(r)[0]
        l, r = cl[-1][0], cr[-1][0]
        print('simp: %d rule(s); goal simplified to %s = %s (%d and %d step(s))'
              % (len(s.regles), show(l), show(r), len(cl) - 1, len(cr) - 1))
        if l == r:
            preuve = sp.colle(cl, None, cr)
            print('proof (simp, equal normal forms): ' + preuve)
            cl = None
        elif len(cl) == 1 and len(cr) == 1:
            cl = None                     # rien de simplifie : rien a recoller
    if r == IDENT and preuve is None:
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
            if code is not None:          # "no" definitif : systeme complet, formes normales differentes
                res.info = 'different normal forms in a complete system'
                return res.fin(code, True)
            lemmes_txt = opts.get('lemmes_completion', '')
            if preuve is None:            # pas de decision : recherche avec, en plus, les regles demontrees
                deja = {e[0] for e in equations}
                equations += [rg for rg in comp.regles + comp.equations if rg[0] not in deja]
    if preuve is None:
        diag = {}
        try:
            ch, info = cherche(l, r, regles(equations, opts['expand']), opts['max'], opts['taille'], opts['trace'],
                                opts['largeur'], diag)
        except RecursionError:
            ch, info = None, 'no proof found (terms nested too deeply)'
        if ch is None:
            print(info)
            if opts['why']:
                pourquoi(diag, l, r, equations, axiomes, opts)
            res.info = info
            return res.fin(1)
        preuve = show(preuve_chaine(ch))
        if comp is not None:
            lemmes_txt = comp.lemmes_utiles(preuve)
            affiche_lemmes(lemmes_txt)
        print('proof (%d rewriting steps, %d terms explored): %s' % (len(ch) - 1, info, preuve))
        print('  ' + show(ch[0][0]))
        for t, _, nom, sens in ch[1:]:
            print('  = %s   [%s %s]' % (show(t), nom, sens))
    if cl is not None:
        preuve = sp.colle(cl, preuve, cr)
        print('proof of the original goal (simp): ' + preuve)
    l, r = l0, r0
    if opts['share']:
        (preuve,), texte = partage_preuves([preuve], set(re.findall(r'[A-Za-z0-9_]+', texte_script + lemmes_txt)))
        if texte:
            lemmes_txt += texte
            print('proof with shared sub-proofs: ' + preuve)
    code = 0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl'], lemmes_txt) else 3
    res.preuves, res.lemmes = [('', l_txt, r_txt, preuve)], lemmes_txt
    if opts['write'] and code == 0:
        if not bc.ecrit_script(fichier, opts['write'], '%s = %s' % (l_txt, r_txt), [('', l_txt, r_txt, preuve)],
                               opts['pl'], lemmes_txt, 'equational_search.py', titre_lemmes(comp, opts)):
            code = 3
    return res.fin(bc.lemme_si_demande(code, fichier, l_txt, r_txt, preuve, lemmes_txt, opts, 'equational_search.py'))

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
