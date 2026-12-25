# Prototype: automatic proof search by forward chaining (approach 2).
#
# Same axioms as backward_chaining.py (Horn clauses ^x... (P1 (... (Pk C))) = [*], guarded clauses
# ^x... (P1 (... (Pk (C = [*])))), value clauses ... = V such as RPA ... = top, variable premises such
# as MP of scripts/safe_logic.prf), same goals l = [*] or l = V, same proofs $(Q1 (... G) ; A t...)
# checked again by faith and, with --pl, by pl.
# Instead of starting from the goal, the search starts from the facts (clauses without premise) and
# applies the clauses to the facts already known, pass after pass (semi-naive evaluation: in each pass,
# at least one premise uses a fact found in the previous pass), until the goal is found or no new fact
# appears (saturation). Each fact is kept with its first proof: since the facts of pass n need n passes,
# that proof has the least number of passes.
# A clause P1 (... (Pk C)) can be read with several decompositions (k premises, conclusion C); the goal
# chooses in backward chaining. Here the decompositions used are those whose conclusion has a relevant
# signature (head symbol, number of arguments): that of the goal, then those of the premises of the
# decompositions used (fixed point); a variable conclusion (MP of safe_logic.prf) is always used. The
# computation stays bottom-up; only the set of rules depends on the goal.
# Without function symbols (Datalog), the saturation always terminates and "no proof (saturation
# complete ...)" is a definitive no. Otherwise use --term-depth N (facts deeper than N discarded; point 7:
# N is raised to the depth of the goal, as in backward chaining, so that the goal and its answers are
# never cut; a general fact is never shallower than its instances, so discarding it loses nothing more) and
# --exclude S1,S2,... (facts containing these symbols discarded); --max N limits the number of facts.
# Joins: facts are indexed by head signature and, for each argument position, by the shape of the
# argument (head kind, symbol, number of arguments; a variable argument matches every shape); a premise
# looks up its most selective position, facts being kept in the order they were found (same proofs).
# The premise from the previous pass comes first, then the premise with the fewest candidate facts
# (clauses with a variable premise: within each priority class). A join is cut as soon as the
# conclusion would be discarded (--term-depth, --exclude), tested without building the resolved term;
# a ground fact is matched without occurs check.
# Ground facts (point 3): the proof tree of a ground fact has no variable and is already canonical; it
# is reused as it is in the trees of the facts deduced from it (otherwise each new fact would traverse
# all its sub-proofs: a quadratic cost on a chain of facts), and it is not renamed. A premise that must
# come from the previous pass looks at the facts of that pass directly when they are fewer than the
# candidates of the index. With --magic, the semi-naive constraints are attached to the premises, not
# to the evaluation order (which changes with the number of candidates).
# --magic: goal-directed saturation (magic sets, in the general form of "magic templates"). Demands
# (goals with variables, the first one being the goal) are saturated together with the facts: a clause is
# applied only to a demand its conclusion unifies with (all decompositions, chosen by the demand as in
# backward chaining); each premise reached during the join, instantiated by the bindings already made,
# becomes a demand (generalized if deeper than --term-depth); the fact produced is the instantiated
# demand. Join order: first a premise already demanded (a premise not yet demanded will be demanded
# later, with more bindings), with the fewest candidate facts. Same answers, and "saturation complete" is still a definitive no; --max counts facts + demands. Without
# --term-depth, demands can grow without end (axioms_fonction_infinie.prf), as calls in backward chaining.
# For a goal whose arguments are all variables (thm ?x), --magic is useless and much slower.
# --shortest (point 5): each proof given is a shortest one (fewest axiom uses, then least depth), as with
# backward_chaining.py --shortest (the proof with the fewest passes can use more axioms). The size and
# depth of the proof of each fact are kept; when a known fact is deduced again with a shorter proof, its
# proof is replaced and the fact is treated as new in the next pass, so that the facts deduced from it
# are rebuilt (sizes only decrease: this ends). The goal does not stop the search (complete fixed
# point). With --magic too. "shortest proof" only if no fact is discarded and the limit is not reached.
# --why (point 6): when there is no proof, explanation from the facts computed, as with
# backward_chaining.py --why: for each axiom whose conclusion unifies with the goal, the premises
# without any fact (failed sub-goals), explained in turn; if all the premises have facts, why the
# conclusion is missing (deeper than --term-depth, excluded symbol, limit); a sub-goal deeper than
# --term-depth or with an excluded symbol is not explained further. Then the failed sub-goals that no
# axiom concludes, and the relevant signatures without any fact. At most 200 lines; the combinations
# of facts are enumerated up to 20000 unifications per axiom (beyond: "maybe others").
# --dump OUT.prf (point 9): complete saturation (no stop at the goal), then the input script followed
# by every fact computed, in the order of discovery, as a lemma & factN (...): a closed fact proves
# C = [*] (or C = V) and its proof names the facts already written; a fact with variables is abstracted
# like an axiom, & factN (^v0 ^v1 (...)), factN t0 t1 proving an instance. Each fact checked by faith
# and, with --pl, the written file read again by pl (with a check of each fact). A library of lemmas.
#
# Usage (from python/):
#   python3 forward_chaining.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--trace] [--max N] [--share]
#                               [--term-depth N] [--exclude S1,S2,...] [--write OUT.prf] [--magic] [--shortest] [--why]
#                               [--dump FACTS.prf]
#   example: python3 forward_chaining.py axioms_famille.prf "grandparent allan charles"
#   example: python3 forward_chaining.py axioms_famille.prf "ancestor allan ?x"
#   example: python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5
#   example: python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3
#   example: python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --magic
#
# From Python: recherche_preuve(file, l, r, opts) does what the command line does (same output) and returns
# a bc.Resultat (code, etat 'proof'/'no'/'not_found'/'not_handled'/'check_failed', info, preuves, lemmes,
# ignores: axioms the method does not use), so that another program can chain the search programs.
# ------------------------------------------------------------------------------------------------
#
# Prototype : recherche automatique de preuve par chainage avant (approche 2).
#
# Memes axiomes que backward_chaining.py (clauses de Horn ^x... (P1 (... (Pk C))) = [*], clauses gardees
# ^x... (P1 (... (Pk (C = [*])))), clauses de valeur ... = V comme RPA ... = top, premisses variables
# comme MP de scripts/safe_logic.prf), memes buts l = [*] ou l = V, memes preuves $(Q1 (... G) ; A t...)
# reverifiees par faith et, avec --pl, par pl.
# Au lieu de partir du but, la recherche part des faits (clauses sans premisse) et applique les clauses
# aux faits deja connus, passe apres passe (evaluation semi-naive : a chaque passe, une premisse au moins
# utilise un fait trouve a la passe precedente), jusqu'a trouver le but ou jusqu'a ce qu'aucun fait
# nouveau n'apparaisse (saturation). Chaque fait garde sa premiere preuve : comme les faits de la passe n
# demandent n passes, cette preuve a le moins de passes.
# Une clause P1 (... (Pk C)) peut se lire avec plusieurs decompositions (k premisses, conclusion C) ; en
# chainage arriere, le but choisit. Ici, les decompositions utilisees sont celles dont la conclusion a
# une signature (symbole de tete, nombre d'arguments) pertinente : celle du but, puis celles des
# premisses des decompositions utilisees (point fixe) ; une conclusion variable (MP de safe_logic.prf)
# est toujours utilisee. Le calcul reste ascendant ; seul l'ensemble des regles depend du but.
# Sans symbole de fonction (Datalog), la saturation termine toujours et "no proof (saturation complete
# ...)" est un non definitif. Sinon, utiliser --term-depth N (faits plus profonds que N ecartes ; point 7 :
# N est porte a la profondeur du but, comme en chainage arriere, pour que le but et ses reponses ne soient
# jamais coupes ; un fait general n'est jamais moins profond que ses instances : l'ecarter ne fait rien
# perdre de plus) et
# --exclude S1,S2,... (faits contenant ces symboles ecartes) ; --max N limite le nombre de faits.
# Jointures : les faits sont indexes par signature de tete et, pour chaque position d'argument, par la
# forme de l'argument (genre de la tete, symbole, nombre d'arguments ; un argument variable convient a
# toutes les formes) ; une premisse consulte sa position la plus selective, les faits restant dans
# l'ordre ou ils ont ete trouves (memes preuves). La premisse de la passe precedente vient d'abord,
# puis celle qui a le moins de faits candidats (clauses a premisse variable : dans chaque classe de
# priorite). Une jointure est coupee des que la conclusion serait ecartee (--term-depth, --exclude),
# teste sans construire le terme resolu ; un fait clos est filtre sans test d'occurrence.
# Faits clos (point 3) : l'arbre de preuve d'un fait clos n'a pas de variable et il est deja canonique ;
# il est repris tel quel dans les arbres des faits qui en sont deduits (sinon chaque fait nouveau
# reparcourrait toutes ses sous-preuves : un cout quadratique sur une chaine de faits), et il n'est pas
# renomme. Une premisse qui doit venir de la passe precedente parcourt directement les faits de cette
# passe quand ils sont moins nombreux que les candidats de l'index. Avec --magic, les contraintes
# semi-naives sont attachees aux premisses, et non a l'ordre d'evaluation (qui change avec le nombre de
# candidats).
# --magic : saturation guidee par le but (magic sets, sous la forme generale des "magic templates"). On
# sature en meme temps que les faits des demandes (buts avec variables, la premiere etant le but) : une
# clause n'est appliquee qu'a une demande dont sa conclusion s'unifie (toutes les decompositions,
# choisies par la demande comme en chainage arriere) ; chaque premisse atteinte pendant la jointure,
# instanciee par les liaisons deja faites, devient une demande (generalisee si elle depasse
# --term-depth) ; le fait produit est la demande instanciee. Ordre des jointures : d'abord une premisse
# deja demandee (une premisse pas encore demandee le sera plus tard, avec plus de liaisons), celle qui a
# le moins de faits candidats. Memes reponses, et "saturation complete" reste un
# non definitif ; --max compte faits + demandes. Sans --term-depth, les demandes peuvent croitre sans fin
# (axioms_fonction_infinie.prf), comme les appels en chainage arriere. Pour un but dont tous les arguments sont
# des variables (thm ?x), --magic est inutile et beaucoup plus lent.
# --shortest (point 5) : chaque preuve donnee est l'une des plus courtes (le moins d'axiomes, puis le
# moins profonde), comme avec backward_chaining.py --shortest (la preuve qui a le moins de passes peut
# utiliser plus d'axiomes). La taille et la profondeur de la preuve de chaque fait sont gardees ; quand
# un fait connu est deduit de nouveau avec une preuve plus courte, sa preuve est remplacee et le fait est
# traite comme nouveau a la passe suivante, pour que les faits qui en sont deduits soient reconstruits
# (les tailles ne font que diminuer : cela termine). Le but n'arrete pas la recherche (point fixe
# complet). Aussi avec --magic. "shortest proof" seulement si aucun fait n'est ecarte et si la limite
# n'est pas atteinte.
# --why (point 6) : en l'absence de preuve, explication a partir des faits calcules, comme avec
# backward_chaining.py --why : pour chaque axiome dont la conclusion s'unifie avec le but, les premisses
# sans fait (sous-buts en echec), expliquees a leur tour ; si toutes les premisses ont des faits, la
# raison pour laquelle la conclusion manque (plus profonde que --term-depth, symbole exclu, limite) ; un
# sous-but plus profond que --term-depth ou avec un symbole exclu n'est pas explique plus loin. Puis les
# sous-buts qu'aucun axiome ne conclut, et les signatures pertinentes sans aucun fait. 200 lignes au
# plus ; les combinaisons de faits sont enumerees jusqu'a 20000 unifications par axiome (au-dela :
# "maybe others").
# --dump SORTIE.prf (point 9) : saturation complete (pas d'arret au but), puis le script d'entree suivi
# de tous les faits calcules, dans l'ordre de decouverte, comme lemmes & factN (...) : un fait clos
# prouve C = [*] (ou C = V) et sa preuve nomme les faits deja ecrits ; un fait avec variables est
# abstrait comme un axiome, & factN (^v0 ^v1 (...)), factN t0 t1 prouvant une instance. Chaque fait
# verifie par faith et, avec --pl, le fichier ecrit relu par pl (avec une verification de chaque fait).
# Une bibliotheque de lemmes.
#
# Utilisation (depuis python/) :
#   python3 forward_chaining.py FICHIER.prf "l" ["r"] [--pl CHEMIN_DE_PL] [--trace] [--max N] [--share]
#                               [--term-depth N] [--exclude S1,S2,...] [--write SORTIE.prf] [--magic] [--shortest] [--why]
#                               [--dump FAITS.prf]
#   exemple : python3 forward_chaining.py axioms_famille.prf "grandparent allan charles"
#   exemple : python3 forward_chaining.py axioms_famille.prf "ancestor allan ?x"
#   exemple : python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5
#   exemple : python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3
#   exemple : python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --magic
# Depuis Python : recherche_preuve(fichier, l, r, opts) fait ce que fait la ligne de commande (meme sortie)
# et renvoie un bc.Resultat (code, etat 'proof'/'no'/'not_found'/'not_handled'/'check_failed', info,
# preuves, lemmes, ignores : axiomes non utilises par la methode), pour enchainer les programmes de recherche.
import sys, os
import faith
import backward_chaining as bc
from backward_chaining import (IDENT, parse, nf, show, unifie, resout, renomme, canonique, sans_variables,
                               map_arbre, epine, deballe, emballe, prof_but, contient, priorite, marche)
