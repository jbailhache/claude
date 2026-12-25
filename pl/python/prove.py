# Prototype: choice of the search method and of its options from the axioms and the goal, then search
# (step 2: analysis and plan; step 3: running the plan).
#
# The three search programs (backward_chaining.py, forward_chaining.py, equational_search.py) are imported
# as modules: each one is called through its function recherche_preuve, which returns a bc.Resultat.
# The search stays EXTERNAL to the kernel: every proof found is checked again by faith and, with --pl, by pl.
# hilbert.py (Hilbert-style forward search) is tried first, with --max 1000, when the goal is l = [*]
# and the script has a modus ponens written for the kernel (MP (imp [*] = [*]) of ltn.prf, prop-v10.prf).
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
#   - other definitions (no "=", or a trivial one), used by none of the programs;
#   - definitions without a normal form within backward_chaining.PAS_AXIOME steps (the fixed point Y,
#     c = Y [imp * false] of contrad-v12.prf), ignored by all the programs instead of blocking them.
# A definition or a goal that cannot be read (unbalanced parentheses): message, exit code 2.
# Analysis of the goal l = r: relational (r is [*] or the value V of a value clause) or equational,
# with or without variables ?x, first-order or not. For a relational goal, the clauses relevant to the
# goal (forward_chaining.regles: the decompositions whose conclusion has the signature of the goal, then
# of their premises) tell whether there are function symbols (an argument that is not a symbol or a
# variable) or variable premises; without either (Datalog), the chainings terminate and their "no" is
# definitive. Otherwise terms must be bounded (--term-depth N): N starts at the depth of the deepest
# argument of the goal and of the relevant clauses; the constants of the relevant clauses that do not occur
# in the goal (p2, p3, bot for imp p1 p1 in safe_logic.prf) are excluded in the first attempts (when the goal
# has no constant, as imp ?x ?x, the first one, p1, is kept).
# Plan: a list of attempts (program, options), from the cheapest to the most general; each one is shown
# with its command line. Running the plan (step 3): each attempt runs in a forked process (the programs keep
# global state such as faith.macros, and an attempt stopped by the time limit must leave nothing behind),
# its output captured, at most --time-limit seconds (10 by default: --max does not bound the time); the
# plan stops at the first proof (answers for a goal with variables), whose output is shown, or at a
# definitive no (not a no of the chainings when there are equations, which they do not use).
#
# Usage (from python/):
#   python3 prove.py FILE.prf "l" ["r"] [--plan] [--verbose] [--times] [--time-limit S] [--pl PATH_TO_PL]
#                    [--share] [--write OUT.prf]
#   --plan: analysis and plan only; --verbose: analysis, plan and the whole output of every attempt;
#   --times: time of each attempt; --pl, --share, --write: given to every attempt
#   example: python3 prove.py ../scripts/safe_logic.prf "imp p1 p1"
#   example: python3 prove.py ../scripts/safe_logic.prf "imp p1 p1" --plan
#   example: python3 prove.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --plan
# User guide: docs/prove.md (English), docs/prove_fr.md (French). Evaluation on all the goals of the tests of the
# three programs: python3 tests/prove_eval.py.
# ------------------------------------------------------------------------------------------------
# Prototype : choix de la methode de recherche et de ses options d'apres les axiomes et le but, puis
# recherche (etape 2 : analyse et plan ; etape 3 : execution du plan).
#
# Les trois programmes de recherche sont importes comme modules et appeles par leur fonction
# recherche_preuve, qui renvoie un bc.Resultat. La recherche reste EXTERIEURE au noyau : chaque preuve
# trouvee est reverifiee par faith et, avec --pl, par pl.
#
# hilbert.py (recherche a la Hilbert) essaye d'abord, avec --max 1000, si le but est l = [*] et que le
# script a un modus ponens ecrit pour le noyau (MP (imp [*] = [*]) de ltn.prf, prop-v10.prf).
# Analyse des axiomes : clauses (de Horn, gardees, de valeur, a premisse variable), equations L = R dont le
# cote droit n'est pas [*] (du premier ordre ou non, permutatives comme la commutativite : aucun ordre ne
# les oriente, completion ordonnee necessaire ; expansives), autres definitions (utilisees par aucun
# programme), definitions sans forme normale en backward_chaining.PAS_AXIOME etapes (point fixe Y, ignorees
# par tous les programmes au lieu de les bloquer). Definition ou but illisible : message, code 2. ^x (mul e x = x) est une equation, meme si le chainage arriere la lit aussi comme une clause.
# Analyse du but : relationnel (r est [*] ou la valeur V d'une clause de valeur) ou equationnel, avec ou
# sans variables, du premier ordre ou non. Pour un but relationnel, les clauses pertinentes
# (forward_chaining.regles) disent s'il y a des symboles de fonction ou des premisses variables ; sans
# eux (Datalog), les chainages terminent et leur "non" est definitif. Sinon il faut borner les termes
# (--term-depth N), N partant de la profondeur de l'argument le plus profond du but et des clauses
# pertinentes ; les constantes des clauses pertinentes absentes du but sont exclues dans les premiers essais
# (but sans constante, comme imp ?x ?x : la premiere, p1, est gardee).
# Plan : liste d'essais (programme, options), du moins couteux au plus general, chacun affiche avec sa ligne
# de commande. Execution (etape 3) : chaque essai dans un processus fils (fork : etat global des programmes,
# essai arrete par la limite de temps), sortie capturee, au plus --time-limit secondes (10 par defaut :
# --max ne borne pas le temps) ; arret a la premiere preuve (reponses pour un but a variables), dont la
# sortie est affichee, ou a un "non" definitif (pas un "non" des chainages s'il y a des equations).
#
# Utilisation (depuis python/) :
#   python3 prove.py FICHIER.prf "l" ["r"] [--plan] [--verbose] [--times] [--time-limit S] [--pl CHEMIN_DE_PL]
#                    [--share] [--write SORTIE.prf]
#   exemple : python3 prove.py ../scripts/safe_logic.prf "imp p1 p1"
#   exemple : python3 prove.py ../scripts/safe_logic.prf "imp p1 p1" --plan
# Guide d'utilisation : docs/prove.md (anglais), docs/prove_fr.md (francais). Evaluation sur tous les buts des
# tests des trois programmes : python3 tests/prove_eval.py.

