# Prototype: Hilbert-style proof search (forward saturation over formulas, modus ponens as a primitive).
#
# The facts are formulas A, meaning A = [*]. The axioms of the script are read as:
#   - schemas: ^x1 ... ^xn (F = [*]) where F is a formula (no lambda term inside): Lob, T, AK, AS ...;
#     instance proof $(Name t1 ... tn);
#   - the modus ponens: an axiom S [*] = [*] written for the kernel (MP (imp [*] = [*]) of ltn.prf,
#     lob.prf), where S is the implication (a symbol used with two arguments elsewhere, or --imp S):
#     from A and S A B, conclude B, proof $(MP B ; (S HA B ; HAB)) (L3, L4 of ltn.prf);
#   - unary kernel rules: an axiom S [*] = [*] where S is not the implication (A1 (nec [*] = [*]) of
#     lob.prf): from A, conclude S A, proof $(S HA ; A1);
#   - rules: ^x1 ... ^xn (p1 (p2 (... (pk C))) = [*]) where p1 ... pk are bound variables and C is a
#     formula (Nec ^A (A (nec A) = [*]) of ltn.prf): from p1, ..., pk, conclude C; proof
#     $(Hk Rk ; ... $(H1 R1 ; Nec t...)) where Ri = p(i+1) (... C) (L2 of ltn.prf).
# Other axioms (equations l = r with r not [*], guarded or value clauses, lambda terms) are ignored and
# listed. The proofs use the axioms of the script only; they are checked again by faith and, with --pl,
# by pl.
# Search: semi-naive saturation, pass after pass, of the facts (formulas with variables, kept up to
# renaming): in each pass, the modus ponens and the rules are applied with at least one premise found in
# the previous pass, by unification. A fact deeper than --term-depth N is discarded (default: the
# greatest depth of the goal and of the axioms; depth of a symbol or variable 1, of f a1 ... an
# 1 + the greatest depth of the ai). The search stops at the first fact that unifies with the goal
# (variables ?x in the goal: one answer), at --max N facts (default 5000), or when no new fact appears:
# "no proof found" is never definitive (a Horn clause P (C) = [*] is read as a formula, not as a rule:
# use backward_chaining.py for those). A fact may be a variable formula x (every formula is a theorem:
# Lob and T in ltn.prf); it unifies with every goal. The proof is built at the end only, top down, from the
# premises recorded with each fact. Each pass tries every pair of facts (indexed by head symbol):
# the cost grows with the square of the number of facts (2000 facts: 20 s).
# --write OUT.prf: writes the input script followed by the goal and its proof (read again by --pl).
# Called by prove.py through recherche_preuve (a bc.Resultat, as the three other programs).
# Usage: python3 hilbert.py FILE.prf "goal" [--term-depth N] [--max N] [--imp S] [--pl PATH]
#                           [--write OUT.prf] [--trace]
#   example: python3 hilbert.py ../scripts/axioms_ltn.prf "f" --pl ../src/pl-v15
# Exit code: 0 proof found and checked, 1 no proof found, 2 wrong options, file or goal, 3 a check failed.
# ------------------------------------------------------------------------------------------------
# Prototype : recherche de preuve a la Hilbert (saturation en avant sur des formules, modus ponens
# primitif). Les faits sont des formules A (A = [*]). Axiomes lus : schemas ^x... (F = [*]) (instance
# $(Nom t...)) ; modus ponens : axiome S [*] = [*] ecrit pour le noyau, S l'implication (symbole employe
# avec deux arguments ailleurs, ou --imp S) : de A et S A B, conclure B, preuve $(MP B ; (S HA B ; HAB))
# (L3, L4 de ltn.prf) ; regles unaires du noyau S [*] = [*], S autre que l'implication (A1 de lob.prf) :
# de A, conclure S A, preuve $(S HA ; A1) ; regles ^x... (p1 (... (pk C)) = [*]), p1 ... pk variables
# liees (Nec de ltn.prf) : de p1 ... pk, conclure C, preuve $(Hk Rk ; ... $(H1 R1 ; Nec t...)) (L2 de
# ltn.prf). Autres axiomes (equations, clauses gardees ou de valeur, termes lambda) ignores et
# affiches. Les preuves n'utilisent que les axiomes du script ; verifiees par faith et, avec --pl, par
# pl. Recherche : saturation semi-naive par passes (une premisse au moins de la passe precedente),
# unification ; fait plus profond que --term-depth N ecarte (par defaut : la plus grande profondeur du
# but et des axiomes) ; arret au premier fait qui s'unifie avec le but, a --max N faits (5000) ou sans
# fait nouveau ("no proof found" jamais definitif : une clause de Horn est lue comme une formule). Un
# fait peut etre une formule variable x (toute formule est un theoreme : Lob et T dans ltn.prf).
# Preuve construite a la fin seulement, de haut en bas. Cout quadratique en nombre de faits.
# --write SORTIE.prf : script d'entree suivi du but et de sa preuve. Appele par prove.py
# (recherche_preuve, qui renvoie un bc.Resultat comme les trois autres programmes).
import sys, os
import faith
from faith import show
import backward_chaining as bc
from backward_chaining import IDENT, unifie, resout, renomme, canonique, sans_variables, parenthese