from heapq import merge

PROGRAMME = 'forward_chaining.py'

# ---------------------------------------------------------------- regles
def tete(t):
    """Signature d'un terme : (symbole de tete, nombre d'arguments), ou None (tete variable)."""
    h, args = epine(deballe(t)[0])
    return (h[1], len(args)) if h[0] == 's' else None

def decompositions(clause):
    """Les decompositions (premisses, C) possibles de la clause (une seule pour une clause gardee)."""
    k = clause[3] if len(clause) > 3 else None
    return [(ps, c) for ps, c in bc.queues(clause[2]) if k is None or len(ps) == k]

def regles(clauses, but):
    """Les regles (nom, n, premisses, C, valeur) utilisees pour le but : les decompositions dont la
    conclusion a une signature pertinente. Sont pertinentes la signature du but, puis celles des
    premisses des decompositions pertinentes (point fixe) ; une conclusion variable l'est toujours,
    une premisse variable n'ajoute rien. Sans cela, en chainage avant, plus x y z (plus (s x) y (s z))
    pourrait se lire avec les premisses plus x y z, plus (s x) y et la conclusion s z."""
    tout = tete(but) is None              # but de tete variable : tout est pertinent
    pertinentes = {tete(but)}
    choisies, change = set(), True
    while change:
        change = False
        for i, clause in enumerate(clauses):
            for j, (ps, c) in enumerate(decompositions(clause)):
                if (i, j) in choisies or not (tout or c[0] == '?' or tete(c) in pertinentes):
                    continue
                choisies.add((i, j)); change = True
                pertinentes |= {tete(p) for p in ps if tete(p) is not None}
    res = []
    for i, clause in enumerate(clauses):
        for j, (ps, c) in enumerate(decompositions(clause)):
            if (i, j) in choisies:
                res.append((clause[0], clause[1], ps, c, bc.VALEURS.get(clause[0], IDENT)))
    return res

