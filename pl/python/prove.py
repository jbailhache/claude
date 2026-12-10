# Prototype: choice of the search method and of its options from the axioms and the goal (step 2: analysis
# and plan; step 3 will run the plan).
#
# The three search programs (backward_chaining.py, forward_chaining.py, equational_search.py) are imported
# as modules: each one is called through its function recherche_preuve, which returns a bc.Resultat.
# The search stays EXTERNAL to the kernel: every proof found is checked again by faith and, with --pl, by pl.
#
# Analysis of the axioms (definitions "& name expr." of the script):
#   - clauses (read by backward_chaining.en_clause): Horn clauses ... = [*], guarded clauses
#     ^x... (P1 (... (C = [*]))), value clauses ... = V (V closed, such as top), clauses with a variable
#     premise (higher order, MP of scripts/safe_logic.prf);
#   - equations L = R (equational_search.en_equation) whose right-hand side is not [*]: first-order or
#     not, permutative (both sides equal up to a permutation of the variables, such as commutativity:
#     no order orients them, ordered completion needed), expansive (a side that is a variable alone, or
#     variables of one side absent from the other); ^x (mul e x = x) is an equation even though the
#     backward chaining also reads it as a clause (^x x is [*]);
#   - other definitions (no "=", or a trivial one), used by none of the programs.
# Analysis of the goal l = r: relational (r is [*] or the value V of a value clause) or equational,
# with or without variables ?x, first-order or not. For a relational goal, the clauses relevant to the
# goal (forward_chaining.regles: the decompositions whose conclusion has the signature of the goal, then
# of their premises) tell whether there are function symbols (an argument that is not a symbol or a
# variable) or variable premises; without either (Datalog), the chainings terminate and their "no" is
# definitive. Otherwise terms must be bounded (--term-depth N): N starts at the depth of the deepest
# argument of the goal and of the relevant clauses; the constants of the relevant clauses that do not occur
# in the goal (p2, p3, bot for imp p1 p1 in safe_logic.prf) are excluded in the first attempts.
# Plan: a list of attempts (program, options), from the cheapest to the most general; each one is shown
# with its command line. The plan runs (step 3) until a proof or a definitive no.
#
# Usage (from python/):
#   python3 prove.py FILE.prf "l" ["r"] --plan
#   example: python3 prove.py ../scripts/safe_logic.prf "imp p1 p1" --plan
#   example: python3 prove.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --plan
# User guide: docs/prove.md (English), docs/prove_fr.md (French).
# ------------------------------------------------------------------------------------------------
# Prototype : choix de la methode de recherche et de ses options d'apres les axiomes et le but (etape 2 :
# analyse et plan ; l'etape 3 executera le plan).
#
# Les trois programmes de recherche sont importes comme modules et appeles par leur fonction
# recherche_preuve, qui renvoie un bc.Resultat. La recherche reste EXTERIEURE au noyau : chaque preuve
# trouvee est reverifiee par faith et, avec --pl, par pl.
#
# Analyse des axiomes : clauses (de Horn, gardees, de valeur, a premisse variable), equations L = R dont le
# cote droit n'est pas [*] (du premier ordre ou non, permutatives comme la commutativite : aucun ordre ne
# les oriente, completion ordonnee necessaire ; expansives), autres definitions (utilisees par aucun
# programme). ^x (mul e x = x) est une equation, meme si le chainage arriere la lit aussi comme une clause.
# Analyse du but : relationnel (r est [*] ou la valeur V d'une clause de valeur) ou equationnel, avec ou
# sans variables, du premier ordre ou non. Pour un but relationnel, les clauses pertinentes
# (forward_chaining.regles) disent s'il y a des symboles de fonction ou des premisses variables ; sans
# eux (Datalog), les chainages terminent et leur "non" est definitif. Sinon il faut borner les termes
# (--term-depth N), N partant de la profondeur de l'argument le plus profond du but et des clauses
# pertinentes ; les constantes des clauses pertinentes absentes du but sont exclues dans les premiers essais.
# Plan : liste d'essais (programme, options), du moins couteux au plus general, chacun affiche avec sa ligne
# de commande ; il sera execute (etape 3) jusqu'a une preuve ou un "non" definitif.
#
# Utilisation (depuis python/) :
#   python3 prove.py FICHIER.prf "l" ["r"] --plan
#   exemple : python3 prove.py ../scripts/safe_logic.prf "imp p1 p1" --plan
# Guide d'utilisation : docs/prove.md (anglais), docs/prove_fr.md (francais).

