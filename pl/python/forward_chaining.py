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
# complete ...)" is a definitive no. Otherwise use --term-depth N (facts deeper than N discarded) and
# --exclude S1,S2,... (facts containing these symbols discarded); --max N limits the number of facts.
#
# Usage (from python/):
#   python3 forward_chaining.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--trace] [--max N] [--share]
#                               [--term-depth N] [--exclude S1,S2,...] [--write OUT.prf]
#   example: python3 forward_chaining.py famille.prf "grandparent allan charles"
#   example: python3 forward_chaining.py famille.prf "ancestor allan ?x"
#   example: python3 forward_chaining.py ../scripts/clauses.prf "thm (imp p1 p1)" --term-depth 5
#   example: python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3
#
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
# ...)" est un non definitif. Sinon, utiliser --term-depth N (faits plus profonds que N ecartes) et
# --exclude S1,S2,... (faits contenant ces symboles ecartes) ; --max N limite le nombre de faits.
#
# Utilisation (depuis python/) :
#   python3 forward_chaining.py FICHIER.prf "l" ["r"] [--pl CHEMIN_DE_PL] [--trace] [--max N] [--share]
#                               [--term-depth N] [--exclude S1,S2,...] [--write SORTIE.prf]
#   exemple : python3 forward_chaining.py famille.prf "grandparent allan charles"
#   exemple : python3 forward_chaining.py famille.prf "ancestor allan ?x"
#   exemple : python3 forward_chaining.py ../scripts/clauses.prf "thm (imp p1 p1)" --term-depth 5
#   exemple : python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3
import sys, os
import backward_chaining as bc
from backward_chaining import (IDENT, parse, nf, show, unifie, resout, renomme, canonique, sans_variables,
                               map_arbre, epine, deballe, emballe, prof_but, contient, priorite)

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

class Fini(Exception):
    """Le but est trouve (recherche d'un but sans variable)."""

# ---------------------------------------------------------------- saturation
class Saturation:
    def __init__(self, clauses, but, max_faits=100000, trace=False, prof_termes=None, exclus=frozenset()):
        self.regles = regles(clauses, but)    # (nom, n, premisses, C, valeur de la clause)
        self.max_faits = max_faits
        self.trace = trace
        self.prof_termes = prof_termes
        self.exclus = exclus
        self.faits = {}                   # fait canonique (C ou ('eq', C, V)) -> (arbre canonique, nb de variables)
        self.ordre = []                   # faits dans l'ordre ou ils ont ete trouves
        self.par_tete = {}                # tete de C -> faits
        self.generiques = []              # faits dont C a une variable en tete
        self.anciens = set()              # faits connus avant la passe precedente
        self.delta = set()                # faits trouves a la passe precedente
        self.ecartes = 0
        self.limite_atteinte = False
        self.compteur = 0
        self.but = None                   # recherche d'un but sans variable : arret des qu'il est trouve
        self.trouve = None
        self.passes = 0

    def frais(self, n):
        base = self.compteur; self.compteur += n; return base

    def candidats(self, p):
        """Faits dont C peut s'unifier avec la premisse p (resolue) : meme tete, ou tous."""
        k = tete(p)
        if k is None:
            return self.ordre
        return self.par_tete.get(k, []) + self.generiques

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

    def ajoute(self, fait, arbre, nv):
        self.faits[fait] = (arbre, nv)
        self.ordre.append(fait)
        k = tete(fait)
        (self.generiques if k is None else self.par_tete.setdefault(k, [])).append(fait)
        self.nouveaux.add(fait)
        if self.trace:
            print('fact: ' + show(sans_variables(fait, None)))
        if self.but is not None:
            s = unifie(self.but, renomme(fait, self.frais(nv)), {})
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

    def joint(self, premisses, s, restants, contraintes, choix, garde, res):
        """Generateur de s : chaque premisse i de restants est unifiee avec un fait (anciens si
        contraintes[i] == 'old', delta si 'delta', tous sinon) ; res[i] = (arbre, valeur)."""
        if not restants:
            yield s
            return
        if choix:      # ordre superieur : d'abord les premisses sans variable, gardes en dernier
            i = min(restants, key=lambda j: (contraintes[j] != 'delta', priorite(resout(premisses[j], s))))
        else:
            i = restants[0]
        reste = [j for j in restants if j != i]
        p = resout(premisses[i], s)
        for fait in self.candidats(p):
            if contraintes[i] == 'delta' and fait not in self.delta:
                continue
            if contraintes[i] == 'old' and fait not in self.anciens:
                continue
            c, v = deballe(fait)
            if garde and v != IDENT:
                continue                  # clause gardee : premisses de valeur [*] seulement
            f2, a2 = self.utilise(fait)
            c2, v2 = deballe(f2)
            s1 = unifie(p, c2, s)
            if s1 is None:
                continue
            res[i] = (a2, v2)
            yield from self.joint(premisses, s1, reste, contraintes, choix, garde, res)

    def applique(self, regle, premiere):
        nom, n, premisses, c, valeur = regle
        k = len(premisses)
        if k == 0:
            if premiere:
                self.conclut(regle, self.frais(n), {}, [])
            return
        choix = any(p[0] == '?' for p in premisses)
        garde = nom in bc.GARDEES
        for d in range(k):        # semi-naive : la premisse d vient de la passe precedente
            contraintes = ['old'] * d + ['delta'] + ['all'] * (k - d - 1)
            base = self.frais(n)
            ps = [renomme(p, base) for p in premisses]
            res = [None] * k
            ordre = [d] + [j for j in range(k) if j != d]
            for s in self.joint(ps, {}, ordre, contraintes, choix, garde, res):
                self.conclut(regle, base, s, list(res))
                if self.limite_atteinte:
                    return

    def conclut(self, regle, base, s, res):
        """Ajoute la conclusion W1 (... (Wk C)) = V de la regle (Wi : valeurs des premisses)."""
        nom, n, premisses, c, valeur = regle
        g = renomme(c, base)
        for _, w in reversed(res):
            if w != IDENT:
                g = ('a', w, g)
        noms = {}
        fait = canonique(resout(emballe(g, valeur), s), noms)
        if not self.admis(fait):
            return                        # fait deja connu ou ecarte : inutile de construire sa preuve
        arbre = (nom, [('?', base + i) for i in range(n)], [a for a, _ in res], renomme(c, base))
        arbre = map_arbre(lambda t: canonique(resout(t, s), noms), arbre)
        self.ajoute(fait, arbre, len(noms))

    def sature(self):
        """Passes jusqu'a la saturation (ou au but, ou a la limite) ; renvoie True si saturation."""
        while True:
            self.passes += 1
            self.nouveaux = set()
            for regle in self.regles:
                self.applique(regle, self.passes == 1)
                if self.limite_atteinte:
                    return False
            self.anciens |= self.delta
            self.delta = self.nouveaux
            if not self.nouveaux:
                return True

    def message(self, complet):
        info = '%d facts, %d passes' % (len(self.faits), self.passes)
        if self.limite_atteinte:
            return 'limit of %d facts reached; %s' % (self.max_faits, info)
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
        try:
            self.sature()
        except Fini:
            fait, s = self.trouve
            arbre, nv = self.faits[fait]
            base = self.compteur - nv    # les variables fraiches donnees au fait dans ajoute
            arbre = map_arbre(lambda t: resout(renomme(t, base), s), arbre)
            return arbre, self.passes
        except RecursionError:
            return None, 'no proof found (terms nested too deeply)'
        complet = not self.limite_atteinte and not self.ecartes
        return None, ('no proof (%s)' if complet else 'no proof found (%s)') % self.message(complet)

    def toutes(self, but):
        """But avec variables : (liste de (reponse, arbre, nb de variables), complet, message),
        comme Tabulation.toutes de backward_chaining.py."""
        try:
            sature = self.sature()
        except RecursionError:
            return [], False, 'terms nested too deeply'
        reps, vues = [], set()
        for fait in self.ordre:
            arbre, nv = self.faits[fait]
            base = self.frais(nv)
            s = unifie(but, renomme(fait, base), {})
            if s is None:
                continue
            noms = {}
            rep = canonique(resout(but, s), noms)
            if rep in vues:
                continue
            vues.add(rep)
            arbre = map_arbre(lambda t: canonique(resout(renomme(t, base), s), noms), arbre)
            reps.append((rep, arbre, len(noms)))
        complet = sature and not self.ecartes
        return reps, complet, self.message(complet)

    def explique(self, but):
        print('--why is not available with forward chaining')