# ---------------------------------------------------------------- index des faits, tests sans resoudre
def forme(t):
    """Forme d'un argument pour l'index : (genre de la tete, symbole ou indice, nombre d'arguments), ou
    None pour une variable logique (elle s'unifie avec tout). Deux termes de formes differentes ne
    s'unifient pas."""
    h, args = epine(t)
    if h[0] == '?':
        return None
    return (h[0], h[1] if h[0] in ('s', 'v') else None, len(args))

def forme_s(t, s):
    """forme(resout(t, s)) sans construire le terme resolu."""
    t = marche(t, s)
    n = 0
    while t[0] == 'a':
        n += 1; t = marche(t[1], s)
    if t[0] == '?':
        return None
    return (t[0], t[1] if t[0] in ('s', 'v') else None, n)

def arguments_s(c, s):
    """Les arguments de resout(c, s) (non resolus) et sa tete, sans construire le terme resolu."""
    args = []
    c = marche(c, s)
    while c[0] == 'a':
        args.append(c[2]); c = marche(c[1], s)
    return c, args[::-1]

def trop_profond(t, s, d):
    """prof_terme(resout(t, s)) > d, sans construire le terme resolu et en s'arretant des que c'est vrai."""
    if d <= 0:
        return True
    t = marche(t, s)
    while t[0] == 'a':
        if trop_profond(t[2], s, d - 1):
            return True
        t = marche(t[1], s)
    return t[0] == 'l' and trop_profond(t[1], s, d - 1)

def but_trop_profond(g, s, d):
    """prof_but(resout(g, s)) > d (le symbole de tete ne compte pas)."""
    _, args = arguments_s(deballe(g)[0], s)
    return any(trop_profond(a, s, d) for a in args)

def contient_s(t, s, symboles_):
    """contient(resout(t, s), symboles_) sans construire le terme resolu."""
    t = marche(t, s)
    if t[0] == 's':
        return t[1] in symboles_
    if t[0] in ('v', '?'):
        return False
    return any(contient_s(u, s, symboles_) for u in t[1:])

def filtre(p, f, s):
    """unifie(p, f, s) quand f est clos (sans variable logique) : pas de test d'occurrence, une
    variable de p liee a un sous-terme de f ne peut pas y apparaitre."""
    p = marche(p, s)
    if p[0] == '?':
        s2 = dict(s); s2[p[1]] = f; return s2
    if p == f:
        return s
    if p[0] != f[0] or p[0] in ('v', 's'):
        return None
    for u, v in zip(p[1:], f[1:]):
        s = filtre(u, v, s)
        if s is None:
            return None
    return s

def resout_canon(t, s, noms):
    """canonique(resout(t, s), noms) en un seul parcours (meme numerotation : ordre d'apparition des
    variables dans le terme resolu)."""
    t = marche(t, s)
    if t[0] == '?':
        return ('?', noms.setdefault(t[1], len(noms)))
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(resout_canon(u, s, noms) for u in t[1:])

def mesure_res(ms):
    """Mesure (taille, profondeur) d'une preuve dont les sous-preuves ont les mesures ms : taille = nombre
    d'utilisations d'axiomes (comme taille de backward_chaining.py), puis profondeur."""
    return (1 + sum(m[0] for m in ms), 1 + max([m[1] for m in ms] or [0]))

def construit(nom, args, preuves, c, f):
    """L'arbre (nom, args, sous-preuves, c) avec f appliquee a ses termes, comme map_arbre ; preuves est
    une liste de (arbre, clos) : l'arbre d'un fait clos n'a pas de variable et il est deja canonique, f ne
    le change pas, il est repris tel quel (sans ce raccourci, chaque fait deduit reparcourrait toutes
    ses sous-preuves : un cout quadratique sur une chaine de faits). L'ordre de parcours (arguments,
    sous-preuves, puis c) est celui de map_arbre : la numerotation canonique des variables est la meme."""
    return (nom, [f(a) for a in args], [p if clos else map_arbre(f, p) for p, clos in preuves], f(c))

class Fini(Exception):
    """Le but est trouve (recherche d'un but sans variable)."""

# ---------------------------------------------------------------- saturation
def nb_variables(t):
    """1 + le plus grand numero de variable logique de t (0 s'il n'y en a pas)."""
    if t[0] == '?':
        return t[1] + 1
    if t[0] in ('v', 's'):
        return 0
    return max([nb_variables(u) for u in t[1:]] or [0])