import sys
from faith import parse, nf, show
import backward_chaining as bc
import forward_chaining as fc
import equational_search as es

IDENT = bc.IDENT
PROGRAMMES = {bc: 'backward_chaining.py', fc: 'forward_chaining.py', es: 'equational_search.py'}
PROFONDEURS = 3          # nombre de valeurs de --term-depth essayees (N0, N0 + 1, ...)
MAX_PREMIERS = 20000     # limite des premiers essais (--max) : echouer vite avant d'essayer plus general

# ---------------------------------------------------------------- analyse des axiomes
def permutative(L, R):
    """Vrai si L et R sont egaux a une permutation des variables pres (commutativite plus x y = plus y x)."""
    return L != R and es.canonique_vars([L]) == es.canonique_vars([R])

def premisse_variable(clause):
    """Vrai si une decomposition de la clause a une premisse de tete variable (MP de safe_logic.prf)."""
    return any(bc.epine(p)[0][0] == '?' for ps, _ in bc.queues(clause[2]) for p in ps)

def symboles(t, acc=None):
    """Les noms des symboles de t."""
    acc = set() if acc is None else acc
    if t[0] == 's':
        acc.add(t[1])
    elif t[0] not in ('v', '?'):
        for u in t[1:]:
            symboles(u, acc)
    return acc

class Analyse:
    """Nature des axiomes et du but. Les listes contiennent des noms d'axiomes."""
    def __init__(self, texte, l_txt, r_txt):
        self.horn, self.gardees, self.valeurs, self.ordre_sup = [], [], [], []
        self.equations, self.non_po, self.permutatives, self.expansives = [], [], [], []
        self.aussi_clauses, self.autres = [], []
        self.clauses, self.eqs, self.vals = [], [], set()
        lus = [(nom, bc.en_clause(nom, t), es.en_equation(nom, t)) for nom, t in bc.lire_axiomes(texte)]
        # une clause de valeur ... = V (V clos) n'en est une que si V est une marque, comme top dans
        # safe_logic.prf : un terme qui n'apparait nulle part ailleurs ; sinon (mul (inv x) x = e, e etant
        # aussi dans mul e x = x) c'est une equation
        candidates = {nom: bc.VALEURS[nom] for nom, c, _ in lus if c is not None and nom in bc.VALEURS}
        ailleurs = set()
        for nom, _, e in lus:
            if e is not None:
                symboles(e[2], ailleurs)
                if nom not in candidates:
                    symboles(e[3], ailleurs)
        for nom, V in candidates.items():
            if not symboles(V) & ailleurs:
                self.vals.add(V)
        for nom, c, e in lus:
            if c is not None and c[2] == IDENT:
                c = None                  # & I [*]. : une definition, pas une clause
            if c is not None:
                self.clauses.append(c)
            if e is not None:
                self.eqs.append(e)
            valeur = nom in candidates and candidates[nom] in self.vals
            if c is not None and (e is None or e[3] == IDENT or len(c) > 3 or valeur):
                (self.gardees if len(c) > 3 else self.valeurs if valeur else self.horn).append(nom)
                if premisse_variable(c):
                    self.ordre_sup.append(nom)
            elif e is not None:
                _, _, L, R = e
                self.equations.append(nom)
                if c is not None:
                    self.aussi_clauses.append(nom)
                if not (es.premier_ordre(L) and es.premier_ordre(R)):
                    self.non_po.append(nom)
                if permutative(L, R):
                    self.permutatives.append(nom)
                if any(src[0] == '?' or extra for _, _, src, _, _, extra in es.regles([e], True)):
                    self.expansives.append(nom)
            else:
                self.autres.append(nom)
        # but
        self.l_txt, self.r_txt = l_txt, r_txt
        l, noms_l = bc.lire_but(l_txt)
        r, noms_r = bc.lire_but(r_txt)
        self.l, self.r = l, r
        self.noms = noms_l + [x for x in noms_r if x not in noms_l]
        self.relationnel = r == IDENT or (r in self.vals and not noms_r)
        self.but_po = all(es.premier_ordre(es.map_vars(t, lambda i: ('?', i))) for t in (l, r)) \
            if not self.relationnel else es.premier_ordre(l)
        self.fonctions, self.constantes, self.prof, self.var_premisses = set(), set(), 0, False
        # les clauses proprement dites (pas les equations que les chainages lisent aussi comme des clauses)
        vraies = set(self.horn + self.gardees + self.valeurs)
        self.vraies_clauses = [c for c in self.clauses if c[0] in vraies]
        if self.relationnel and not noms_r and self.vraies_clauses:
            self.analyse_relationnelle(bc.emballe(l, r))

    def analyse_relationnelle(self, but):
        """Clauses pertinentes pour le but : symboles de fonction, premisses variables, profondeur des
        arguments, constantes absentes du but."""
        atomes = [bc.deballe(but)[0]]
        for _, _, ps, c, _ in fc.regles(self.vraies_clauses, but):
            for a in ps + [c]:
                if bc.epine(a)[0][0] == '?':
                    self.var_premisses = True
                else:
                    atomes.append(a)
        dans_but = symboles(atomes[0])
        for k, a in enumerate(atomes):
            for x in bc.epine(a)[1]:
                d = bc.prof_terme(x)
                self.prof = max(self.prof, d)
                if d > 1:
                    self.fonctions |= sous_fonctions(x)
                elif x[0] == 's' and k > 0 and x[1] not in dans_but:
                    self.constantes.add(x[1])

    @property
    def datalog(self):
        return not self.fonctions and not self.var_premisses