# ---------------------------------------------------------------- termes
def profondeur(t):
    if t[0] == 'a':
        return max(profondeur(t[1]), 1 + profondeur(t[2]))
    return 1

def contient_lambda(t):
    if t[0] == 'l':
        return True
    return t[0] not in ('v', 's', '?') and any(contient_lambda(u) for u in t[1:])

def tete(t):
    while t[0] == 'a':
        t = t[1]
    return t

def symboles_binaires(t, acc):
    """Les symboles S employes avec deux arguments au moins (S a b) dans t."""
    if t[0] == 'a':
        if t[1][0] == 'a' and t[1][1][0] == 's':
            acc.add(t[1][1][1])
        symboles_binaires(t[1], acc)
        symboles_binaires(t[2], acc)
    return acc

def nb_vars(t):
    if t[0] == '?':
        return t[1] + 1
    if t[0] in ('v', 's'):
        return 0
    return max([nb_vars(u) for u in t[1:]] or [0])

# ---------------------------------------------------------------- lecture des axiomes
class Axiomes:
    def __init__(self, texte, but, imp=None):
        self.schemas, self.regles, self.unaires, self.ignores = [], [], [], []
        self.mp = None                # (nom de l'axiome, symbole de l'implication)
        lus = []
        for nom, t in bc.lemmes_d_abord(bc.lire_axiomes(texte)):
            c = bc.en_clause_brute(nom, t)
            if c is None or len(c) > 3 or nom in bc.VALEURS:
                self.ignores.append((nom, 'not of the form ^x... (F = [*])'))
                continue
            if c[2] == IDENT or c[2][0] == 'l':
                continue              # definition d'un terme (& I [*].) : pas un axiome
            lus.append(c)
        binaires = symboles_binaires(but, set())
        for _, _, corps in lus:
            symboles_binaires(corps, binaires)
        for nom, n, corps in lus:
            if n == 0 and corps[0] == 'a' and corps[1][0] == 's' and corps[2] == IDENT:
                S = corps[1][1]
                if (imp is None and S in binaires) or S == imp:
                    if self.mp is None:
                        self.mp = (nom, S)
                        continue
                else:
                    self.unaires.append((nom, S))
                    continue
            premisses, C = [], corps
            while C[0] == 'a' and C[1][0] == '?':
                premisses.append(C[1][1])
                C = C[2]
            if contient_lambda(corps):
                self.ignores.append((nom, 'a lambda term inside'))
            elif premisses and C[0] != '?':
                self.regles.append((nom, n, premisses, corps))
            elif not premisses and tete(corps)[0] == 's':
                self.schemas.append((nom, n, corps))
            else:
                self.ignores.append((nom, 'a variable formula'))
        self.profondeur = max([profondeur(but)] + [profondeur(c) for _, _, c in lus])

    def affiche(self):
        for nom, n, corps in self.schemas:
            print('schema %s: %s' % (nom, montre(corps)))
        if self.mp:
            nom, S = self.mp
            print('modus ponens %s: from A and %s A B, conclude B (proof $(%s B ; (%s HA B ; HAB)))'
                  % (nom, S, nom, S))
        for nom, S in self.unaires:
            print('rule %s: from A, conclude %s A (proof $(%s HA ; %s))' % (nom, S, S, nom))
        for nom, n, ps, corps in self.regles:
            C = corps
            for _ in ps:
                C = C[2]
            print('rule %s: from %s, conclude %s' % (nom, ', '.join(montre(('?', p)) for p in ps), montre(C)))
        for nom, raison in self.ignores:
            print('axiom ignored (%s): %s' % (raison, nom))

