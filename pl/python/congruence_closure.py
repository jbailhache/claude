# Prototype: congruence closure, a decision procedure for equality between closed terms.
#
# The hypotheses are the CLOSED equations of the script: each axiom (definition "& name expr.") whose
# conclusion is L = R with no head lambda (an axiom ^x1 ... ^xn (L = R) is quantified: not used, it is listed
# as ignored). The goal is l = r. The program decides whether l = r follows from the hypotheses by
# reflexivity, symmetry, transitivity and congruence (if a = b and c = d then a c = b d): this is complete
# for closed equations (Nelson-Oppen, Downey-Sethi-Tarjan), so a "no" is definitive (relative to the closed
# equations of the script), unless a term contains a lambda (see below).
# Terms are curried applications (f a b is ((f a) b)): the congruence rule is the one of the application of
# proofs in the kernel (if p proves a = b and q proves c = d, then p q proves a c = b d). Terms are taken in
# beta-eta normal form; a lambda (also [*]) is an atom: no congruence under a binder, and no beta-reduction
# between classes (from u = [*], u a = a is not found): then a "no" is not definitive.
# Algorithm: union-find on the subterms of the hypotheses and of the goal, with for each class the list of
# the applications that use it, and a signature table (class of the function, class of the argument) ->
# application: when two classes merge, the applications that use the smaller one get a new signature, and
# two applications with the same signature are merged too (congruence), until a fixed point.
# Proofs (Nieuwenhuis-Oliveras, proof forest): each merge adds an edge between two terms, labelled with its
# reason, a hypothesis or a congruence between two applications. The edges form a forest; the proof of s = t
# follows the path from s to t: s ; e1 ; ... ; ek, where ei is the name of a hypothesis or, for a congruence
# between f1 x1 and f2 x2, the application (P f1 f2) (P x1 x2) of the proofs of f1 = f2 and x1 = x2 (a term
# is the proof of its own reflexivity). The generalized transitivity ";" chains the edges in either
# orientation; the leading s orients the chain from s to t (needed for the congruences).
# The proof is EXTERNAL to the kernel: it is checked again by faith.concl and, with --pl, by pl.
# Options: --pl PATH (also check with pl), --classes (print the classes with more than one term), --share
# (repeated sub-proofs defined once, as in equational_search.py), --write OUT.prf (the script followed by the
# goal and its proof). Exit code: 0 proof found and checked, 1 no proof (definitive), 2 goal or options not
# handled, 3 a check failed.
#
# ------------------------------------------------------------------------------------------------
#
# Prototype : cloture par congruence, procedure de decision de l'egalite entre termes clos.
# Les hypotheses sont les equations CLOSES du script : chaque axiome dont la conclusion est L = R sans
# lambda de tete (un axiome ^x1 ... ^xn (L = R) est quantifie : non utilise, liste comme ignore). Le but est
# l = r. Le programme decide si l = r decoule des hypotheses par reflexivite, symetrie, transitivite et
# congruence (si a = b et c = d alors a c = b d) : c'est complet pour les equations closes, donc un "non" est
# definitif (relativement aux equations closes du script), sauf si un terme contient une lambda (voir
# ci-dessous).
# Termes : applications curryfiees (f a b est ((f a) b)) : la congruence est celle de l'application des
# preuves dans le noyau (si p demontre a = b et q demontre c = d, p q demontre a c = b d). Termes en forme
# normale beta-eta ; une lambda (aussi [*]) est un atome : pas de congruence sous un lieur, ni de
# beta-reduction entre classes (de u = [*], u a = a n'est pas trouve) : alors un "non" n'est pas definitif.
# Algorithme : union-find sur les sous-termes des hypotheses et du but, avec pour chaque classe la liste des
# applications qui l'utilisent, et une table des signatures (classe de la fonction, classe de l'argument) ->
# application : quand deux classes fusionnent, les applications qui utilisent la plus petite recoivent une
# nouvelle signature, et deux applications de meme signature fusionnent aussi (congruence), jusqu'au point
# fixe.
# Preuves (Nieuwenhuis-Oliveras, foret de preuves) : chaque fusion ajoute une arete entre deux termes,
# etiquetee par sa raison, une hypothese ou une congruence entre deux applications. La preuve de s = t suit le
# chemin de s a t : s ; e1 ; ... ; ek, ou ei est le nom d'une hypothese ou, pour une congruence entre f1 x1
# et f2 x2, l'application (P f1 f2) (P x1 x2) des preuves de f1 = f2 et x1 = x2 (un terme est la preuve de
# sa propre reflexivite). La transitivite generalisee ";" enchaine les aretes dans les deux sens ; le s de
# tete oriente la chaine de s vers t (necessaire pour les congruences).
# La preuve est EXTERIEURE au noyau : reverifiee par faith.concl et, avec --pl, par pl.