# ---------------------------------------------------------------- programme principal
def main(argv):
    args, opts, i = [], {'pl': None, 'trace': False, 'max': 100000, 'court': False, 'write': None,
                         'ecrits': [], 'share': False, 'lemmes': '', 'why': False, 'prof_termes': None,
                         'exclus': frozenset()}, 0
    while i < len(argv):
        if argv[i] == '--max': opts['max'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--share': opts['share'] = True; i += 1
        elif argv[i] == '--term-depth': opts['prof_termes'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--exclude': opts['exclus'] = frozenset(x for x in argv[i + 1].split(',') if x); i += 2
        elif argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--trace': opts['trace'] = True; i += 1
        elif argv[i].startswith('--'):
            print('unknown option: %s (--why, --shortest, --id are backward_chaining.py options)' % argv[i]); return 2
        else: args.append(argv[i]); i += 1
    if len(args) < 2:
        print('usage: python3 forward_chaining.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--trace] [--max N] [--share] [--term-depth N] [--exclude S1,S2,...] [--write OUT.prf]'); return 2
    fichier, l_txt = args[0], args[1]
    if opts['write'] and os.path.exists(opts['write']) and os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return 2
    r_txt = args[2] if len(args) > 2 else '[*]'
    with open(fichier) as f:
        axiomes = bc.lire_axiomes(f.read())
    clauses = []
    for nom, t in axiomes:
        c = bc.en_clause(nom, t)
        if c is None:
            print('axiom ignored (not of the form ... = [*], ... = V with V closed, or ... (C = [*])): ' + nom)
        else:
            clauses.append(c)
    l, noms = bc.lire_but(l_txt)
    r = nf(parse(r_txt))
    if r != IDENT and (r[0] in ('l', 'eq', 'semi', 'dol') or r not in bc.VALS):
        print('goal not handled: the right-hand side must be [*] or the right-hand side of an axiom'
              ' ^x... (... = V), V closed (e.g. top)'); return 2
    but = emballe(l, r)
    sat = Saturation(clauses, but, opts['max'], opts['trace'], opts['prof_termes'], opts['exclus'])
    if noms:
        code = bc.toutes_reponses(clauses, but, noms, r, r_txt, fichier, opts, sat)
        return bc.ecrit_si_demande(code, fichier, l_txt, opts, PROGRAMME)
    arbre, info = sat.cherche(but)
    if arbre is None:
        print(info); return 1
    preuve = bc.texte_partage(arbre, opts)
    print('proof (depth %d, %d passes): %s' % (bc.profondeur(arbre), info, preuve))
    code = 0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl'], opts['lemmes']) else 3
    opts['ecrits'].append(('', l_txt, r_txt, preuve))
    return bc.ecrit_si_demande(code, fichier, l_txt, opts, PROGRAMME)

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