class Saturation:
    def __init__(self, clauses, but, max_faits=100000, trace=False, prof_termes=None, exclus=frozenset(),
                 court=False):
        self.regles = regles(clauses, but)    # (nom, n, premisses, C, valeur de la clause)
        self.clauses = clauses
        self.court = court                # --shortest : garder pour chaque fait sa preuve la plus courte
        self.complet = False              # --dump : saturation complete, pas d'arret au but
        self.mesures = {}                 # fait -> (taille, profondeur) de sa preuve
        self.ameliores = []               # faits anciens dont la preuve a ete raccourcie pendant la passe
        self.max_faits = max_faits
        self.trace = trace
        # --term-depth (point 7) : comme en chainage arriere, le but et ses reponses ne sont jamais
        # coupes (la limite est portee a la profondeur du but) ; la profondeur d'un fait general ne
        # depasse celle d'aucune de ses instances, donc ecarter un fait general n'ecarte que des
        # instances elles-memes trop profondes
        self.prof_termes = prof_termes if prof_termes is None else max(prof_termes, prof_but(but))
        self.exclus = exclus
        self.faits = {}                   # fait canonique (C ou ('eq', C, V)) -> (arbre canonique, nb de variables)
        self.ordre = []                   # faits dans l'ordre ou ils ont ete trouves
        self.par_tete = {}                # tete de C -> faits
        self.numero = {}                  # fait -> rang de decouverte
        self.par_arg = {}                 # (tete de C, i, forme de l'argument i) -> [(rang, fait)]
        self.arg_var = {}                 # (tete de C, i) -> [(rang, fait)] : argument i variable
        self.generiques = []              # faits dont C a une variable en tete
        self.anciens = set()              # faits connus avant la passe precedente
        self.delta = set()                # faits trouves a la passe precedente
        self.delta_ordre = []             # les memes, dans l'ordre ou ils ont ete trouves
        self.tetes = {}                   # fait -> tete de C (signature), ou None
        self.ecartes = 0
        self.limite_atteinte = False
        self.compteur = nb_variables(but)  # variables fraiches : apres celles du but (?0, ?1, ...)
        self.but = None                   # recherche d'un but sans variable : arret des qu'il est trouve
        self.trouve = None
        self.passes = 0

    def frais(self, n):
        base = self.compteur; self.compteur += n; return base

    def selection(self, p, s):
        """Pour la premisse p (sous s) : None (tous les faits), ou (k, None) (tous les faits de tete k),
        ou (k, (i, forme)) : l'argument i dont la forme selectionne le moins de faits."""
        h, args = arguments_s(deballe(p)[0], s)
        if h[0] != 's':
            return None
        k = (h[1], len(args))
        meilleur, taille = None, len(self.par_tete.get(k, ()))
        for i, a in enumerate(args):
            f = forme_s(a, s)
            if f is None:
                continue
            n = len(self.par_arg.get((k, i, f), ())) + len(self.arg_var.get((k, i), ()))
            if n < taille:
                meilleur, taille = (i, f), n
        return k, meilleur, taille

    def nb_candidats(self, p, s):
        sel = self.selection(p, s)
        return len(self.ordre) if sel is None else sel[2] + len(self.generiques)

    def candidats(self, p, s={}):
        """Faits dont C peut s'unifier avec la premisse p (sous s), dans l'ordre de decouverte : ceux
        de meme tete dont l'argument le plus selectif a la meme forme (ou est une variable), puis ceux
        de tete variable ; tous si la tete de p est une variable."""
        sel = self.selection(p, s)
        if sel is None:
            return self.ordre
        k, meilleur, _ = sel
        if meilleur is None:
            return self.par_tete.get(k, []) + self.generiques
        i, f = meilleur
        l1, l2 = self.par_arg.get((k, i, f), []), self.arg_var.get((k, i), [])
        if not l2:
            return [x for _, x in l1] + self.generiques
        if not l1:
            return [x for _, x in l2] + self.generiques
        return [x for _, x in merge(l1, l2)] + self.generiques

    def candidats_p(self, p, s, contrainte):
        """Les faits candidats pour la premisse p (sous s). Pour une premisse qui doit venir de la passe
        precedente, si ces faits sont moins nombreux que les candidats de l'index, on les parcourt
        directement (la fin de self.ordre) : meme suite de faits que les candidats de l'index filtres
        par delta (ceux de meme tete dans l'ordre de decouverte, puis ceux de tete variable), les faits
        de forme differente etant rejetes par l'unification."""
        if contrainte == 'delta' and len(self.delta_ordre) < self.nb_candidats(p, s):
            h, args = arguments_s(deballe(p)[0], s)
            if h[0] != 's':
                return self.delta_ordre
            k = (h[1], len(args))
            return ([f for f in self.delta_ordre if self.tetes[f] == k] +
                    [f for f in self.delta_ordre if self.tetes[f] is None])
        return self.candidats(p, s)

    def admis(self, fait):
        """Le fait est-il nouveau et garde (--term-depth, --exclude, --max) ?"""
        if fait in self.faits:
            return False
        if self.prof_termes is not None and prof_but(fait) > self.prof_termes:
            self.ecartes += 1; return False
        if self.exclus and contient(fait, self.exclus):
            self.ecartes += 1; return False
        if len(self.faits) >= self.max_faits:
            self.limite_atteinte = True; return False
        return True

    def ecarte(self, g, s):
        """resout(g, s) serait-il ecarte (--term-depth, --exclude) ? Teste sans le construire."""
        if self.prof_termes is not None and but_trop_profond(g, s, self.prof_termes):
            self.ecartes += 1; return True
        if self.exclus and contient_s(g, s, self.exclus):
            self.ecartes += 1; return True
        return False

    def ajoute(self, fait, arbre, nv, m):
        self.faits[fait] = (arbre, nv)
        self.mesures[fait] = m
        self.numero[fait] = len(self.ordre)
        self.ordre.append(fait)
        k = tete(fait)
        self.tetes[fait] = k
        (self.generiques if k is None else self.par_tete.setdefault(k, [])).append(fait)
        if k is not None:
            rang = len(self.ordre)
            for i, a in enumerate(epine(deballe(fait)[0])[1]):
                f = forme(a)
                (self.arg_var.setdefault((k, i), []) if f is None
                 else self.par_arg.setdefault((k, i, f), [])).append((rang, fait))
        self.nouveaux.add(fait)
        if self.trace:
            print('fact: ' + show(sans_variables(fait, None)))
        if self.but is not None and not self.court and not self.complet:
            s = unifie(self.but, renomme(fait, self.frais(nv)) if nv else fait, {})
            if s is not None:
                self.trouve = (fait, s)
                raise Fini

    def utilise(self, fait):
        """Le fait (C, valeur) et son arbre, avec des variables fraiches."""
        arbre, nv = self.faits[fait]
        if nv == 0:
            return fait, arbre
        base = self.frais(nv)
        return renomme(fait, base), map_arbre(lambda t: renomme(t, base), arbre)

    def joint(self, premisses, s, restants, contraintes, choix, garde, res, concl=None):
        """Generateur de s : chaque premisse i de restants est unifiee avec un fait (anciens si
        contraintes[i] == 'old', delta si 'delta', tous sinon) ; res[i] = (arbre, valeur, fait clos,
        mesure de sa preuve).
        Elagage : des que la conclusion concl serait ecartee (--term-depth, --exclude), on coupe ; les
        valeurs Wi qui l'entourent ne font que l'approfondir."""
        if concl is not None and len(restants) < len(premisses) and self.ecarte(concl, s):
            return
        if not restants:
            yield s
            return
        if choix:      # ordre superieur : d'abord les premisses sans variable, gardes en dernier
            i = min(restants, key=lambda j: (contraintes[j] != 'delta', priorite(resout(premisses[j], s)),
                                             self.nb_candidats(premisses[j], s), j))
        elif contraintes[restants[0]] == 'delta' or len(restants) == 1:
            i = restants[0]
        else:          # la premisse qui a le moins de faits candidats
            i = min(restants, key=lambda j: (self.nb_candidats(premisses[j], s), j))
        reste = [j for j in restants if j != i]
        p = premisses[i]                  # non resolue : candidats, filtre et unifie suivent s
        for fait in self.candidats_p(p, s, contraintes[i]):
            if contraintes[i] == 'delta' and fait not in self.delta:
                continue
            if contraintes[i] == 'old' and fait not in self.anciens:
                continue
            c, v = deballe(fait)
            if garde and v != IDENT:
                continue                  # clause gardee : premisses de valeur [*] seulement
            f2, a2 = self.utilise(fait)
            c2, v2 = deballe(f2)
            s1 = filtre(p, c2, s) if self.faits[fait][1] == 0 else unifie(p, c2, s)
            if s1 is None:
                continue
            res[i] = (a2, v2, self.faits[fait][1] == 0, self.mesures[fait])
            yield from self.joint(premisses, s1, reste, contraintes, choix, garde, res, concl)

    def applique(self, regle, premiere):
        nom, n, premisses, c, valeur = regle
        k = len(premisses)
        if k == 0:
            if premiere:
                self.conclut(regle, self.frais(n), {}, [])
            return
        choix = any(p[0] == '?' for p in premisses)
        garde = nom in bc.GARDEES
        base = self.frais(n)      # un renommage pour toutes les jointures (chacune part de s = {})
        ps = [renomme(p, base) for p in premisses]
        concl = renomme(c, base) if self.prof_termes is not None or self.exclus else None
        for d in range(k):        # semi-naive : la premisse d vient de la passe precedente
            contraintes = ['old'] * d + ['delta'] + ['all'] * (k - d - 1)
            res = [None] * k
            ordre = [d] + [j for j in range(k) if j != d]
            for s in self.joint(ps, {}, ordre, contraintes, choix, garde, res, concl):
                self.conclut(regle, base, s, list(res))
                if self.limite_atteinte:
                    return

    def conclut(self, regle, base, s, res):
        """Ajoute la conclusion W1 (... (Wk C)) = V de la regle (Wi : valeurs des premisses)."""
        nom, n, premisses, c, valeur = regle
        g = renomme(c, base)
        for _, w, _, _ in reversed(res):
            if w != IDENT:
                g = ('a', w, g)
        g = emballe(g, valeur)
        if self.ecarte(g, s):
            return                        # teste sans construire le fait
        noms = {}
        fait = resout_canon(g, s, noms)
        m = mesure_res([r[3] for r in res])
        if self.court and fait in self.faits:
            if m < self.mesures[fait]:    # --shortest : preuve plus courte d'un fait connu
                arbre = construit(nom, [('?', base + i) for i in range(n)], [(r[0], r[2]) for r in res],
                                  renomme(c, base), lambda t: resout_canon(t, s, noms))
                self.raccourcit(fait, arbre, len(noms), m)
            return
        if not self.admis(fait):
            return                        # fait deja connu ou ecarte : inutile de construire sa preuve
        arbre = construit(nom, [('?', base + i) for i in range(n)], [(r[0], r[2]) for r in res],
                          renomme(c, base), lambda t: resout_canon(t, s, noms))
        self.ajoute(fait, arbre, len(noms), m)

    def raccourcit(self, fait, arbre, nv, m):
        """--shortest : remplace la preuve du fait par une plus courte. Le fait est traite comme nouveau a
        la passe suivante : les faits deduits de lui sont reconstruits et gardent la nouvelle preuve si elle
        est plus courte (les mesures ne font que diminuer : cela termine)."""
        self.faits[fait] = (arbre, nv)
        self.mesures[fait] = m
        if fait not in self.nouveaux:
            self.nouveaux.add(fait)
            self.ameliores.append(fait)
        if self.trace:
            print('shorter proof: ' + show(sans_variables(fait, None)))

    def sature(self):
        """Passes jusqu'a la saturation (ou au but, ou a la limite) ; renvoie True si saturation."""
        while True:
            self.passes += 1
            self.nouveaux = set()
            debut = len(self.ordre)
            for regle in self.regles:
                self.applique(regle, self.passes == 1)
                if self.limite_atteinte:
                    return False
            self.anciens |= self.delta
            self.delta = self.nouveaux
            self.delta_ordre = self.delta_suivant(debut)
            if not self.nouveaux:
                return True

    def delta_suivant(self, debut):
        """Les faits de la passe, dans l'ordre de decouverte : ceux dont la preuve a ete raccourcie
        (--shortest), puis les nouveaux."""
        res = sorted(self.ameliores, key=self.numero.get) + self.ordre[debut:]
        self.ameliores = []
        return res

    def message(self, complet):
        info = '%d facts, %d passes' % (len(self.faits), self.passes)
        if hasattr(self, 'demandes'):
            info = '%d facts, %d demands, %d passes' % (len(self.faits), len(self.demandes), self.passes)
        if self.limite_atteinte:
            return 'limit of %d facts%s reached; %s' % (self.max_faits, ' + demands' if hasattr(self, 'demandes') else '', info)
        if self.ecartes:
            raisons = []
            if self.prof_termes is not None:
                raisons.append('with terms deeper than %d' % self.prof_termes)
            if self.exclus:
                raisons.append('with an excluded symbol (%s)' % ', '.join(sorted(self.exclus)))
            return 'facts %s discarded; %s' % (' or '.join(raisons), info)
        return 'saturation complete: ' + info

    def cherche(self, but):
        """But sans variable : renvoie (arbre, nb de passes) ou (None, message)."""
        self.but = but
        self.but_initial = but
        if self.court:
            return self.cherche_court(but)
        if self.complet:          # --dump : saturation complete, puis la premiere preuve trouvee
            arbre, info = self.cherche_court(but)
            return (arbre, self.passes) if arbre is not None else (None, info)
        try:
            self.sature()
        except Fini:
            fait, s = self.trouve
            arbre, nv = self.faits[fait]
            base = self.compteur - nv    # les variables fraiches donnees au fait dans ajoute
            if nv:                       # un fait clos a un arbre clos : rien a resoudre
                arbre = map_arbre(lambda t: resout(renomme(t, base), s), arbre)
            return arbre, self.passes
        except RecursionError:
            return None, 'no proof found (terms nested too deeply)'
        complet = not self.limite_atteinte and not self.ecartes
        return None, ('no proof (%s)' if complet else 'no proof found (%s)') % self.message(complet)

    def cherche_court(self, but):
        """--shortest, but sans variable : saturation complete, puis la preuve la plus courte parmi les
        faits qui s'unifient avec le but. Renvoie (arbre, (nb de passes, complet)) ou (None, message)."""
        try:
            sature = self.sature()
        except RecursionError:
            return None, 'no proof found (terms nested too deeply)'
        meilleur = None
        for fait in self.ordre:
            arbre, nv = self.faits[fait]
            base = self.frais(nv)
            s = unifie(but, renomme(fait, base), {})
            if s is not None and (meilleur is None or (self.court and self.mesures[fait] < meilleur[0])):
                meilleur = (self.mesures[fait], fait, arbre, nv, base, s)
        complet = sature and not self.ecartes
        if meilleur is None:
            return None, ('no proof (%s)' if complet else 'no proof found (%s)') % self.message(complet)
        _, fait, arbre, nv, base, s = meilleur
        if nv:
            arbre = map_arbre(lambda t: resout(renomme(t, base), s), arbre)
        return arbre, (complet, self.message(complet))

    def toutes(self, but):
        """But avec variables : (liste de (reponse, arbre, nb de variables), complet, message),
        comme Tabulation.toutes de backward_chaining.py."""
        self.but_initial = but
        try:
            sature = self.sature()
        except RecursionError:
            return [], False, 'terms nested too deeply'
        reps, vues = [], {}               # vues : reponse -> (rang dans reps, mesure)
        for fait in self.ordre:
            arbre, nv = self.faits[fait]
            base = self.frais(nv)
            s = unifie(but, renomme(fait, base), {})
            if s is None:
                continue
            noms = {}
            rep = canonique(resout(but, s), noms)
            if rep in vues and not (self.court and self.mesures[fait] < vues[rep][1]):
                continue                  # --shortest : un autre fait peut donner une preuve plus courte
            if nv:                        # un fait clos a un arbre clos : rien a resoudre
                arbre = map_arbre(lambda t: canonique(resout(renomme(t, base), s), noms), arbre)
            if rep in vues:
                reps[vues[rep][0]] = (rep, arbre, len(noms))
                vues[rep] = (vues[rep][0], self.mesures[fait])
            else:
                vues[rep] = (len(reps), self.mesures[fait])
                reps.append((rep, arbre, len(noms)))
        complet = sature and not self.ecartes
        return reps, complet, self.message(complet)

    # ------------------------------------------------------------ explication d'un "non" (--why)
    def faits_de(self, g, s={}, compte=None):
        """Les substitutions qui unifient le but g (sous s) avec un fait calcule ; compte[0] : nombre
        d'unifications essayees."""
        res = []
        for fait in self.candidats(g, s):
            if compte is not None:
                compte[0] += 1
            nv = self.faits[fait][1]
            s1 = unifie(g, renomme(fait, self.frais(nv)) if nv else fait, s)
            if s1 is not None:
                res.append(s1)
        return res

    def explique(self, but, max_lignes=200, max_essais=20000, max_total=500000):
        """Affiche pourquoi but n'a pas de preuve, a partir des faits calcules, comme --why de
        backward_chaining.py : pour chaque axiome dont la conclusion s'unifie avec le but, les premisses
        sans fait (sous-buts en echec), expliquees a leur tour ; si toutes les premisses ont des faits, la
        raison pour laquelle la conclusion manque (ecartee par --term-depth ou --exclude, limite). Chaque
        sous-but n'est explique qu'une fois. Puis les sous-buts qu'aucun axiome ne conclut, et les
        signatures pertinentes qui n'ont aucun fait. Les combinaisons de faits sont enumerees au plus
        max_essais unifications par axiome (au-dela, les premisses en echec deja trouvees sont donnees
        comme partielles), max_total en tout."""
        index = getattr(self, 'index', None) or bc.Index(self.clauses)
        vus, feuilles = set(), []
        compte = {'lignes': 0}
        essais = [0]                      # unifications pour l'axiome courant
        total = [0]
        class Assez(Exception):
            pass
        class Coupe(Exception):
            pass
        def ecrit(ligne):
            if compte['lignes'] >= max_lignes:
                raise Assez('after %d lines' % max_lignes)
            compte['lignes'] += 1
            print(ligne)
        def affiche(t):
            return show(sans_variables(bc.nomme_libres(canonique(t, {})), None))
        def echecs(premisses, s, res, ok, choix):
            """Ajoute a res les premisses sans fait rencontrees en resolvant premisses sous s (dans
            l'ordre du chainage arriere), et a ok les substitutions ou toutes ont un fait."""
            if not premisses:
                ok.append(s); return
            if essais[0] > max_essais:
                raise Coupe
            i = min(range(len(premisses)), key=lambda j: priorite(resout(premisses[j], s))) if choix else 0
            g = resout(premisses[i], s)
            reste = premisses[:i] + premisses[i + 1:]
            ss = self.faits_de(g, compte=essais)
            if not ss:
                if all(g != h for h in res):
                    res.append(g)
                return
            for s1 in ss:
                s2 = unifie(g, resout(g, s1), s)
                if s2 is not None:
                    echecs(reste, s2, res, ok, choix)
        def raison(inst):
            if self.prof_termes is not None and prof_but(inst) > self.prof_termes:
                return 'fact deeper than %d discarded' % self.prof_termes
            if self.exclus and contient(inst, self.exclus):
                return 'fact with an excluded symbol discarded'
            if self.limite_atteinte:
                return 'fact not deduced (limit reached)'
            return 'fact not deduced'
        def explique(g, marge):
            k = canonique(g, {})
            if k in vus:
                ecrit(marge + affiche(g) + ' (see above)'); return
            vus.add(k)
            if self.faits_de(g):
                ecrit(marge + affiche(g) + ': has facts'); return
            if self.prof_termes is not None and prof_but(g) > self.prof_termes:
                ecrit(marge + affiche(g) + ': deeper than %d, no such fact is kept (--term-depth)' % self.prof_termes); return
            if self.exclus and contient(g, self.exclus):
                ecrit(marge + affiche(g) + ': contains an excluded symbol, no such fact is kept (--exclude)'); return
            lignes = []
            for e in index.candidats(g):
                nom, n = e[1], e[2]
                base = self.frais(n)
                for s1, premisses, _ in bc.essais(e, g, base, {}):
                    res, ok, coupe = [], [], False
                    essais[0] = 0
                    try:
                        echecs(premisses, s1, res, ok, any(p[0] == '?' for p in e[3]))
                    except Coupe:
                        coupe = True
                    total[0] += essais[0]
                    if total[0] > max_total:
                        raise Assez('after %d unifications with facts' % max_total)
                    lignes.append((nom, res, ok, coupe))
            if not lignes:
                feuilles.append(affiche(g))
                ecrit(marge + affiche(g) + ': no axiom concludes it'); return
            ecrit(marge + affiche(g) + ':')
            for nom, res, ok, coupe in lignes:
                if ok:            # toutes les premisses ont des faits : la conclusion a ete ecartee
                    inst = resout(g, ok[0])
                    ecrit(marge + '  by %s: premises proved, %s: %s' % (nom, raison(inst), affiche(inst)))
                    continue
                if coupe and not res:
                    ecrit(marge + '  by %s: too many combinations of facts, not explained' % nom)
                    continue
                ecrit(marge + '  by %s: needs %s%s' % (nom, ', '.join(affiche(h) for h in res),
                                                     ' (and maybe others: too many combinations of facts)' if coupe else ''))
                for h in res:
                    explique(h, marge + '    ')
        print('why:')
        try:
            explique(but, '  ')
        except RecursionError:
            print('(explanation stopped: sub-goals nested too deeply)')
        except Assez as x:
            print('(explanation stopped %s)' % x)
        print('failed sub-goals that no axiom concludes (%d): %s' % (len(feuilles), ', '.join(feuilles) or 'none'))
        # signatures du but et des conclusions des regles utilisees (les premisses qu'aucun axiome ne
        # conclut sont deja dans les feuilles) ; avec --magic, seuls les faits demandes sont calcules
        sigs = {tete(but)} | {tete(r[3]) for r in self.regles}
        vides = sorted('%s/%d' % k for k in sigs if k is not None and not self.par_tete.get(k))
        print('relevant signatures without any fact (%d): %s%s' % (len(vides), ', '.join(vides) or 'none',
              ' (--magic: only the facts that answer a demand are computed)' if vides and hasattr(self, 'demandes') else ''))