import sys, os, io, time, contextlib, multiprocessing
from faith import parse, nf, show
import backward_chaining as bc
import forward_chaining as fc
import equational_search as es
import hilbert as hb
import simp as sp

IDENT = bc.IDENT
PROGRAMMES = {bc: 'backward_chaining.py', fc: 'forward_chaining.py', es: 'equational_search.py', hb: 'hilbert.py',
              sp: 'simp.py'}
PROFONDEURS = 3          # nombre de valeurs de --term-depth essayees (N0, N0 + 1, ...)
MAX_HILBERT = 1000       # limite de hilbert.py (--max) : 4 s sur axioms_lob.prf (2000 faits : 20 s)
MAX_PREMIERS = 20000     # limite des premiers essais (--max) : echouer vite avant d'essayer plus general
LIMITE_TEMPS = 10        # secondes par essai (--time-limit) : --max ne borne pas le temps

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
        self.aussi_clauses, self.autres, self.sans_fn = [], [], []
        self.clauses, self.eqs, self.vals = [], [], set()
        axs = bc.lire_axiomes(texte)
        # ordre superieur (backward_chaining.py --higher-order) : lambda ou variable appliquee dans un argument
        self.lambdas = []
        for nom, t in axs:
            n, corps = 0, t
            while corps[0] == 'l':
                corps, n = corps[1], n + 1
            if corps[0] == 'eq' and any(bc.clause_ordre_superieur(bc.vers_logique(u, n, 0)) for u in corps[1:]):
                self.lambdas.append(nom)
        bc.ORDRE_SUP[0] = bool(self.lambdas)
        try:
            lus = [(nom, bc.en_clause(nom, t), es.en_equation(nom, t)) for nom, t in axs]
        finally:
            bc.ORDRE_SUP[0] = False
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
            elif nom in bc.SANS_FORME_NORMALE:
                self.sans_fn.append(nom)
            else:
                self.autres.append(nom)
        # but
        self.l_txt, self.r_txt = l_txt, r_txt
        l, noms_l = bc.lire_but(l_txt)
        r, noms_r = bc.lire_but(r_txt)
        self.l, self.r = l, r
        self.but_lambda = bc.ordre_superieur(l) or bc.ordre_superieur(r)
        self.noms = noms_l + [x for x in noms_r if x not in noms_l]
        self.relationnel = r == IDENT or (r in self.vals and not noms_r)
        self.but_po = all(es.premier_ordre(es.map_vars(t, lambda i: ('?', i))) for t in (l, r)) \
            if not self.relationnel else es.premier_ordre(l)
        self.fonctions, self.constantes, self.prof, self.var_premisses = set(), set(), 0, False
        self.gardee = None    # constante gardee quand le but n'en contient aucune
        # les clauses proprement dites (pas les equations que les chainages lisent aussi comme des clauses)
        vraies = set(self.horn + self.gardees + self.valeurs)
        self.vraies_clauses = [c for c in self.clauses if c[0] in vraies]
        if self.relationnel and not noms_r and self.vraies_clauses:
            self.analyse_relationnelle(bc.emballe(l, r))
        # simplification (simp.py) : regles orientees par la LPO ; but ou clauses simplifiables
        self.simp_regles, self.simp_but, self.simp_clauses = [], False, []
        if not self.noms:
            termes = [l] if self.relationnel else [l, r]
            s = sp.Simp(axs, [t for t in termes if es.premier_ordre(t)])
            self.simp_regles = [nom for nom, _, _, _ in s.regles]
            if self.simp_regles:
                self.simp_but = any(es.premier_ordre(t) and s.reductible(t) for t in termes)
                if self.relationnel:
                    for nom, t in axs:
                        c = None if nom in self.simp_regles else sp.corps_axiome(t)
                        if c is not None and (c[2] == IDENT or c[2] in bc.VALS) and es.premier_ordre(c[1]) \
                                and s.reductible(c[1]):
                            self.simp_clauses.append(nom)
        # modus ponens ecrit pour le noyau (MP (imp [*] = [*]) de ltn.prf, prop-v10.prf), que les chainages
        # ne peuvent pas utiliser : hilbert.py en fait une regle primitive
        self.hilbert = None
        if r == IDENT:
            ax = hb.Axiomes(texte, l)
            if ax.mp and ax.schemas:
                self.hilbert = ax.mp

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
        ordre = []            # constantes des clauses pertinentes, dans l'ordre d'apparition
        for k, a in enumerate(atomes):
            for x in bc.epine(a)[1]:
                d = bc.prof_terme(x)
                self.prof = max(self.prof, d)
                if d > 1:
                    self.fonctions |= sous_fonctions(x)
                elif x[0] == 's' and k > 0 and x[1] not in ordre:
                    ordre.append(x[1])
        self.constantes = {x for x in ordre if x not in dans_but}
        if ordre and len(self.constantes) == len(ordre):
            # le but ne contient aucune constante (imp ?x ?x) : tout exclure ne laisserait aucune reponse ;
            # la premiere est gardee (p1 de safe_logic.prf)
            self.gardee = ordre[0]
            self.constantes.discard(self.gardee)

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
    if a.hilbert:
        essais.append((hb, {'max': MAX_HILBERT}, 'modus ponens written for the kernel (%s): Hilbert-style'
                       ' forward search' % a.hilbert[0]))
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
            # sans exclusion : a chaque profondeur, la saturation guidee par le but puis le chainage
            # arriere (axioms_lob_search.prf : --magic demontre a la profondeur 4 en 5 s, le chainage arriere
            # y met 23 s et --magic a la profondeur 5 100 s)
            for n in profs:
                essais.append((fc, {'prof_termes': n, 'magic': True}, 'goal-directed saturation, terms bounded'))
                essais.append((bc, {'prof_termes': n, 'max': MAX_PREMIERS}, 'terms bounded'))
        if a.lambdas or a.but_lambda:
            # ordre superieur : chainage arriere avec --higher-order ; le chainage avant ne beta-reduit pas
            essais = [(m, dict(o, ordre_sup=True) if m is bc else o, r) for m, o, r in essais if m is not fc]
        elif a.simp_but or a.simp_clauses:
            # but ou clauses simplifiables : les chainages travaillent sur les formes simplifiees
            essais = [(m, dict(o, simp=True) if m in (bc, fc) else o, r) for m, o, r in essais]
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
            if a.simp_but:
                # simplification d'abord (sans recherche) ; les essais suivants partent du but simplifie
                essais = [(sp, {}, 'orientable equations (%d rule(s)): simplification to normal forms'
                           % len(a.simp_regles))] + [(m, dict(o, simp=True), r) for m, o, r in essais]
    return essais