def sous_fonctions(t):
    """Les symboles appliques a des arguments dans t."""
    acc = set()
    h, args = bc.epine(t)
    if args and h[0] == 's':
        acc.add(h[1])
    for a in args:
        acc |= sous_fonctions(a)
    return acc

# ---------------------------------------------------------------- plan
def plan(a):
    """Liste d'essais (module, options, raison), du moins couteux au plus general."""
    essais = []
    if a.relationnel:
        if not a.vraies_clauses:
            pass                          # pas de clause : seulement la reecriture (ci-dessous)
        elif a.datalog:
            essais.append((bc, {}, 'no function symbol: the tabling terminates'
                           + ('' if a.equations else ', its "no" is definitive')))
            essais.append((fc, {}, 'if the backward chaining reaches its limit'))
        else:
            n0 = max(a.prof, 1)
            profs = range(n0, n0 + PROFONDEURS)
            if a.constantes:
                ex = frozenset(a.constantes)
                for n in profs:
                    essais.append((bc, {'prof_termes': n, 'exclus': ex, 'max': MAX_PREMIERS},
                                   'terms bounded, constants absent from the goal excluded'))
            for n in profs:
                essais.append((bc, {'prof_termes': n, 'max': MAX_PREMIERS}, 'terms bounded'))
            essais.append((fc, {'prof_termes': profs[-1], 'magic': True},
                           'goal-directed saturation, larger limit'))
        if a.equations and not a.noms:
            essais.append((es, {}, 'equations among the axioms: rewriting'))
    else:
        po = [n for n in a.equations if n not in a.non_po]
        complete = (po and a.but_po)
        opts_c = {'ordered': True, 'complete': True} if a.permutatives else {'complete': True}
        raison_c = ('permutative equations (%s): ordered completion' % ', '.join(a.permutatives)
                    if a.permutatives else 'first-order equations: completion')
        if a.noms:
            if complete:
                essais.append((es, opts_c, raison_c + ', normalizing narrowing'))
            essais.append((es, {}, 'narrowing with the directions of the equations'))
        else:
            essais.append((es, {'max': 2000, 'max_donne': True}, 'small goal: best-first rewriting search'))
            if complete:
                essais.append((es, opts_c, raison_c + ', then search with the proved rules'))
                if not a.permutatives:
                    essais.append((es, {'ordered': True, 'complete': True},
                                   'if the completion fails: ordered completion'))
            else:
                essais.append((es, {}, 'rewriting search, larger limit'))
    return essais