# ---------------------------------------------------------------- magic sets (--magic)
class Magique(Saturation):
    """Saturation guidee par le but (magic sets, sous la forme generale des "magic templates") : on
    sature en meme temps des DEMANDES (buts avec variables, la premiere etant le but). Une clause n'est
    appliquee qu'a une demande dont sa conclusion s'unifie (toutes les decompositions, choisies par la
    demande comme en chainage arriere) ; quand la jointure atteint une premisse, celle-ci, instanciee
    par les liaisons deja faites, devient une demande ; la conclusion produite est la demande instanciee.
    Le calcul reste ascendant et semi-naif : a chaque passe, la demande ou un fait au moins est nouveau
    (de la passe precedente). Avec --term-depth, une demande trop profonde est generalisee."""
    def __init__(self, clauses, but, *args):
        Saturation.__init__(self, clauses, but, *args)
        self.index = bc.Index(clauses)
        self.demandes = {}                # demande canonique -> nb de variables
        self.demandes_ordre = []
        self.delta_dem = set()
        self.nouv_dem = set()

    def cle(self, g):
        """La demande canonique pour le but g (generalise s'il depasse --term-depth) et son nombre de
        variables."""
        if self.prof_termes is not None and prof_but(g) > self.prof_termes:
            c, v = deballe(g)             # demande generalisee (aucun fait utile perdu)
            h, args = epine(c)
            g = emballe(bc.recompose(h, [bc.abstrait(a, self.prof_termes, self.frais) for a in args]), v)
        noms = {}
        return canonique(g, noms), noms

    def demande(self, g):
        d, noms = self.cle(g)
        if d in self.demandes:
            return
        if len(self.faits) + len(self.demandes) >= self.max_faits:
            self.limite_atteinte = True; return
        self.demandes[d] = len(noms)
        self.demandes_ordre.append(d)
        self.nouv_dem.add(d)
        if self.trace:
            print('demand: ' + show(sans_variables(d, None)))

    def joint_m(self, premisses, s, restants, contraintes, choix, res, pos, dd):
        """Comme joint, mais chaque premisse atteinte devient une demande ; contraintes est indexe par la
        premisse (et non par le rang d'evaluation pos : l'ordre d'evaluation depend du nombre de faits
        candidats, qui change pendant la passe ; avec des contraintes par rang, une combinaison d'un fait
        ancien et d'un fait nouveau pourrait n'etre acceptee par aucun motif, et etre perdue). Elagage : des que la conclusion (la demande dd
        instanciee) est trop profonde ou contient un symbole exclu, elle serait ecartee : on coupe."""
        if pos:
            if self.prof_termes is not None and but_trop_profond(dd, s, self.prof_termes):
                self.ecartes += 1; return
            if self.exclus and contient_s(dd, s, self.exclus):
                self.ecartes += 1; return
        if not restants:
            yield s
            return
        # d'abord une premisse deja demandee (une premisse pas encore demandee le sera avec plus de
        # liaisons), celle qui a le moins de faits candidats ; ordre superieur : par classe de priorite
        def rang(j):
            p = resout(premisses[j], s)
            return (priorite(p) if choix else 0, self.cle(p)[0] not in self.demandes,
                    self.nb_candidats(p, {}), j)
        i = min(restants, key=rang) if len(restants) > 1 else restants[0]
        reste = [j for j in restants if j != i]
        g = resout(premisses[i], s)
        self.demande(g)
        for fait in self.candidats_p(g, {}, contraintes[i]):
            if contraintes[i] == 'delta' and fait not in self.delta:
                continue
            if contraintes[i] == 'old' and fait not in self.anciens:
                continue
            f2, a2 = self.utilise(fait)
            s1 = filtre(g, f2, s) if self.faits[fait][1] == 0 else unifie(g, f2, s)
            if s1 is None:
                continue
            res[i] = (a2, self.faits[fait][1] == 0, self.mesures[fait])
            yield from self.joint_m(premisses, s1, reste, contraintes, choix, res, pos + 1, dd)

    def sature(self):
        self.nouveaux = set()
        self.demande(self.but_initial)
        while True:
            self.passes += 1
            self.delta_dem, self.nouv_dem = self.nouv_dem, set()
            self.nouveaux = set()
            debut = len(self.ordre)
            # tetes des faits de la passe precedente : une demande ancienne ne reprend une clause que si
            # l'une de ses premisses peut recevoir l'un de ces faits (meme tete, ou tete variable)
            tetes_delta = {self.tetes[f] for f in self.delta_ordre}
            for d in list(self.demandes_ordre):
                nouvelle = d in self.delta_dem
                if not nouvelle and not self.delta:
                    continue              # ni demande ni fait nouveau : rien de nouveau a deduire
                dd = renomme(d, self.frais(self.demandes[d]))
                for e in self.index.candidats(dd):
                    if not nouvelle and None not in tetes_delta and not any(
                            tete(p) is None or tete(p) in tetes_delta for p in e[3]):
                        continue
                    nom, n = e[1], e[2]
                    choix = any(p[0] == '?' for p in e[3])
                    base = self.frais(n)
                    for s1, premisses, c in bc.essais(e, dd, base, {}):
                        k = len(premisses)
                        if nouvelle:
                            motifs = [['all'] * k]
                        else:     # demande ancienne : un fait au moins de la passe precedente
                            motifs = [['old'] * i + ['delta'] + ['all'] * (k - i - 1) for i in range(k)]
                        for contraintes in motifs:
                            res = [None] * k
                            for s2 in self.joint_m(premisses, s1, list(range(k)), contraintes, choix, res, 0, dd):
                                self.conclut_m(nom, n, base, c, dd, s2, list(res))
                            if self.limite_atteinte:
                                return False
            self.anciens |= self.delta
            self.delta = self.nouveaux
            self.delta_ordre = self.delta_suivant(debut)
            if not self.nouveaux and not self.nouv_dem:
                return True

    def conclut_m(self, nom, n, base, c, dd, s, res):
        noms = {}
        fait = resout_canon(dd, s, noms)
        m = mesure_res([r[2] for r in res])
        if self.court and fait in self.faits:
            if m < self.mesures[fait]:
                self.raccourcit(fait, construit(nom, [('?', base + i) for i in range(n)], [r[:2] for r in res],
                                                c, lambda t: resout_canon(t, s, noms)), len(noms), m)
            return
        if not self.admis(fait):
            return
        arbre = construit(nom, [('?', base + i) for i in range(n)], [r[:2] for r in res], c,
                          lambda t: resout_canon(t, s, noms))
        self.ajoute(fait, arbre, len(noms), m)