def montre(t):
    return show(sans_variables(t, None)).replace('?', 'x')

# ---------------------------------------------------------------- saturation
# Un fait est (formule, origine), variables canoniques 0, 1, ... ; origine : ('ax', nom),
# ('mp', i, j) (A = fait i, S A B = fait j), ('un', nom, S, i), ('regle', nom, [i1, ..., ik]).
# La preuve n'est construite qu'a la fin, de haut en bas (reconstruit) : copier un arbre de preuve a
# chaque fait coutait l'essentiel du temps.
class Saturation:
    def __init__(self, ax, but, prof, maximum, trace):
        self.ax, self.but, self.prof, self.max, self.trace = ax, but, prof, maximum, trace
        self.faits = []
        self.vus = set()
        self.ecartes = 0
        self.limite = False
        S = ax.mp[1] if ax.mp else None
        self.est_imp = lambda G: G[0] == 'a' and G[1][0] == 'a' and G[1][1] == ('s', S)
        self.par_tete, self.imp_par_ant = {}, {}

    def ajoute(self, F, origine, s):
        """Ajoute le fait resout(F, s) s'il est nouveau ; renvoie l'instance du but s'il s'unifie avec."""
        F = resout(F, s)
        if profondeur(F) > self.prof:
            self.ecartes += 1
            return None
        Fc = canonique(F, {})
        if Fc in self.vus:
            return None
        self.vus.add(Fc)
        self.faits.append((Fc, origine))
        if self.trace:
            print('  fact %d: %s' % (len(self.faits), montre(Fc)))
        if len(self.faits) >= self.max:
            self.limite = True
        base = nb_vars(self.but)
        s2 = unifie(self.but, renomme(Fc, base), {})
        if s2 is not None:
            return (len(self.faits) - 1, s2)
        return None

    def indexe(self, k):
        F = self.faits[k][0]
        self.par_tete.setdefault(cle(F), []).append(k)
        if self.est_imp(F):
            self.imp_par_ant.setdefault(cle(F[1][2]), []).append(k)

    def cherche(self):
        for nom, n, corps in self.ax.schemas:
            r = self.ajoute(corps, ('ax', nom), {})
            if r:
                return r, 0
        passes, debut = 0, 0
        while debut < len(self.faits) and not self.limite:
            passes += 1
            nd, fin = debut, len(self.faits)
            for k in range(nd, fin):
                self.indexe(k)
            r = self.passe(nd, fin)
            if r:
                return r, passes
            debut = fin
        return None, passes

    def passe(self, nd, fin):
        """Une passe : premisses parmi les faits 0 .. fin-1, une au moins parmi nd .. fin-1."""
        if self.ax.mp:
            couples = []
            tous = range(fin)
            for j in range(nd, fin):                # S A B nouveau, A quelconque
                G = self.faits[j][0]
                if self.est_imp(G):
                    h = cle(G[1][2])
                    cand = tous if h is None else self.par_tete.get(h, []) + self.par_tete.get(None, [])
                    couples.extend((i, j) for i in cand)
            for i in range(nd, fin):                # A nouveau, S A B ancien
                h = cle(self.faits[i][0])
                cand = ([j for js in self.imp_par_ant.values() for j in js] if h is None
                        else self.imp_par_ant.get(h, []) + self.imp_par_ant.get(None, []))
                couples.extend((i, j) for j in cand if j < nd)
            for i, j in sorted(set(couples), key=lambda c: (max(c), c)):
                A, G = self.faits[i][0], self.faits[j][0]
                G2 = renomme(G, nb_vars(A))
                s = unifie(G2[1][2], A, {})
                if s is None:
                    continue
                r = self.ajoute(G2[2], ('mp', i, j), s)
                if r or self.limite:
                    return r
        for nom, S in self.ax.unaires:
            for i in range(nd, fin):
                r = self.ajoute(('a', ('s', S), self.faits[i][0]), ('un', nom, S, i), {})
                if r or self.limite:
                    return r
        for nom, n, ps, corps in self.ax.regles:
            r = self.applique_regle(nom, n, ps, corps, nd, fin)
            if r or self.limite:
                return r
        return None

    def applique_regle(self, nom, n, ps, corps, nd, fin):
        C = conclusion_regle(ps, corps)
        def combine(k, s, base, indices, depuis_delta):
            if k == len(ps):
                if not depuis_delta:
                    return None
                return self.ajoute(C, ('regle', nom, indices), s)
            for i in range(fin):
                A = self.faits[i][0]
                s2 = unifie(('?', ps[k]), renomme(A, base), s)
                if s2 is None:
                    continue
                r = combine(k + 1, s2, base + nb_vars(A), indices + [i], depuis_delta or i >= nd)
                if r or self.limite:
                    return r
            return None
        return combine(0, {}, n, [], False)

    # ------------------------------------------------------------ reconstruction de la preuve
    def preuve(self, k, inst):
        """Arbre de preuve de l'instance close inst du fait k : ('ax', nom, args) | ('mp', B, arbre A,
        arbre S A B) | ('un', nom, S, arbre) | ('regle', nom, args, arbres)."""
        F, origine = self.faits[k]
        genre = origine[0]
        if genre == 'ax':
            nom = origine[1]
            n, corps = [(n, c) for m, n, c in self.ax.schemas if m == nom][0]
            s = unifie(corps, inst, {})
            return ('ax', nom, [clos(('?', i), s) for i in range(n)])
        if genre == 'mp':
            i, j = origine[1], origine[2]
            A, G = self.faits[i][0], self.faits[j][0]
            G2 = renomme(G, nb_vars(A))
            s = unifie(G2[1][2], A, {})
            s = unifie(G2[2], inst, s)
            return ('mp', inst, self.preuve(i, clos(A, s)), self.preuve(j, clos(G2, s)))
        if genre == 'un':
            return ('un', origine[1], origine[2], self.preuve(origine[3], inst[2]))
        nom, indices = origine[1], origine[2]
        n, ps, corps = [(n, p, c) for m, n, p, c in self.ax.regles if m == nom][0]
        s, base, parents = {}, n, []
        for p, i in zip(ps, indices):
            A = self.faits[i][0]
            A2 = renomme(A, base)
            s = unifie(('?', p), A2, s)
            parents.append((i, A2))
            base += nb_vars(A)
        s = unifie(conclusion_regle(ps, corps), inst, s)
        return ('regle', nom, [clos(('?', i), s) for i in range(n)],
                [self.preuve(i, clos(A2, s)) for i, A2 in parents])

