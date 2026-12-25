# Simplification ("simp"): rewriting to normal forms with the equations of the script oriented by the LPO,
# without search and without completion (no critical pair).
#
# Rules: the first-order equations ^x... (L = R) of the script and of the library (--library LIB.prf, its
# lemmas first), each one oriented by the lexicographic path order with the default precedence of
# equational_search.py --complete (every axiom oriented as written when possible); an equation that the LPO
# does not orient (commutativity) is left out. Value clauses (... = top) are not rules. Each rewriting step
# makes the term decrease for the LPO: simplification always terminates (bounded anyway by --max-steps).
# A step is an instance of an axiom placed in its context; the proof of l = r is the chain
# $(l ; steps to the normal form ; steps back from the normal form to r), checked by faith and pl.
# Equal normal forms: proof. Different ones: "no proof found" (never definitive: the rules are not a complete
# system, and the left-out equations are not used). With one term only: its normal form and the proof
# of t = normal form.
#
# Also used by the other programs (option --simp of backward_chaining.py, forward_chaining.py and
# equational_search.py) and by prove.py (first attempt for an equational goal that can be simplified):
#   - the goal is simplified first, the search proves the simplified goal, and the proof of the original goal
#     is glued: $(l ; steps ; (proof of l' = r') ; steps back to r);
#   - for the chainings, the clauses are simplified too (the Horn and value clauses ^x... (C = [*]) whose
#     body can be rewritten): a simplified clause is a lemma & simpN (^v0 ... ($(C' ; steps back to C ;
#     A v0 ...))), recorded for faith as the axiom ^v0 ... (C' = [*]) and given to pl with the proof.
#
# Usage (from python/):
#   python3 simp.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--max-steps N] [--trace] [--write OUT.prf]
#                   [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]
#   example: python3 simp.py ../tests/scripts/axioms_groupe.prf "mul (inv (inv a)) e" "a"
#   example: python3 simp.py ../tests/scripts/axioms_groupe.prf "mul (mul e a) (inv a)"
# ------------------------------------------------------------------------------------------------
# Simplification ("simp") : reecriture vers les formes normales avec les equations du script orientees par
# la LPO, sans recherche et sans completion (pas de paire critique). Regles : les equations du premier ordre
# du script et de la bibliotheque, chacune orientee par la LPO (precedence par defaut de equational_search.py
# --complete) ; une equation non orientable (commutativite) est laissee de cote ; les clauses de valeur ne
# sont pas des regles. Chaque etape fait decroitre le terme pour la LPO : la simplification termine toujours
# (bornee de toute facon par --max-steps). Formes normales egales : preuve $(l ; etapes ; etapes a l'envers
# jusqu'a r), verifiee par faith et pl ; differentes : pas de preuve (jamais definitif). Un seul terme : sa
# forme normale et la preuve de t = forme normale.
# Utilise aussi par les autres programmes (option --simp) et par prove.py : but simplifie d'abord, preuve
# du but simplifie recollee ; pour les chainages, clauses simplifiees aussi (lemmes & simpN).

import sys, re
import faith
from faith import parse, concl, show
import backward_chaining as bc
import equational_search as es

IDENT = bc.IDENT
MAX_PAS = 1000          # etapes de reecriture au plus par terme (--max-steps)