def decisif(a, module):
    """Un "non" definitif de cet essai termine-t-il le plan ? Celui des chainages ne vaut que pour les
    clauses : pas s'il y a des equations (meme lues aussi comme des clauses, comme f a = g b)."""
    return module is es or not a.equations

def ligne_commande(module, opts, fichier, a):
    """Ligne de commande equivalente a un essai."""
    parties = ['python3', PROGRAMMES[module], fichier, '"%s"' % a.l_txt]
    if module is es or (a.r_txt != '[*]' and module is not hb):
        parties.append('"%s"' % a.r_txt)
    for cle, option in (('prof_termes', '--term-depth'), ('max', '--max')):
        if cle in opts:
            parties += [option, str(opts[cle])]
    if opts.get('exclus'):
        parties += ['--exclude', ','.join(sorted(opts['exclus']))]
    for cle, option in (('magic', '--magic'), ('ordered', '--ordered'), ('court', '--shortest'), ('simp', '--simp'),
                        ('ordre_sup', '--higher-order')):
        if opts.get(cle):
            parties.append(option)
    if opts.get('complete') and not opts.get('ordered'):
        parties.append('--complete')
    if opts.get('share') and module not in (hb, sp):      # hilbert.py, simp.py : pas de --share
        parties.append('--share')
    for cle, option in (('pl', '--pl'), ('write', '--write'), ('library', '--library'), ('lemma', '--lemma')):
        if opts.get(cle):
            parties += [option, opts[cle]]
    if opts.get('generalize'):
        parties += ['--generalize', ','.join(opts['generalize'])]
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
    liste('higher-order axioms (lambda, or variable applied in an argument: --higher-order)', a.lambdas)
    liste('equations', a.equations)
    liste('  not first-order', a.non_po)
    liste('  permutative', a.permutatives)
    liste('  expansive', a.expansives)
    liste('  also read as clauses by the chainings', a.aussi_clauses)
    liste('other definitions (not used)', a.autres)
    liste('without a normal form within %d steps (not used)' % bc.PAS_AXIOME, a.sans_fn)
    if a.simp_regles:
        print('  simplification rules, oriented by the LPO (%d): %s' % (len(a.simp_regles), ', '.join(a.simp_regles)))
    if a.simp_clauses:
        print('  clauses that can be simplified (%d): %s' % (len(a.simp_clauses), ', '.join(a.simp_clauses)))
    if a.hilbert:
        print('  modus ponens written for the kernel: %s (%s [*] = [*]), used by hilbert.py' % a.hilbert)
    sorte = 'relational (r = %s)' % a.r_txt if a.relationnel else 'equational'
    print('goal: %s = %s: %s%s%s%s' % (a.l_txt, a.r_txt, sorte,
          ', variables %s' % ', '.join('?' + x for x in a.noms) if a.noms else ', closed',
          '' if a.but_po else ', not first-order', ', can be simplified' if a.simp_but else '')
          + (', higher-order' if a.but_lambda else ''))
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
                print('constants absent from the goal: %s%s' % (', '.join(sorted(a.constantes)),
                      ' (%s kept: the goal has no constant)' % a.gardee if a.gardee else ''))