def cle(t):
    h = tete(t)
    return h[1] if h[0] == 's' else None

def clos(t, s):
    """Instance close : variable restee libre remplacee par [*] (tout terme convient)."""
    return sans_variables(resout(t, s), IDENT)

def conclusion_regle(ps, corps):
    C = corps
    for _ in ps:
        C = C[2]
    return C

def nb_etapes(a):
    k = a[0]
    if k == 'ax':
        return 1
    if k == 'mp':
        return 1 + nb_etapes(a[2]) + nb_etapes(a[3])
    if k == 'un':
        return 1 + nb_etapes(a[3])
    return 1 + sum(nb_etapes(p) for p in a[3])

def texte(a, ax):
    """La preuve dans la syntaxe des scripts."""
    k = a[0]
    T = lambda t: parenthese(show(t))
    if k == 'ax':
        return a[1] if not a[2] else '$(%s)' % ' '.join([a[1]] + [T(x) for x in a[2]])
    if k == 'mp':
        nom, S = ax.mp
        B = T(a[1])
        return '$(%s %s ; (%s %s %s ; %s))' % (nom, B, S, parenthese(texte(a[2], ax)), B, texte(a[3], ax))
    if k == 'un':
        return '$(%s %s ; %s)' % (a[2], parenthese(texte(a[3], ax)), a[1])
    nom, args, preuves = a[1], a[2], a[3]
    corps = [c for m, _, _, c in ax.regles if m == nom][0]
    reste = resout(corps, {i: x for i, x in enumerate(args)})
    p = ' '.join([nom] + [T(x) for x in args])
    for h in preuves:
        reste = reste[2]
        p = '$(%s %s ; %s)' % (parenthese(texte(h, ax)), T(reste), p)
    return p

# ---------------------------------------------------------------- programme
def options_defaut():
    """Options par defaut (les memes que sans option sur la ligne de commande)."""
    return {'prof_termes': None, 'max': 5000, 'imp': None, 'pl': None, 'trace': False, 'write': None,
            'lemma': None, 'library': None, 'generalize': []}