def decisif(a, module):
    """Un "non" definitif de cet essai termine-t-il le plan ? Celui des chainages ne vaut que pour les
    clauses : pas s'il y a des equations (meme lues aussi comme des clauses, comme f a = g b)."""
    return module is es or not a.equations

def ligne_commande(module, opts, fichier, a):
    """Ligne de commande equivalente a un essai."""
    parties = ['python3', PROGRAMMES[module], fichier, '"%s"' % a.l_txt]
    if module is es or a.r_txt != '[*]':
        parties.append('"%s"' % a.r_txt)
    for cle, option in (('prof_termes', '--term-depth'), ('max', '--max')):
        if cle in opts:
            parties += [option, str(opts[cle])]
    if opts.get('exclus'):
        parties += ['--exclude', ','.join(sorted(opts['exclus']))]
    for cle, option in (('magic', '--magic'), ('ordered', '--ordered'), ('court', '--shortest')):
        if opts.get(cle):
            parties.append(option)
    if opts.get('complete') and not opts.get('ordered'):
        parties.append('--complete')
    return ' '.join(parties)

def affiche_analyse(a):
    def liste(titre, noms):
        if noms:
            print('  %s (%d): %s' % (titre, len(noms), ', '.join(noms)))
    print('axioms:')
    liste('Horn clauses', a.horn)
    liste('guarded clauses', a.gardees)
    liste('value clauses', a.valeurs)
    liste('clauses with a variable premise', a.ordre_sup)
    liste('equations', a.equations)
    liste('  not first-order', a.non_po)
    liste('  permutative', a.permutatives)
    liste('  expansive', a.expansives)
    liste('  also read as clauses by the chainings', a.aussi_clauses)
    liste('other definitions (not used)', a.autres)
    sorte = 'relational (r = %s)' % a.r_txt if a.relationnel else 'equational'
    print('goal: %s = %s: %s%s%s' % (a.l_txt, a.r_txt, sorte,
          ', variables %s' % ', '.join('?' + x for x in a.noms) if a.noms else ', closed',
          '' if a.but_po else ', not first-order'))
    if a.relationnel and a.vraies_clauses:
        if a.datalog:
            print('relevant clauses: no function symbol (Datalog)')
        else:
            details = []
            if a.fonctions:
                details.append('function symbols %s' % ', '.join(sorted(a.fonctions)))
            if a.var_premisses:
                details.append('variable premises')
            print('relevant clauses: %s; deepest argument %d' % ('; '.join(details), a.prof))
            if a.constantes:
                print('constants absent from the goal: %s' % ', '.join(sorted(a.constantes)))

def main(argv):
    args, voir_plan = [], False
    for x in argv:
        if x == '--plan':
            voir_plan = True
        elif x.startswith('--'):
            print('unknown option: %s' % x); return 2
        else:
            args.append(x)
    if len(args) not in (2, 3):
        print('usage: python3 prove.py FILE.prf "l" ["r"] --plan'); return 2
    fichier, l_txt = args[0], args[1]
    r_txt = args[2] if len(args) > 2 else '[*]'
    with open(fichier) as f:
        a = Analyse(f.read(), l_txt, r_txt)
    affiche_analyse(a)
    essais = plan(a)
    if not essais:
        print('plan: none of the programs handles this goal with these axioms'); return 2
    print('plan:')
    for k, (m, opts, raison) in enumerate(essais, 1):
        print('  %d. %s' % (k, ligne_commande(m, opts, fichier, a)))
        print('     (%s)' % raison)
    if any(m is not es for m, _, _ in essais) and a.equations:
        print('a "no" of the chainings does not end the plan: they do not use the equations')
    print('the plan stops at the first proof or at a definitive "no"')
    if not voir_plan:
        print('running the plan: not implemented yet (step 3); use --plan'); return 2
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