# ---------------------------------------------------------------- execution du plan
def essai_enfant(conn, module, fichier, l_txt, r_txt, opts):
    """Dans le processus fils : lance l'essai, sortie capturee ; envoie (etat, sortie, champs du resultat)."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            res = module.recherche_preuve(fichier, l_txt, r_txt, opts)
        conn.send(('ok', out.getvalue(), dict(res.__dict__)))
    except BaseException as e:          # erreur imprevue : rapportee, le plan continue
        conn.send(('error', out.getvalue(), '%s: %s' % (type(e).__name__, e)))
    conn.close()

def lance_essai(module, fichier, l_txt, r_txt, opts, limite):
    """Lance un essai dans un processus fils (isole : les programmes gardent un etat global, comme
    faith.macros, et une recherche interrompue est arretee proprement), au plus limite secondes.
    Renvoie (statut, sortie, resultat) : statut 'ok', 'error' ou 'time', resultat un bc.Resultat ou None."""
    ctx = multiprocessing.get_context('fork')
    parent, enfant = ctx.Pipe(duplex=False)
    p = ctx.Process(target=essai_enfant, args=(enfant, module, fichier, l_txt, r_txt, opts))
    p.start()
    enfant.close()
    if parent.poll(limite):
        try:
            statut, sortie, champs = parent.recv()
        except EOFError:                # fils mort sans reponse (memoire, pile C)
            statut, sortie, champs = 'error', '', 'the search process stopped without an answer'
        p.join()
    else:
        p.terminate(); p.join()
        return 'time', '', None
    if statut != 'ok':
        return statut, sortie, champs
    res = bc.Resultat()
    res.__dict__.update(champs)
    return 'ok', sortie, res

def execute(a, essais, fichier, communes, limite, bavard, temps):
    """Execute les essais dans l'ordre jusqu'a une preuve ou un "non" definitif ; renvoie le code de sortie.
    communes : options transmises a tous les essais (--pl, --share, --write, --library, --lemma, --generalize)."""
    n, limites = len(essais), 0
    for k, (m, opts, raison) in enumerate(essais, 1):
        o = dict(opts, **communes)
        print('attempt %d/%d: %s' % (k, n, ligne_commande(m, o, fichier, a)))
        debut = time.time()
        statut, sortie, res = lance_essai(m, fichier, a.l_txt, a.r_txt, o, limite)
        duree = ' (%.2f s)' % (time.time() - debut) if temps else ''
        if bavard and sortie:
            for ligne in sortie.rstrip('\n').split('\n'):
                print('  | ' + ligne)
        if statut == 'time':
            limites += 1
            print('  -> time limit of %g s reached%s' % (limite, duree)); continue
        if statut == 'error':
            print('  -> error: %s%s' % (res, duree)); continue
        if res.etat in ('proof', 'check_failed'):
            print('  -> %s%s' % ('%d answer(s)' % len(res.preuves) if a.noms else 'proof found', duree))
            if not bavard:
                print(sortie, end='')
            print('%s by attempt %d: %s' % ('answers found' if a.noms else 'proof found', k,
                                           ligne_commande(m, o, fichier, a)))
            return res.code
        if res.etat == 'not_handled':
            print('  -> goal not handled by this program%s' % duree); continue
        definitif = res.etat == 'no' and decisif(a, m)
        info = res.info
        if not info.startswith('no proof'):
            info = ('no proof (%s)' if res.etat == 'no' else 'no proof found (%s)') % info
        if res.etat == 'no' and not definitif:
            info += ', not definitive here: the equations are not used'
        print('  -> %s%s%s' % (info, ', definitive' if definitif else '', duree))
        if definitif:
            if not bavard:
                print(sortie, end='')
            print('definitive "no" by attempt %d: %s' % (k, ligne_commande(m, o, fichier, a)))
            return 1
    print('no proof found: %d attempt(s)%s' % (n, ', %d stopped by the time limit' % limites if limites else ''))
    return 1

def main(argv):
    args, voir_plan, bavard, temps, limite, communes = [], False, False, False, LIMITE_TEMPS, {}
    i = 0
    try:
        while i < len(argv):
            x = argv[i]
            if x == '--plan': voir_plan = True; i += 1
            elif x == '--verbose': bavard = True; i += 1
            elif x == '--times': temps = True; i += 1
            elif x == '--time-limit': limite = float(argv[i + 1]); i += 2
            elif x == '--pl': communes['pl'] = argv[i + 1]; i += 2
            elif x == '--write': communes['write'] = argv[i + 1]; i += 2
            elif x == '--share': communes['share'] = True; i += 1
            elif x == '--library': communes['library'] = argv[i + 1]; i += 2
            elif x == '--lemma': communes['lemma'] = argv[i + 1]; i += 2
            elif x == '--generalize': communes['generalize'] = [y for y in argv[i + 1].split(',') if y]; i += 2
            elif x.startswith('--'):
                print('unknown option: %s' % x); return 2
            else:
                args.append(x); i += 1
    except (IndexError, ValueError):
        print('option %s: value missing or wrong' % argv[i]); return 2
    if len(args) not in (2, 3):
        print('usage: python3 prove.py FILE.prf "l" ["r"] [--plan] [--verbose] [--times] [--time-limit S]'
              ' [--pl PATH_TO_PL] [--share] [--write OUT.prf]'
              ' [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]'); return 2
    fichier, l_txt = args[0], args[1]
    r_txt = args[2] if len(args) > 2 else '[*]'
    # verifie ici plutot que dans chaque essai (sinon chacun serait refuse, et le plan finirait sans preuve)
    if 'write' in communes and os.path.exists(communes['write']) and os.path.samefile(communes['write'], fichier):
        print('--write: the output file must differ from the input script'); return 2
    if 'pl' in communes and not (os.path.isfile(communes['pl']) and os.access(communes['pl'], os.X_OK)):
        print('--pl: %s is not an executable file (compile it first: cd ../src && make)' % communes['pl']); return 2
    # --library, --lemma, --generalize : controles des programmes de recherche, faits une fois ici ; l'analyse
    # voit les lemmes de la bibliotheque comme des axiomes, et seul l'essai qui trouve la preuve ecrit le lemme
    erreur = bc.prepare_bibliotheque(fichier, communes, l_txt, r_txt)
    if erreur:
        print(erreur); return 2
    texte = bc.lit_script(fichier)
    try:
        a = Analyse(texte, l_txt, r_txt)
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return 2
    if a.noms and communes.get('lemma'):
        print('--lemma: the goal must be closed (no ?x variable)'); return 2
    essais = plan(a)
    if voir_plan or bavard:
        affiche_analyse(a)
    if not essais:
        print('plan: none of the programs handles this goal with these axioms'); return 2
    if voir_plan or bavard:
        print('plan:')
        for k, (m, opts, raison) in enumerate(essais, 1):
            print('  %d. %s' % (k, ligne_commande(m, dict(opts, **communes), fichier, a)))
            print('     (%s)' % raison)
        if any(m is not es for m, _, _ in essais) and a.equations:
            print('a "no" of the chainings does not end the plan: they do not use the equations')
        print('the plan stops at the first proof or at a definitive "no"')
    if voir_plan:
        return 0
    return execute(a, essais, fichier, communes, limite, bavard, temps)

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