class Simp:
    """Regles de simplification tirees des axiomes : (nom, n, gauche, droite), gauche > droite (LPO)."""
    def __init__(self, axiomes, termes=(), mots=(), max_pas=MAX_PAS):
        self.max_pas = max_pas
        eqs = []
        self.non_orientees, self.non_po = [], []
        valeurs = vraies_valeurs(axiomes)
        for nom, t in axiomes:
            if nom in valeurs:            # clause de valeur (... = top) : pas une regle
                continue
            e = es.en_equation(nom, t)
            if e is None:
                continue
            if not (es.premier_ordre(e[2]) and es.premier_ordre(e[3])):
                self.non_po.append(nom); continue
            eqs.append(e)
        # la Completion ne sert qu'a la precedence, a la LPO et aux etapes (pas de completion lancee)
        self.comp = es.Completion(eqs, [t for t in termes if es.premier_ordre(t)], [], set(mots))
        self.regles = []
        for nom, n, L, R in eqs:
            if self.comp.lpo(L, R):
                self.regles.append((nom, n, L, R))
            elif self.comp.lpo(R, L):
                self.regles.append((nom, n, R, L))
            else:
                self.non_orientees.append(nom)

    def normalise(self, t):
        """Chaine [(t, None), (t1, p1), ...] de t vers sa forme normale (p_i : preuve de l'etape dans son
        contexte) ; renvoie (chaine, complete) : complete faux si max_pas etapes n'ont pas suffi."""
        ch = [(t, None)]
        while len(ch) <= self.max_pas:
            for chemin, u, k, tete in es.positions(t):
                if tete or u[0] == '?':
                    continue
                pas = self.comp.pas(u, self.regles, [])
                if pas is None:
                    continue
                t = es.remplace(t, chemin, pas[0])
                ch.append((t, es.remplace(ch[-1][0], chemin, pas[1])))
                break
            else:
                return ch, True
        return ch, False

    def reductible(self, t):
        return self.comp.reductible_par(t, self.regles, [])

    def affiche_regles(self, maxi=40):
        print('simplification rules (%d):' % len(self.regles))
        for k, (nom, _, g, d) in enumerate(self.regles):
            if k == maxi:
                print('  ... (%d rules)' % len(self.regles)); break
            print('  %s: %s -> %s' % (nom, es.montre(g), es.montre(d)))
        if self.non_orientees:
            print('equations not oriented by the LPO (not used): ' + ', '.join(self.non_orientees))
        if self.non_po:
            print('equations not first-order (not used): ' + ', '.join(self.non_po))

def symboles(t, acc):
    if t[0] == 's':
        acc.add(t[1])
    elif t[0] not in ('v', '?'):
        for u in t[1:]:
            symboles(u, acc)
    return acc

def vraies_valeurs(axiomes):
    """Noms des clauses de valeur ... = V (bc.VALEURS) dont V est une marque, comme top : un terme dont les
    symboles n'apparaissent dans aucune autre equation (critere de prove.py ; sinon, comme pour
    mul (inv x) x = e, c'est une equation)."""
    eqs = [(nom, es.en_equation(nom, t)) for nom, t in axiomes]
    ailleurs = set()
    for nom, e in eqs:
        if e is not None:
            symboles(e[2], ailleurs)
            if nom not in bc.VALEURS:
                symboles(e[3], ailleurs)
    return {nom for nom, V in bc.VALEURS.items() if not symboles(V, set()) & ailleurs}

def texte_etapes(ch):
    """Les preuves des etapes de la chaine, en texte."""
    return [show(p) for _, p in ch[1:]]

def colle(cl, milieu, cr):
    """Preuve de l = r a partir de la chaine cl (l vers l'), de milieu (texte d'une preuve de l' = r', ou
    None si l' et r' sont egaux) et de la chaine cr (r vers r', ou None pour un but l = [*]) :
    $(l ; etapes de cl ; (milieu) ; etapes de cr a l'envers)."""
    parties = [show(cl[0][0])] + texte_etapes(cl)
    if milieu is not None:
        parties.append('(%s)' % milieu)
    if cr is not None:
        parties += texte_etapes(cr)[::-1]
    return '$(%s)' % ' ; '.join(parties)

def affiche_chaine(ch, sens='->'):
    for t, p in ch[1:]:
        print('  = %s   [%s %s]' % (show(t), es.nom_etape(p), sens))

# ---------------------------------------------------------------- simplification des clauses (chainages)
def corps_axiome(t):
    """t = ^x1 ... ^xn (C = V) : renvoie (n, C, V) avec les variables ?0 ... ?n-1, sinon None (clause
    gardee : l'egalite est sous des premisses)."""
    n = 0
    while t[0] == 'l':
        t, n = t[1], n + 1
    if t[0] != 'eq':
        return None
    return n, bc.vers_logique(t[1], n, 0), bc.vers_logique(t[2], n, 0)