def recherche_preuve(fichier, l_txt, r_txt='[*]', opts=None):
    """Cherche une preuve de l = [*], affiche comme le programme et renvoie un bc.Resultat (comme les
    trois autres programmes, pour prove.py). opts : options (celles qui manquent : par defaut ; les autres,
    comme 'share' de prove.py, sont ignorees)."""
    o = options_defaut()
    o.update(opts or {})
    opts, res = o, bc.Resultat()
    if r_txt.strip() != '[*]':
        print('goal not handled: only l = [*] (a formula l)'); return res.fin(2)
    if opts['write'] and os.path.exists(opts['write']) and os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return res.fin(2)
    erreur = bc.prepare_bibliotheque(fichier, opts, l_txt, r_txt)
    if erreur:
        print(erreur); return res.fin(2)
    try:
        texte_script = bc.lit_script(fichier)
        but, noms = bc.lire_but(l_txt)
        ax = Axiomes(texte_script, but, opts['imp'])
        bc.fige_bibliotheque()
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    except OSError as e:
        print('error: %s' % e); return res.fin(2)
    if noms and opts['lemma']:
        print('--lemma: the goal must be closed (no ?x variable)'); return res.fin(2)
    res.ignores = [nom for nom, _ in ax.ignores]
    ax.affiche()
    if not ax.schemas:
        res.info = 'no schema ^x... (F = [*]) among the axioms: nothing to start from'
        print(res.info); return res.fin(1)
    prof = max(opts['prof_termes'] or ax.profondeur, profondeur(but))
    sat = Saturation(ax, but, prof, opts['max'], opts['trace'])
    r, passes = sat.cherche()
    if r is None:
        if sat.limite:
            res.info = 'no proof found (limit of %d facts reached, %d passes)' % (opts['max'], passes)
        else:
            # jamais definitif : une clause de Horn P (C) est lue comme une formule, pas comme une regle
            res.info = ('no proof found (saturation complete: %d facts, %d passes; %d facts deeper than %d'
                        ' discarded, %d axioms ignored)'
                        % (len(sat.vus), passes, sat.ecartes, prof, len(ax.ignores)))
        print(res.info); return res.fin(1)
    k, s = r
    l = clos(but, s)
    commentaire = ''
    if noms:
        commentaire = 'answer: %s' % ', '.join('%s = %s' % (x, show(clos(('?', j), s)))
                                               for j, x in enumerate(noms))
        print(commentaire)
    arbre = sat.preuve(k, l)
    preuve = texte(arbre, ax)
    res.info = 'proof (%d steps, %d passes, %d facts)' % (nb_etapes(arbre), passes, len(sat.vus))
    print('%s: %s' % (res.info, preuve))
    l_txt2 = show(l)
    res.preuves = [(commentaire, l_txt2, '[*]', preuve)]
    ok = bc.verifie(preuve, l, IDENT, l_txt2, '[*]', fichier, opts['pl'])
    if ok and opts['write']:
        ok = bc.ecrit_script(fichier, opts['write'], l_txt, res.preuves, opts['pl'], programme='hilbert.py')
    return res.fin(bc.lemme_si_demande(0 if ok else 3, fichier, l_txt2, '[*]', preuve, '', opts, 'hilbert.py'))

def main(argv):
    args, opts = [], options_defaut()
    i = 0
    try:
        while i < len(argv):
            x = argv[i]
            if x == '--term-depth': opts['prof_termes'] = int(argv[i + 1]); i += 2
            elif x == '--max': opts['max'] = int(argv[i + 1]); i += 2
            elif x == '--imp': opts['imp'] = argv[i + 1]; i += 2
            elif x == '--pl': opts['pl'] = argv[i + 1]; i += 2
            elif x == '--write': opts['write'] = argv[i + 1]; i += 2
            elif x == '--trace': opts['trace'] = True; i += 1
            elif x == '--lemma': opts['lemma'] = argv[i + 1]; i += 2
            elif x == '--library': opts['library'] = argv[i + 1]; i += 2
            elif x == '--generalize': opts['generalize'] = [y for y in argv[i + 1].split(',') if y]; i += 2
            elif x.startswith('--'):
                print('unknown option: %s' % x); return 2
            else:
                args.append(x); i += 1
    except (IndexError, ValueError):
        print('option %s: value missing or wrong' % argv[i]); return 2
    if len(args) != 2:
        print('usage: python3 hilbert.py FILE.prf "goal" [--term-depth N] [--max N] [--imp S]'
              ' [--pl PATH_TO_PL] [--write OUT.prf] [--trace]'
              ' [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]'); return 2
    return recherche_preuve(args[0], args[1], '[*]', opts).code

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