import sys, re
from collections import deque
import faith
from faith import concl, nf, show
import backward_chaining as bc
import equational_search as eqs

PAS = 500   # bound on the normalization of the sides of an axiom (as bc.PAS_AXIOME)

class Cloture:
    """Congruence closure with a proof forest. Terms are faith tuples in normal form, interned as ids.
    ----
    Cloture par congruence avec foret de preuves ; termes internes (identifiants)."""
    def __init__(self):
        self.termes, self.ids = [], {}       # id -> term, term -> id
        self.app = {}                        # id of an application -> (id of the function, id of the argument)
        self.parent, self.membres, self.usages = [], [], []
        self.signatures = {}                 # (class of f, class of x) -> id of an application
        self.aretes = []                     # proof forest: id -> list of (id, reason)
        self.attente = deque()
        self.fusions = 0

    def terme(self, t):
        """Id of the term t (in normal form), with its subterms."""
        if t in self.ids:
            return self.ids[t]
        if t[0] == 'a':
            f, x = self.terme(t[1]), self.terme(t[2])
        i = len(self.termes)
        self.termes.append(t); self.ids[t] = i
        self.parent.append(i); self.membres.append([i]); self.usages.append([]); self.aretes.append([])
        if t[0] == 'a':
            self.app[i] = (f, x)
            for c in {self.trouve(f), self.trouve(x)}:
                self.usages[c].append(i)
            sig = (self.trouve(f), self.trouve(x))
            if sig in self.signatures:
                self.attente.append((i, self.signatures[sig], ('cong', i, self.signatures[sig])))
            else:
                self.signatures[sig] = i
        return i

    def trouve(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def egale(self, a, b, raison):
        """Adds the equation a = b (ids) with its reason, then propagates."""
        self.attente.append((a, b, raison))
        self.propage()

    def propage(self):
        while self.attente:
            a, b, raison = self.attente.popleft()
            ca, cb = self.trouve(a), self.trouve(b)
            if ca == cb:
                continue
            self.aretes[a].append((b, raison)); self.aretes[b].append((a, raison))
            self.fusions += 1
            if len(self.membres[ca]) < len(self.membres[cb]):
                ca, cb = cb, ca               # cb, the smaller class, goes into ca
            self.parent[cb] = ca
            self.membres[ca] += self.membres[cb]
            for u in self.usages[cb]:
                f, x = self.app[u]
                sig = (self.trouve(f), self.trouve(x))
                if sig in self.signatures and self.trouve(self.signatures[sig]) != self.trouve(u):
                    self.attente.append((u, self.signatures[sig], ('cong', u, self.signatures[sig])))
                elif sig not in self.signatures:
                    self.signatures[sig] = u
            self.usages[ca] += self.usages[cb]

    def chemin(self, a, b):
        """Path from a to b in the proof forest: list of (id, reason) after a, or None."""
        prec = {a: None}
        file = deque([a])
        while file:
            u = file.popleft()
            if u == b:
                break
            for v, raison in self.aretes[u]:
                if v not in prec:
                    prec[v] = (u, raison); file.append(v)
        if b not in prec:
            return None
        res = []
        while prec[b] is not None:
            u, raison = prec[b]
            res.append((b, raison)); b = u
        return res[::-1]

    def preuve(self, a, b, memo=None):
        """Proof (faith tuple) of termes[a] = termes[b], oriented from a to b."""
        if memo is None:
            memo = {}
        if (a, b) in memo:
            return memo[(a, b)]
        p = self.termes[a]                    # reflexivity of a, which also orients the chain
        for v, raison in self.chemin(a, b):
            if raison[0] == 'hyp':
                e = ('s', raison[1])
            else:
                u, w = raison[1], raison[2]
                if v == u:
                    u, w = w, u               # the edge goes from w... to v: orient from the previous term
                (f1, x1), (f2, x2) = self.app[u], self.app[w]
                e = ('a', self.preuve(f1, f2, memo), self.preuve(x1, x2, memo))
            p = ('semi', p, e)
        memo[(a, b)] = p
        return p

    def classes(self):
        """The classes with more than one term, each sorted by size then text."""
        res = {}
        for i in range(len(self.termes)):
            res.setdefault(self.trouve(i), []).append(show(self.termes[i]))
        cles = lambda s: (len(s), s)
        return sorted((sorted(c, key=cles) for c in res.values() if len(c) > 1), key=lambda c: cles(c[0]))

def normal(t):
    return nf(t, PAS)

def hypotheses(axiomes):
    """(closed equations (name, L, R), names of the axioms not used)."""
    eqs_, ignores = [], []
    for nom, t in axiomes:
        L, R = concl(t)
        try:
            L, R = normal(L), normal(R)
        except Exception:
            ignores.append(nom); continue
        if L == R or (L[0] == "l" and R[0] == "l"):
            ignores.append(nom); continue
        eqs_.append((nom, L, R))
    return eqs_, ignores

def options_defaut():
    return {'pl': None, 'classes': False, 'share': False, 'write': None, 'lemma': None, 'library': None,
            'generalize': []}

def main(argv):
    args, opts, i = [], options_defaut(), 0
    while i < len(argv):
        if argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--classes': opts['classes'] = True; i += 1
        elif argv[i] == '--share': opts['share'] = True; i += 1
        elif argv[i] == '--lemma': opts['lemma'] = argv[i + 1]; i += 2
        elif argv[i] == '--library': opts['library'] = argv[i + 1]; i += 2
        elif argv[i] == '--generalize': opts['generalize'] = [x for x in argv[i + 1].split(',') if x]; i += 2
        elif argv[i].startswith('--'):
            print('unknown option: %s' % argv[i]); return 2
        else: args.append(argv[i]); i += 1
    if len(args) != 3:
        print('usage: python3 congruence_closure.py FILE.prf "l" "r" [--pl PATH_TO_PL] [--classes] [--share] '
              '[--write OUT.prf] [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]'); return 2
    return recherche_preuve(*args, opts).code

def recherche_preuve(fichier, l_txt, r_txt, opts=None):
    """Decides l = r by congruence closure from the closed equations of the script; prints as the program
    and returns a bc.Resultat."""
    o = options_defaut()
    o.update(opts or {})
    opts, res = o, bc.Resultat()
    if opts['write'] and bc.os.path.exists(opts['write']) and bc.os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return res.fin(2)
    erreur = bc.prepare_bibliotheque(fichier, opts, l_txt, r_txt)
    if erreur:
        print(erreur); return res.fin(2)
    texte_script = bc.lit_script(fichier)
    try:
        axiomes = bc.lemmes_d_abord(bc.lire_axiomes(texte_script))
        bc.fige_bibliotheque()
        l, noms = bc.lire_but(l_txt)
        r, noms_r = bc.lire_but(r_txt)
    except bc.ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    if noms or noms_r:
        print('goal with variables: not handled (closed terms only)'); return res.fin(2)
    equations, res.ignores = hypotheses(axiomes)
    cc = Cloture()
    il, ir = cc.terme(l), cc.terme(r)
    for nom, L, R in equations:
        cc.egale(cc.terme(L), cc.terme(R), ('hyp', nom))
    cc.propage()
    pl_ = lambda n, mot: '%d %s%s' % (n, mot, '' if n == 1 else 's')
    info = '%s, %s, %s' % (pl_(len(cc.termes), 'term'), pl_(len(equations), 'hypothesis' if len(equations) == 1
                                                                    else 'hypothese'), pl_(cc.fusions, 'merge'))
    if opts['classes']:
        for c in cc.classes():
            print('class: ' + ' = '.join(c))
    if res.ignores:
        print('not used (not closed equations): ' + ', '.join(res.ignores))
    if cc.trouve(il) != cc.trouve(ir):
        if any(t[0] == 'l' for t in cc.termes):
            # a lambda is an atom: beta-reduction between classes (u = [*] gives u a = a) is not taken into account
            res.info = ('no proof found: the two sides are in different classes (%s; terms with lambdas: '
                        'not definitive)' % info)
            print(res.info)
            return res.fin(1)
        res.info = 'no proof: the two sides are in different classes (closure complete: %s)' % info
        print(res.info)
        return res.fin(1, True)
    preuve = show(cc.preuve(il, ir))
    chemin = cc.chemin(il, ir)
    print('proof (congruence closure, %d step%s; %s): %s' % (len(chemin), '' if len(chemin) == 1 else 's', info, preuve))
    print('  ' + show(l))
    for v, raison in chemin:
        print('  = %s   [%s]' % (show(cc.termes[v]), raison[1] if raison[0] == 'hyp' else 'congruence'))
    lemmes_txt = ''
    if opts['share']:
        (preuve,), texte = eqs.partage_preuves([preuve], set(re.findall(r'[A-Za-z0-9_]+', texte_script)))
        if texte:
            lemmes_txt = texte
            print('proof with shared sub-proofs: ' + preuve)
    code = 0 if bc.verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl'], lemmes_txt) else 3
    res.preuves, res.lemmes = [('', l_txt, r_txt, preuve)], lemmes_txt
    if opts['write'] and code == 0:
        if not bc.ecrit_script(fichier, opts['write'], '%s = %s' % (l_txt, r_txt), res.preuves, opts['pl'],
                               lemmes_txt, 'congruence_closure.py'):
            code = 3
    return res.fin(bc.lemme_si_demande(code, fichier, l_txt, r_txt, preuve, lemmes_txt, opts,
                                       'congruence_closure.py'), True)

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