def simplifie_clauses(axiomes, simp, mots, trace=False):
    """Les clauses ^x... (C = V) (V = [*] ou une valeur) dont C se simplifie sont remplacees par des lemmes
    & simpN (^v0 ... ($(C' ; etapes a l'envers jusqu'a C ; A v0 ...))), enregistres pour faith comme l'axiome
    ^v0 ... (C' = V). Renvoie (axiomes, texte des lemmes, [(nom d'origine, nom du lemme)])."""
    regles = {nom for nom, _, _, _ in simp.regles}
    pre = 'v'
    while any(m.startswith(pre) and m[len(pre):].isdigit() for m in mots):
        pre += 'v'
    res, texte, faits, num = [], '', [], 0
    for nom, t in axiomes:
        c = None if nom in regles else corps_axiome(t)
        if c is None or not (c[2] == IDENT or (c[2][0] == 's' and c[2] in bc.VALS)) \
                or not es.premier_ordre(c[1]) or not simp.reductible(c[1]):
            res.append((nom, t)); continue
        n, C, V = c
        ch, _ = simp.normalise(C)
        inst = ('s', nom)
        for i in range(n):
            inst = ('a', inst, ('?', i))
        corps = es.preuve_chaine([(u, q, None, None) for u, q in es.inverse(ch) + [(V, inst)]])
        num += 1
        while 'simp%d' % num in faith.macros or 'simp%d' % num in mots:
            num += 1
        lemme = 'simp%d' % num
        vs = ['%s%d' % (pre, i) for i in range(n)]
        nomme = lambda x: es.map_vars(x, lambda i: ('s', vs[i]))
        lieurs = ''.join('^%s ' % v for v in vs)
        corps_txt = lieurs + '(%s)' % show(nomme(corps))
        enonce = parse(lieurs + '(%s = %s)' % (show(nomme(ch[-1][0])), show(nomme(V))))
        if concl(parse(corps_txt)) != concl(enonce) and not all(
                faith.equiv(a, b) for a, b in zip(concl(parse(corps_txt)), concl(enonce))):
            raise Exception('lemma %s: faith check failed' % lemme)
        faith.macros[lemme] = enonce
        texte += '& %s (%s).\n' % (lemme, corps_txt)
        faits.append((nom, lemme))
        res.append((lemme, enonce))
        if trace:
            print('clause %s simplified (%s): %s' % (nom, lemme, show(nomme(ch[-1][0]))))
    return res, texte, faits

def prepare_but_relationnel(axiomes, l, fichier, opts):
    """--simp des chainages : simplifie le but l et les clauses. Renvoie (axiomes, l', chaine de l vers l')."""
    mots = set(re.findall(r'[A-Za-z0-9_]+', bc.lit_script(fichier)))
    simp = Simp(axiomes, [l], mots)
    print('simp: %d rule(s)%s' % (len(simp.regles), (' (%s)' % ', '.join(n for n, _, _, _ in simp.regles))
                                  if simp.regles else ''))
    axiomes, texte, faits = simplifie_clauses(axiomes, simp, mots)
    for nom, lemme in faits:
        print('simp: clause %s simplified (%s)' % (nom, lemme))
    opts['lemmes_simp'] = texte
    cl, _ = simp.normalise(l) if es.premier_ordre(l) else ([(l, None)], True)
    if len(cl) > 1:
        print('simp: goal simplified to %s (%d step(s))' % (show(cl[-1][0]), len(cl) - 1))
    return axiomes, cl[-1][0], cl

def termine_relationnel(opts, cl, preuve):
    """Preuve du but d'origine : $(l ; etapes ; (preuve)) ; les lemmes simpN passent devant ceux de --share."""
    opts['lemmes'] = opts.get('lemmes_simp', '') + opts['lemmes']
    if len(cl) == 1:
        return preuve
    preuve = colle(cl, preuve, None)
    print('proof of the original goal (simp): ' + preuve)
    return preuve

# ---------------------------------------------------------------- programme
def options_defaut():
    return {'pl': None, 'trace': False, 'max_pas': MAX_PAS, 'write': None,
            'lemma': None, 'library': None, 'generalize': []}