# ---------------------------------------------------------------- export des faits (--dump)
def ecrit_faits(sat, fichier, sortie, but_txt, pl):
    """--dump SORTIE.prf (point 9) : ecrit le script d'entree suivi de tous les faits calcules, chacun
    defini avec sa preuve comme un lemme & factN (...). Un fait clos C (= V) est une preuve de C = V ; sa
    preuve nomme les faits clos deja ecrits qu'elle utilise. Un fait avec variables est abstrait sur ses
    variables, comme un axiome : & factN (^v0 ^v1 (...)) prouve ^v0 ^v1 C = ^v0 ^v1 V, et factN t0 t1 en est
    une instance. Chaque definition est verifiee par faith et, avec pl, le fichier ecrit est relu par pl
    (sans modifier le fichier : les verifications sont ajoutees a une copie). Renvoie True si tout est
    verifie."""
    import re
    script = bc.lit_script(fichier)
    if not script.endswith('\n'):
        script += '\n'
    mots = set(re.findall(r'[A-Za-z0-9_]+', script))
    pre = 'v'
    while any(re.fullmatch(re.escape(pre) + r'[0-9]+', m) for m in mots):
        pre += 'v'                        # noms des variables abstraites, distincts des symboles du script
    noms, n = {}, 0                       # cle de l'arbre d'un fait clos -> nom
    lignes, controles, ok = [], [], True
    for fait in sat.ordre:
        arbre, _ = sat.faits[fait]
        c, v = deballe(fait)
        nvf = nb_variables(fait)
        n += 1
        while 'fact%d' % n in faith.macros or 'fact%d' % n in mots:
            n += 1
        nom = 'fact%d' % n
        if nvf:                           # variables du fait -> symboles v0, v1, ... (les autres : [*])
            vs = ['%s%d' % (pre, i) for i in range(nvf)]
            def nomme(t, vs=vs):
                if t[0] == '?':
                    return ('s', vs[t[1]]) if t[1] < len(vs) else t
                if t[0] in ('v', 's'):
                    return t
                return (t[0],) + tuple(nomme(u) for u in t[1:])
            arbre_v = map_arbre(nomme, arbre)
            corps = bc.texte_preuve(arbre_v, {}, noms, True)
            l, r = nomme(c), nomme(v)
            texte = ''.join('^%s ' % x for x in vs) + '(%s)' % corps
            # controle par pl : l'instance sur les symboles v0, v1, ... (absents du script, donc
            # quelconques) ; l'enonce sous ^v0 ... serait eta-reduit a tort par pl-v12
            gauche, droite, appel = show(l), show(r), '$(%s)' % ' '.join([nom] + vs)
        else:
            corps = texte = bc.texte_preuve(arbre, {}, noms, True)
            l, r = c, v
            gauche, droite, appel = show(l), show(r), nom
        if '=' in corps or not bc.verifie_faith(corps, l, r):
            print('fact not written (faith check failed): ' + show(sans_variables(fait, None)))
            ok = False
            continue
        faith.macros[nom] = parse(texte)
        # un fait avec variables reutilise plus loin avec les memes noms v0, v1, ... (dans un autre fait
        # avec variables) s'ecrit (factN v0 v1 ...), qui se reduit en son corps
        if nvf:
            noms.setdefault(bc.cle(arbre_v), '(%s)' % ' '.join([nom] + vs))
        else:
            noms[bc.cle(arbre)] = nom
        enonce = show(sans_variables(c, None))
        if v != IDENT:
            enonce += ' = ' + show(sans_variables(v, None))
        lignes.append('# %s\n& %s (%s).\n' % (enonce, nom, texte))
        controles.append(bc.enonce_preuve(gauche, droite, appel))
    texte = (script + '\n# ---- Facts saturated by forward_chaining.py, goal: %s (%d facts) ----\n'
             % (but_txt, len(lignes)) + ''.join(lignes))
    try:
        with open(sortie, 'w') as f:
            f.write(texte)
    except OSError as e:
        print('facts not written: %s' % e); return False
    print('facts written: %s (%d facts)' % (sortie, len(lignes)))
    print('faith check of the facts: ' + ('ok' if ok else 'FAILED'))
    if pl and lignes:
        concls = bc.lance_pl(pl, texte + ''.join(controles))[-2 * len(controles):]
        ok_pl = len(concls) == 2 * len(controles) and all(concls[i] == concls[i + 1]
                                                          for i in range(0, len(concls), 2))
        print('%s check of %s: %s' % (os.path.basename(pl), sortie, 'ok' if ok_pl else 'FAILED'))
        ok = ok and ok_pl
    return ok