def recherche_preuve(fichier, l_txt, r_txt=None, opts=None):
    """Simplifie l (et r) ; preuve si les formes normales sont egales. Renvoie un bc.Resultat."""
    o = options_defaut()
    o.update(opts or {})
    opts, res = o, bc.Resultat()
    if opts['write'] and bc.os.path.exists(opts['write']) and bc.os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return res.fin(2)
    if r_txt is None and (opts['write'] or opts['lemma']):
        print('--write and --lemma need two terms l and r'); return res.fin(2)
    erreur = bc.prepare_bibliotheque(fichier, opts, l_txt, r_txt or '[*]')
    if erreur:
        print(erreur); return res.fin(2)
    texte_script = bc.lit_script(fichier)
    try:
        axiomes = bc.lemmes_d_abord(bc.lire_axiomes(texte_script))
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    bc.fige_bibliotheque()
    for nom, t in axiomes:
        bc.en_clause(nom, t)              # repere les clauses de valeur (bc.VALEURS)
    try:
        l, r, noms = es.lire_but_eq(l_txt, r_txt or '[*]')
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    if noms:
        print('goal with variables: not handled (use equational_search.py)'); return res.fin(2)
    termes = [l] if r_txt is None else [l, r]
    if not all(es.premier_ordre(t) for t in termes):
        print('goal not first-order: not handled'); return res.fin(2)
    simp = Simp(axiomes, termes, set(re.findall(r'[A-Za-z0-9_]+', texte_script)), opts['max_pas'])
    simp.affiche_regles()
    res.ignores = [nom for nom, _ in axiomes if nom not in {n for n, _, _, _ in simp.regles}]
    chaines = []
    for t in termes:
        ch, complete = simp.normalise(t)
        chaines.append(ch)
        print('normal form of %s: %s (%d step(s))%s' % (show(t), show(ch[-1][0]), len(ch) - 1,
              '' if complete else ', stopped after %d steps (--max-steps)' % opts['max_pas']))
        if opts['trace']:
            affiche_chaine(ch)
    if r_txt is None:
        preuve = colle(chaines[0], None, None)
        print('proof of %s = %s: %s' % (show(l), show(chaines[0][-1][0]), preuve))
        nfl = chaines[0][-1][0]
        code = 0 if bc.verifie(preuve, l, nfl, l_txt, show(nfl), fichier, opts['pl']) else 3
        res.preuves = [('', l_txt, show(nfl), preuve)]
        return res.fin(code)
    cl, cr = chaines
    if cl[-1][0] != cr[-1][0]:
        res.info = 'different normal forms %s and %s' % (show(cl[-1][0]), show(cr[-1][0]))
        print('no proof found (%s; not definitive)' % res.info)
        return res.fin(1)
    ch = es.sans_boucles(cl + es.inverse(cr)[1:])
    preuve = show(es.preuve_chaine([(t, q, None, None) for t, q in ch]))
    print('proof (simp, normal form %s, %d rewriting steps): %s' % (show(cl[-1][0]), len(ch) - 1, preuve))
    print('  ' + show(ch[0][0]))
    for k, (t, p) in enumerate(ch[1:]):
        print('  = %s   [%s %s]' % (show(t), es.nom_etape(p), '->' if k < len(cl) - 1 else '<-'))
    code = 0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl']) else 3
    res.preuves = [('', l_txt, r_txt, preuve)]
    if opts['write'] and code == 0:
        if not bc.ecrit_script(fichier, opts['write'], '%s = %s' % (l_txt, r_txt), res.preuves, opts['pl'], '',
                               'simp.py'):
            code = 3
    return res.fin(bc.lemme_si_demande(code, fichier, l_txt, r_txt, preuve, '', opts, 'simp.py'))

def main(argv):
    args, opts, i = [], options_defaut(), 0
    try:
        while i < len(argv):
            x = argv[i]
            if x == '--pl': opts['pl'] = argv[i + 1]; i += 2
            elif x == '--max-steps': opts['max_pas'] = int(argv[i + 1]); i += 2
            elif x == '--trace': opts['trace'] = True; i += 1
            elif x == '--write': opts['write'] = argv[i + 1]; i += 2
            elif x == '--library': opts['library'] = argv[i + 1]; i += 2
            elif x == '--lemma': opts['lemma'] = argv[i + 1]; i += 2
            elif x == '--generalize': opts['generalize'] = [y for y in argv[i + 1].split(',') if y]; i += 2
            elif x.startswith('--'):
                print('unknown option: %s' % x); return 2
            else:
                args.append(x); i += 1
    except (IndexError, ValueError):
        print('option %s: value missing or wrong' % argv[i]); return 2
    if len(args) not in (2, 3):
        print('usage: python3 simp.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--max-steps N] [--trace]'
              ' [--write OUT.prf] [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]'); return 2
    return recherche_preuve(args[0], args[1], args[2] if len(args) > 2 else None, opts).code

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