# ---------------------------------------------------------------- programme principal
def options_defaut():
    """Options par defaut (les memes que sans option sur la ligne de commande)."""
    return {'pl': None, 'trace': False, 'max': 100000, 'court': False, 'write': None,
            'ecrits': [], 'share': False, 'lemmes': '', 'why': False, 'prof_termes': None,
            'exclus': frozenset(), 'magic': False, 'dump': None,
            'lemma': None, 'library': None, 'generalize': [], 'simp': False}

def main(argv):
    args, opts, i = [], options_defaut(), 0
    while i < len(argv):
        if argv[i] == '--max': opts['max'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--share': opts['share'] = True; i += 1
        elif argv[i] == '--simp': opts['simp'] = True; i += 1
        elif argv[i] == '--term-depth': opts['prof_termes'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--exclude': opts['exclus'] = frozenset(x for x in argv[i + 1].split(',') if x); i += 2
        elif argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--trace': opts['trace'] = True; i += 1
        elif argv[i] == '--magic': opts['magic'] = True; i += 1
        elif argv[i] == '--shortest': opts['court'] = True; i += 1
        elif argv[i] == '--why': opts['why'] = True; i += 1
        elif argv[i] == '--dump': opts['dump'] = argv[i + 1]; i += 2
        elif argv[i] == '--lemma': opts['lemma'] = argv[i + 1]; i += 2
        elif argv[i] == '--library': opts['library'] = argv[i + 1]; i += 2
        elif argv[i] == '--generalize': opts['generalize'] = [x for x in argv[i + 1].split(',') if x]; i += 2
        elif argv[i].startswith('--'):
            print('unknown option: %s (--id is a backward_chaining.py option)' % argv[i]); return 2
        else: args.append(argv[i]); i += 1
    if len(args) < 2:
        print('usage: python3 forward_chaining.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--simp] [--trace] [--max N] [--share] [--term-depth N] [--exclude S1,S2,...] [--write OUT.prf] [--magic] [--shortest] [--why] [--dump FACTS.prf] [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]'); return 2
    return recherche_preuve(args[0], args[1], args[2] if len(args) > 2 else '[*]', opts).code

def recherche_preuve(fichier, l_txt, r_txt='[*]', opts=None):
    """Cherche une preuve de l = r (ou les reponses d'un but a variables) par chainage avant, affiche comme
    le programme et renvoie un bc.Resultat. opts : options (celles qui manquent : par defaut)."""
    o = options_defaut()
    o.update(opts or {})
    opts, res = o, bc.Resultat()
    if opts['write'] and os.path.exists(opts['write']) and os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return res.fin(2)
    if opts['dump'] and os.path.exists(opts['dump']) and os.path.samefile(opts['dump'], fichier):
        print('--dump: the output file must differ from the input script'); return res.fin(2)
    erreur = bc.prepare_bibliotheque(fichier, opts, l_txt, r_txt)
    if erreur:
        print(erreur); return res.fin(2)
    try:
        axiomes = bc.lemmes_d_abord(bc.lire_axiomes(bc.lit_script(fichier)))
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    bc.fige_bibliotheque()
    clauses = []
    for nom, t in axiomes:
        c = bc.en_clause(nom, t)
        if c is None:
            print(bc.raison_ignore(nom))
            res.ignores.append(nom)
        else:
            clauses.append(c)
    try:
        l, noms = bc.lire_but(l_txt)
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    l0, cl = l, None
    if opts['simp']:
        # --simp (simp.py) : but et clauses simplifies par les equations orientees ; preuve recollee
        if noms:
            print('--simp: the goal must be closed (no ?x variable)'); return res.fin(2)
        import simp as sp
        axiomes, l, cl = sp.prepare_but_relationnel(axiomes, l, fichier, opts)
        clauses = [c for c in (bc.en_clause(nom, t) for nom, t in axiomes) if c is not None]
    r = nf(parse(r_txt))
    if r != IDENT and (r[0] in ('l', 'eq', 'semi', 'dol') or r not in bc.VALS):
        print('goal not handled: the right-hand side must be [*] or the right-hand side of an axiom'
              ' ^x... (... = V), V closed (e.g. top)'); return res.fin(2)
    but = emballe(l, r)
    moteur = Magique if opts['magic'] else Saturation
    sat = moteur(clauses, but, opts['max'], opts['trace'], opts['prof_termes'], opts['exclus'], opts['court'])
    sat.complet = bool(opts['dump'])

    def exporte(code):            # --dump : faits ecrits apres les reponses (meme sans preuve du but)
        if opts['dump'] and not ecrit_faits(sat, fichier, opts['dump'], l_txt if r_txt == '[*]' else '%s = %s' % (l_txt, r_txt), opts['pl']) and code == 0:
            return 3
        return code
    if noms and opts['lemma']:
        print('--lemma: the goal must be closed (no ?x variable)'); return res.fin(2)
    if noms:
        code = exporte(bc.toutes_reponses(clauses, but, noms, r, r_txt, fichier, opts, sat, res))
        res.preuves, res.lemmes = opts['ecrits'], opts['lemmes']
        return res.fin(bc.ecrit_si_demande(code, fichier, l_txt, opts, PROGRAMME), res.complet)
    arbre, info = sat.cherche(but)
    if arbre is None:
        print(info)
        if opts['why']:
            sat.explique(but)
        res.info = info
        return res.fin(exporte(1), info.startswith('no proof ('))
    preuve = bc.texte_partage(arbre, opts)
    if opts['court']:             # comme backward_chaining.py --shortest
        complet, message = info
        print('proof (depth %d, size %d): %s' % (bc.profondeur(arbre), bc.taille(arbre), preuve))
        print(('shortest proof (%s)' if complet else 'proof possibly not the shortest (%s)') % message)
    else:
        print('proof (depth %d, %d passes): %s' % (bc.profondeur(arbre), info, preuve))
    if cl is not None:
        preuve = sp.termine_relationnel(opts, cl, preuve)
        l = l0
    code = exporte(0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl'], opts['lemmes']) else 3)
    opts['ecrits'].append(('', l_txt, r_txt, preuve))
    res.preuves, res.lemmes = opts['ecrits'], opts['lemmes']
    code = bc.ecrit_si_demande(code, fichier, l_txt, opts, PROGRAMME)
    return res.fin(bc.lemme_si_demande(code, fichier, l_txt, r_txt, preuve, opts['lemmes'], opts, PROGRAMME))

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
