# Prototype: automatic proof search by backward chaining (approach 1).
#
# Accepted axioms (definitions "& name expr." of a script): expressions whose conclusion is
#     ^x1 ... ^xn (P1 (P2 (... (Pk C)))) = [*]
# (Horn clauses: proving C requires proving P1, ..., Pk; a fact is the case n = k = 0),
# and "guarded" clauses, with the equality inside the premises (encoding of D+T, scripts/axioms_clauses.prf):
#     ^x1 ... ^xn (P1 (P2 (... (Pk (C = [*])))))      (k >= 1, conclusion P1 (... C) = P1 (... [*]))
# Accepted goal: l = r with r equivalent to [*] (or to the value V of a value clause, see below).
# The proof built has the form  $(Q1 (Q2 (... (Qk l))) ; A t1 ... tn)  where Qi proves Pi = [*]
# (or A alone / $(A t1 ... tn) when k = 0); for a guarded clause
#     $(Q1 (... (Qk l)) ; A t1 ... tn ; Q1 (... (Qk [*])))
# It contains no "=" other than those of the axioms.
# The search is EXTERNAL to the kernel: the proof found is checked again by faith.concl
# and, with --pl, by pl-v15.
#
# Usage (from python/):
#   python3 backward_chaining.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--trace] [--max N] [--shortest] [--share] [--why] [--term-depth N] [--exclude S1,S2,...] [--forward P1,P2,... [--forward-max N]] [--write OUT.prf] [--id [--depth N]]
#   example: python3 backward_chaining.py ../scripts/grandparent-v9a.prf "grandparent allan charles"
# A goal may contain variables ?x: all answers are then listed, each with its proof
#   example: python3 backward_chaining.py axioms_famille.prf "ancestor allan ?x"
# With --shortest, each proof given is a shortest one (fewest axiom uses, then least depth)
# With --write OUT.prf, the input script followed by each goal and its proof is written to OUT.prf
# With --share, sub-proofs that would be written several times are defined once as lemmas (& lemma1 (...).)
# With --why, when there is no proof, the failed sub-goals are shown: for each axiom whose conclusion
# matches the goal, the premises that have no answer, explained in turn
# With --term-depth N (for function symbols), calls with terms deeper than N are generalized (no answer
# is lost) and answers deeper than N are discarded: the search always terminates; a "no" stays definitive
# unless answers were discarded
# With --exclude S1,S2,..., answers containing one of these symbols are discarded (a "no" is then
# no longer definitive): e.g. --exclude p2,p3,bot to search with p1 as the only atom
# With --forward P1,P2,... (point 8, combination with forward chaining), the predicates P1, P2, ... are
# first saturated by forward_chaining.py (same --term-depth, --exclude, --shortest), at most N facts each
# (--forward-max N, default 5000; beyond, the predicate is left to backward chaining); their calls are
# then looked up in these facts instead of being evaluated: ground calls always, calls with variables
# only with the complete fixed point (goal with variables, --shortest), since giving all the facts at
# once to a first-proof search multiplies the combinations. Same answers and proofs.
# Higher order: a variable in function position in a premise chain, as in MP of scripts/safe_logic.prf
#     ^p ^q (prop p (prop q (imp p q (p q))) = I)
# is read as a premise p followed by the conclusion q (premises prop p, prop q, imp p q, p); the
# premises of such a clause are solved in a chosen order (ground ones first, guards such as prop ?p
# last), their proofs staying in the order of the clause
#   example: python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot
# Value clauses: ^x1 ... ^xn (P1 (... (Pk C))) = V with V closed other than [*] (RPA of safe_logic.prf,
# ... = top, top undefined) prove C = V; a goal l = V is then accepted ("l" "top"). A premise Pi may be
# proved with such a value (Pi = V): the proof $(Q1 (... C) ; A t...) then concludes W1 (... (Wk C)) = VA
# where the Wi equal to [*] vanish, exactly as computed by the kernel: MP with p proved by RPA
# concludes top q = [*] (classical theorems keep the mark top)
#   example: python3 backward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3
#   example: python3 backward_chaining.py ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --exclude p2,p3
#
# From Python: recherche_preuve(file, l, r, opts) does what the command line does (same output) and returns
# a bc.Resultat (code, etat 'proof'/'no'/'not_found'/'not_handled'/'check_failed', info, preuves, lemmes,
# ignores: axioms the method does not use), so that another program can chain the search programs.
# ------------------------------------------------------------------------------------------------
#
# Prototype : recherche automatique de preuve par chainage arriere (approche 1).
#
# Axiomes acceptes (definitions "& nom expr." d'un script) : expressions dont la conclusion est
#     ^x1 ... ^xn (P1 (P2 (... (Pk C)))) = [*]
# (clauses de Horn : prouver C demande de prouver P1, ..., Pk ; un fait est le cas n = k = 0),
# et clauses "gardees", l'egalite etant a l'interieur des premisses (encodage de D+T, scripts/axioms_clauses.prf) :
#     ^x1 ... ^xn (P1 (P2 (... (Pk (C = [*])))))      (k >= 1, conclusion P1 (... C) = P1 (... [*]))
# But accepte : l = r avec r equivalent a [*] (ou a la valeur V d'une clause de valeur, voir plus bas).
# La preuve construite a la forme  $(Q1 (Q2 (... (Qk l))) ; A t1 ... tn)  ou Qi prouve Pi = [*]
# (ou A seul / $(A t1 ... tn) quand k = 0) ; pour une clause gardee
#     $(Q1 (... (Qk l)) ; A t1 ... tn ; Q1 (... (Qk [*])))
# Elle ne contient pas d'autre "=" que ceux des axiomes.
# La recherche est EXTERIEURE au noyau : la preuve trouvee est reverifiee par faith.concl
# et, avec --pl, par pl-v15.
#
# Utilisation (depuis python/) :
#   python3 backward_chaining.py FICHIER.prf "l" ["r"] [--pl CHEMIN_DE_PL] [--trace] [--max N] [--shortest] [--share] [--why] [--term-depth N] [--exclude S1,S2,...] [--forward P1,P2,... [--forward-max N]] [--write SORTIE.prf] [--id [--depth N]]
#   exemple : python3 backward_chaining.py ../scripts/grandparent-v9a.prf "grandparent allan charles"
# Un but peut contenir des variables ?x : toutes les reponses sont alors listees, chacune avec sa preuve
#   exemple : python3 backward_chaining.py axioms_famille.prf "ancestor allan ?x"
# Avec --shortest, chaque preuve donnee est l'une des plus courtes (le moins d'axiomes, puis le moins profonde)
# Avec --write SORTIE.prf, le script d'entree suivi de chaque but et de sa preuve est ecrit dans SORTIE.prf
# Avec --share, les sous-preuves qui seraient ecrites plusieurs fois sont definies une fois (& lemma1 (...).)
# Avec --why, quand il n'y a pas de preuve, les sous-buts en echec sont affiches : pour chaque axiome dont
# la conclusion correspond au but, les premisses sans reponse, expliquees a leur tour
# Avec --term-depth N (symboles de fonction), les appels dont les termes depassent la profondeur N sont
# generalises (aucune reponse perdue) et les reponses plus profondes sont ecartees : la recherche termine
# toujours ; un "non" reste definitif sauf si des reponses ont ete ecartees
# Avec --exclude S1,S2,..., les reponses contenant l'un de ces symboles sont ecartees (un "non" n'est
# alors plus definitif) : par exemple --exclude p2,p3,bot pour chercher avec p1 pour seul atome
# Avec --forward P1,P2,... (point 8, combinaison avec le chainage avant), les predicats P1, P2, ... sont
# d'abord satures par forward_chaining.py (memes --term-depth, --exclude, --shortest), N faits au plus
# chacun (--forward-max N, 5000 par defaut ; au-dela, le predicat reste en chainage arriere) ; leurs
# appels sont alors consultes dans ces faits au lieu d'etre evalues : les appels clos toujours, les appels
# avec variables seulement avec le point fixe complet (but avec variables, --shortest), car donner d'un
# coup tous les faits a une recherche de la premiere preuve multiplie les combinaisons. Memes reponses et
# memes preuves.
# Ordre superieur : une variable en position de fonction dans la chaine des premisses, comme dans MP
# de scripts/safe_logic.prf
#     ^p ^q (prop p (prop q (imp p q (p q))) = I)
# se lit comme une premisse p suivie de la conclusion q (premisses prop p, prop q, imp p q, p) ; les
# premisses d'une telle clause sont resolues dans un ordre choisi (d'abord celles sans variable, les
# gardes comme prop ?p en dernier), leurs preuves restant dans l'ordre de la clause
#   exemple : python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot
# Clauses de valeur : ^x1 ... ^xn (P1 (... (Pk C))) = V avec V clos autre que [*] (RPA de safe_logic.prf,
# ... = top, top non defini) prouvent C = V ; un but l = V est alors accepte ("l" "top"). Une premisse Pi
# peut etre prouvee avec une telle valeur (Pi = V) : la preuve $(Q1 (... C) ; A t...) conclut alors
# W1 (... (Wk C)) = VA ou les Wi egaux a [*] disparaissent, exactement comme le calcule le noyau : MP avec
# p prouve par RPA conclut top q = [*] (les theoremes classiques gardent la marque top)
#   exemple : python3 backward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3
#   exemple : python3 backward_chaining.py ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --exclude p2,p3
# Depuis Python : recherche_preuve(fichier, l, r, opts) fait ce que fait la ligne de commande (meme sortie)
# et renvoie un bc.Resultat (code, etat 'proof'/'no'/'not_found'/'not_handled'/'check_failed', info,
# preuves, lemmes, ignores : axiomes non utilises par la methode), pour enchainer les programmes de recherche.
import sys, re, subprocess, tempfile, os
import faith
from faith import parse, concl, equiv, nf, show

IDENT = ('l', ('v', 1))     # [*]

# ---------------------------------------------------------------- lecture des axiomes
class ErreurLecture(Exception):
    """Definition ou but illisible (parentheses non equilibrees, par exemple)."""

def lire_axiomes(texte):
    """Lit les definitions '& nom expr.' ; renvoie la liste (nom, terme). ErreurLecture si une
    definition est illisible."""
    texte = re.sub(r'#[^\n]*', '', texte)
    axiomes = []
    for enonce in texte.split('.'):
        enonce = enonce.strip()
        m = re.match(r'[&{]\s*([A-Za-z_][A-Za-z0-9_]*)\s+(.*)$', enonce, re.S)
        if not m:
            continue
        nom, corps = m.group(1), m.group(2)
        try:
            t = parse(corps)
        except Exception:
            raise ErreurLecture('definition %s cannot be read (unbalanced parentheses?): %s'
                                % (nom, ' '.join(corps.split())))
        faith.macros[nom] = t
        axiomes.append((nom, t))
    return axiomes

# Normalisation des cotes d'un axiome bornee (les axiomes des scripts en demandent au plus 3 etapes) :
# sans forme normale (point fixe Y, comme c = Y [imp * false] dans contrad-v12.prf), l'axiome est ignore
# au lieu de bloquer la lecture (200000 etapes sur un terme qui grandit : sans fin en pratique).
PAS_AXIOME = 500
SANS_FORME_NORMALE = []   # noms des axiomes ignores pour cette raison
PAS_BUT = 500             # meme borne pour la normalisation du but (lire_but)

def nf_axiome(nom, t, normalise=nf):
    """Forme normale d'un cote de l'axiome nom, ou None (nom note dans SANS_FORME_NORMALE)."""
    try:
        return normalise(t, PAS_AXIOME)
    except Exception:
        if nom not in SANS_FORME_NORMALE:
            SANS_FORME_NORMALE.append(nom)
        return None

VALEURS = {}      # nom d'une clause de valeur ^x… (P1 (… C)) = V (V clos, autre que [*]) -> V
VALS = []         # les valeurs V de ces clauses

def deballe(g):
    """Un but est C (sous-entendu C = [*]) ou ('eq', C, V) : renvoie (C, V)."""
    return (g[1], g[2]) if g[0] == 'eq' else (g, IDENT)

def emballe(c, v):
    return c if v == IDENT else ('eq', c, v)

GARDEES = set()   # noms des clauses gardees ^x… (P1 (… (Pk (C = [*])))) (egalite a l'interieur)

STYLE_NOYAU = []   # axiomes ignores parce qu'un terme lambda (comme [*]) est dans la clause

def contient_lambda(t):
    if t[0] == 'l':
        return True
    return t[0] not in ('v', 's', '?') and any(contient_lambda(u) for u in t[1:])

def ordre_superieur(t, dans_argument=False):
    """t (corps d'un axiome ou but) demande-t-il --higher-order ? Une variable appliquee a l'interieur d'un
    argument (cons (f t) h ; pas en tete d'une premisse, comme p q dans MP de safe_logic.prf), ou une lambda
    qui contient une variable (all (^x (and (P x) (Q x)))). Une lambda close ([*], une definition) est une
    constante pour le premier ordre."""
    if t[0] in ('v', 's', '?'):
        return False
    if t[0] == 'l':
        return apparait_var(t)
    if t[0] == 'a':
        h, args = epine(t)
        if h[0] == '?' and dans_argument:
            return True
        if h[0] == 'l' and apparait_var(h):
            return True
        rigide = h[0] == 's'
        return any(ordre_superieur(a, dans_argument or rigide) for a in args)
    return any(ordre_superieur(u, dans_argument) for u in t[1:])

def clause_ordre_superieur(corps):
    """Comme ordre_superieur pour le corps P1 (P2 (... C)) d'une clause : chaque premisse Pi et la
    conclusion C (le dernier argument d'une premisse est la suite de la clause, pas un argument)."""
    t = corps
    while t[0] == 'a':
        if ordre_superieur(t[1]):
            return True
        t = t[2]
    return ordre_superieur(t)

def contient_ident(t):
    if t == IDENT:
        return True
    return t[0] not in ('v', 's', '?') and any(contient_ident(u) for u in t[1:])

def en_clause(nom, t):
    """Comme en_clause_brute, mais None si un terme lambda (comme [*]) est dans la clause : axiome ecrit
    pour le noyau, comme MP (imp [*] = [*]) de lob.prf, lu sinon comme le fait inutile imp [*] ; le
    noyau s'en sert par substitution en contexte (imp p q = [*], p = [*] donnent imp [*] q = [*], soit
    q = [*]), ce que les chainages ne font pas. Ignore, il empeche un "non" definitif de prove.py (il y
    est une equation)."""
    c = en_clause_brute(nom, t)
    # une conclusion qui est elle-meme une lambda (& I [*]., ^x (mul x e = x)) ne gene pas : elle ne
    # s'unifie avec aucun but ; seule une lambda sous une application (imp [*]) donne un fait trompeur
    if c is not None and c[2][0] != 'l' and (contient_ident(c[2]) if ORDRE_SUP[0] else contient_lambda(c[2])):
        if nom not in STYLE_NOYAU:
            STYLE_NOYAU.append(nom)
        return None
    return c

def raison_ignore(nom):
    """Message d'un axiome qui n'est pas une clause."""
    if nom in STYLE_NOYAU:
        return 'axiom ignored (a lambda term such as [*] in the clause, as in imp [*] = [*]): ' + nom
    return 'axiom ignored (not of the form ... = [*], ... = V with V closed, or ... (C = [*])): ' + nom

def en_clause_brute(nom, t):
    """Transforme un axiome en clause (nom, n, corps) ou renvoie None s'il n'a pas la forme voulue.
    Les variables liees par les n lambdas de tete deviennent ('?', i) (x1 -> 0, ..., xn -> n-1).
    Clause gardee ^x… (P1 (… (Pk (C = [*])))) : sa conclusion est P1 (… (Pk C)) = P1 (… (Pk [*])) ;
    on renvoie (nom, n, corps, k) avec corps = P1 (… (Pk C)), seule decomposition permise : k premisses."""
    L, R = concl(t)
    L, R = nf_axiome(nom, L), nf_axiome(nom, R)
    if L is None or R is None:
        return None                   # sans forme normale : ignore
    n = 0
    while L[0] == 'l' and R[0] == 'l' and R != IDENT:
        L, R, n = L[1], R[1], n + 1
    if R == IDENT:
        return (nom, n, vers_logique(L, n, 0))
    V = vers_logique(R, n, 0)
    if R[0] not in ('l', 'eq', 'semi', 'dol') and not apparait_var(V):
        # clause de valeur ^x… (P1 (… C)) = V, V terme clos (RPA de safe_logic.prf : … = top)
        VALEURS[nom] = R
        if R not in VALS:
            VALS.append(R)
        return (nom, n, vers_logique(L, n, 0))
    l, r, k = L, R, 0
    while l[0] == 'a' and r[0] == 'a' and l[1] == r[1]:
        l, r, k = l[2], r[2], k + 1
    if k == 0 or r != IDENT or l == IDENT:
        return None
    GARDEES.add(nom)
    return (nom, n, vers_logique(L, n, 0), k)

def vers_logique(t, n, prof):
    """Remplace les indices de De Bruijn des n variables de tete par des variables logiques."""
    if t[0] == 'v':
        k = t[1] - prof
        return ('?', n - k) if 1 <= k <= n else t
    if t[0] == 's':
        return t
    if t[0] == 'l':
        return ('l', vers_logique(t[1], n, prof + 1))
    return (t[0],) + tuple(vers_logique(u, n, prof) for u in t[1:])

def queues(corps):
    """Decompositions corps = P1 (P2 (... (Pk C))) : liste de ([P1..Pk], C). Une variable en position de
    fonction (MP de safe_logic.prf : prop p (prop q (imp p q (p q)))) se lit comme une premisse :
    premisses prop p, prop q, imp p q, p et conclusion q ; ?p ?q n'est jamais une conclusion."""
    res, premisses, t = [], [], corps
    while True:
        if t[0] == '?':
            # conclusion variable seulement derriere une premisse variable (?p ?q : premisse ?p,
            # conclusion ?q) et si elle apparait dans une premisse ; ancestor x y n'est pas decoupe
            ok = (bool(premisses) and premisses[-1][0] == '?'
                  and any(apparait(t[1], p, {}) for p in premisses))
        else:
            # une variable en tete (?p ?q) s'unifierait avec n'importe quelle application : on la lit
            # comme une premisse ?p suivie de la conclusion ?q, pas comme une conclusion
            # (--higher-order : ?f t... peut conclure, ?f := une lambda ; essai hors motif, incomplet)
            ok = epine(t)[0][0] != '?' or (ORDRE_SUP[0] and t[0] == 'a')
        if ok:
            res.append((list(premisses), t))
        if t[0] != 'a':
            return res
        premisses.append(t[1])
        t = t[2]

# ---------------------------------------------------------------- index des clauses
def signature(t):
    """(symbole de tete, nombre d'arguments, premier argument s'il est un symbole) ; None si la tete
    n'est pas un symbole (variable, abstraction...)."""
    args = []
    while t[0] == 'a':
        args.append(t[2]); t = t[1]
    if t[0] != 's':
        return None
    premier = args[-1] if args and args[-1][0] == 's' else None
    return (t[1], len(args), premier)

class Index:
    """Les conclusions possibles C de toutes les clauses (une par decomposition P1 (... (Pk C))),
    avec leurs premisses, calculees une fois et indexees par symbole de tete, nombre d'arguments et
    premier argument. candidats(but) les donne dans l'ordre d'origine (clauses, puis decompositions),
    les conclusions variables en dernier : l'index ne change ni l'ordre des essais ni donc les preuves
    trouvees."""
    def __init__(self, clauses):
        self.entrees = []           # (position, nom, n, premisses, C)
        self.generiques = []        # entrees dont la conclusion n'a pas de symbole en tete
        self.par_tete = {}          # (symbole, arite) -> entrees
        self.par_premier = {}       # (symbole, arite, premier argument) -> entrees compatibles
        for clause in clauses:
            nom, n, corps = clause[:3]
            k = clause[3] if len(clause) > 3 else None     # clause gardee : k premisses exactement
            for premisses, c in queues(corps):
                if k is not None and len(premisses) != k:
                    continue
                # une conclusion variable (MP de safe_logic.prf) convient a tout but : essayee apres
                # les autres, sinon ses appels toujours nouveaux passent avant un axiome direct (AK)
                e = (len(self.entrees) + (10 ** 9 if c[0] == '?' else 0), nom, n, premisses, c)
                self.entrees.append(e)
                sig = signature(c)
                if sig is None:
                    self.generiques.append(e)
                else:
                    self.par_tete.setdefault(sig[:2], []).append((e, sig[2]))
        self.entrees.sort()
        self.cache = {}

    def candidats(self, but):
        but = deballe(but)[0]
        if VALS and but[0] == 'a' and but[1] in VALS:
            return self.entrees     # V C : la conclusion de la clause peut etre C (premisse de valeur V)
        sig = signature(but)
        if sig is None:
            return self.entrees
        if sig in self.cache:
            return self.cache[sig]
        liste = [e for e, premier in self.par_tete.get(sig[:2], [])
                 if premier is None or sig[2] is None or premier == sig[2]]
        if self.generiques:
            liste = sorted(liste + self.generiques)
        self.cache[sig] = liste
        return liste

def essais(entree, but, base, s):
    """Les facons d'utiliser une entree de l'index pour le but : (substitution, premisses a prouver,
    conclusion). Une premisse Pi peut etre prouvee avec la valeur [*] ou une valeur V de VALS (Pi = V) ;
    la preuve $(Q1 (… C) ; A t…) conclut alors W1 (… (Wk C)) = VA ou les Wi = [*] disparaissent :
    le but (C', V') convient si V' = VA et C' = W1 (… (Wk C)) (les Wi autres que [*] sont "peles")."""
    _, nom, n, premisses, c = entree
    g, v = deballe(but)
    if VALEURS.get(nom, IDENT) != v:
        return
    c = renomme(c, base)
    ps = [renomme(p, base) for p in premisses]
    vals = [IDENT] + VALS if VALS and nom not in GARDEES else [IDENT]
    def pelures(t, i):
        if i == len(ps):
            yield [], t
            return
        for w in vals:
            if w == IDENT:
                reste = t
            else:
                t2 = marche(t, s)
                if t2[0] != 'a' or resout(t2[1], s) != w:
                    continue
                reste = t2[2]
            for ws, r in pelures(reste, i + 1):
                yield [w] + ws, r
    for ws, r in pelures(g, 0):
        s1 = unifie(c, r, s)
        if s1 is not None:
            yield s1, [emballe(p, w) for p, w in zip(ps, ws)], c

# ---------------------------------------------------------------- unification (premier ordre)
def renomme(t, base):
    if t[0] == '?':
        return ('?', t[1] + base)
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(renomme(u, base) for u in t[1:])

def marche(t, s):
    while t[0] == '?' and t[1] in s:
        t = s[t[1]]
    return t

def apparait(v, t, s):
    t = marche(t, s)
    if t[0] == '?':
        return t[1] == v
    if t[0] in ('v', 's'):
        return False
    return any(apparait(v, u, s) for u in t[1:])

def unifie(a, b, s):
    """Renvoie la substitution etendue (nouveau dictionnaire) ou None."""
    if ORDRE_SUP[0]:
        return unifie_os(a, b, s)
    a, b = marche(a, s), marche(b, s)
    if a == b:
        return s
    if a[0] == '?':
        if apparait(a[1], b, s):
            return None
        s2 = dict(s); s2[a[1]] = b; return s2
    if b[0] == '?':
        return unifie(b, a, s)
    if a[0] != b[0] or a[0] in ('v', 's'):
        return None
    for u, v in zip(a[1:], b[1:]):
        s = unifie(u, v, s)
        if s is None:
            return None
    return s

def resout(t, s):
    if ORDRE_SUP[0]:
        return resout_os(t, s)
    return resout_po(t, s)

def resout_po(t, s):
    t = marche(t, s)
    if t[0] in ('?', 'v', 's'):
        return t
    return (t[0],) + tuple(resout_po(u, s) for u in t[1:])

# ---------------------------------------------------------------- ordre superieur (--higher-order)
# Unification des motifs de Miller, avec beta-reduction apres substitution. Les termes sont en indices de
# De Bruijn ('v', i), i >= 1 ; une variable logique ('?', n) ne recoit jamais un terme contenant un indice
# libre (elle est close pour les lieurs du terme). Sous k lieurs, un motif est ?F x1 ... xn, xi indices
# distincts des k lieurs locaux : ?F =?= t a pour solution la plus generale ?F := ^x1 ... ^xn t (les xi
# deviennent les nouveaux lieurs ; un autre indice local dans t : pas de solution, ou elagage necessaire
# sous une variable : cas non traite, marque INCOMPLET). Lambda contre non-lambda : eta-dilatation. Hors
# motif (?F applique a autre chose que des indices locaux distincts) : unification du premier ordre sur la
# structure de l'application, comme sans l'option (MP de safe_logic.prf : ?p ?q), marquee INCOMPLET (les
# autres solutions, comme ?F := ^x t, sont perdues). Une conclusion de clause ?f t... est permise. Les termes resolus sont en forme normale beta-eta (resout_os), comme les buts et les axiomes.
# Le "non" n'est plus definitif si un cas incomplet a ete rencontre (INCOMPLET).
ORDRE_SUP = [False]
INCOMPLET = [False]
PAS_OS = 100000                 # etapes de beta-reduction au plus par normalisation
FRAIS_OS = [10 ** 9]            # variables creees par l'unification (elagage) : au-dela des autres

class SansFormeNormale(Exception):
    pass

def decale(t, d, c=0):
    """Ajoute d aux indices libres de t (superieurs a c)."""
    k = t[0]
    if k == 'v':
        return ('v', t[1] + d) if t[1] > c else t
    if k in ('s', '?'):
        return t
    if k == 'l':
        return ('l', decale(t[1], d, c + 1))
    return (k,) + tuple(decale(u, d, c) for u in t[1:])

def substitue(t, j, u):
    """t avec u a la place de l'indice j (u vu au niveau du lieur supprime) ; indices > j diminues de 1."""
    k = t[0]
    if k == 'v':
        i = t[1]
        if i == j:
            return decale(u, j - 1) if j > 1 else u
        return ('v', i - 1) if i > j else t
    if k in ('s', '?'):
        return t
    if k == 'l':
        return ('l', substitue(t[1], j + 1, u))
    return (k,) + tuple(substitue(x, j, u) for x in t[1:])

def libre(t, j):
    """L'indice j est-il libre dans t ?"""
    k = t[0]
    if k == 'v':
        return t[1] == j
    if k in ('s', '?'):
        return False
    if k == 'l':
        return libre(t[1], j + 1)
    return any(libre(u, j) for u in t[1:])

def contient_l(t):
    if t[0] == 'l':
        return True
    return t[0] not in ('v', 's', '?') and any(contient_l(u) for u in t[1:])

def nf_os(t, pas=None):
    """Forme normale beta-eta (ordre normal) ; SansFormeNormale au-dela de PAS_OS etapes."""
    if pas is None:
        if not contient_l(t):
            return t
        pas = [PAS_OS]
    k = t[0]
    if k == 'a':
        f = nf_os(t[1], pas)
        if f[0] == 'l':
            pas[0] -= 1
            if pas[0] < 0:
                raise SansFormeNormale()
            return nf_os(substitue(f[1], 1, t[2]), pas)
        return ('a', f, nf_os(t[2], pas))
    if k == 'l':
        b = nf_os(t[1], pas)
        if b[0] == 'a' and b[2] == ('v', 1) and not libre(b[1], 1):
            return decale(b[1], -1)              # eta
        return ('l', b)
    if k in ('v', 's', '?'):
        return t
    return (k,) + tuple(nf_os(u, pas) for u in t[1:])

def resout_os(t, s):
    t2 = resout_po(t, s)
    try:
        return nf_os(t2)
    except SansFormeNormale:
        INCOMPLET[0] = True
        return t2

def tete_os(t, s):
    """t avec sa tete resolue : tant que la tete est une variable liee, elle est remplacee et le terme
    beta-reduit (forme normale de tete suffisante pour comparer les tetes)."""
    while True:
        h, args = epine(t)
        if h[0] != '?' or h[1] not in s:
            return t
        u = recompose(s[h[1]], args)
        t = nf_os(u) if args and s[h[1]][0] == 'l' else u

def motif(args, k):
    """Les arguments sont-ils des indices distincts des k lieurs locaux ? Renvoie leurs numeros ou None."""
    vus = []
    for a in args:
        if a[0] != 'v' or a[1] > k or a[1] in vus:
            return None
        vus.append(a[1])
    return vus

def abstrait_motif(t, vus, k, F):
    """Corps de la solution ^x1 ... ^xn t de ?F x1 ... xn =?= t (t resolu, sous k lieurs locaux) : les
    indices locaux de vus deviennent les n nouveaux lieurs ; None si un autre indice local apparait ou si
    ?F apparait (test d'occurrence)."""
    n = len(vus)
    def va(u, c, sous_var):
        kk = u[0]
        if kk == 'v':
            i = u[1]
            if i <= c:
                return u                          # lie dans t
            j = i - c                             # lieur local j (1 = le plus proche)
            if j in vus:
                return ('v', c + n - vus.index(j))
            if sous_var:
                INCOMPLET[0] = True               # elagage necessaire : non traite
            return None
        if kk == 's':
            return u
        if kk == '?':
            if u[1] == F:
                if sous_var:
                    INCOMPLET[0] = True
                return None
            return u
        if kk == 'l':
            b = va(u[1], c + 1, sous_var)
            return None if b is None else ('l', b)
        if kk == 'a':
            sv = sous_var or epine(u)[0][0] == '?'
            f = va(u[1], c, sous_var)
            if f is None:
                return None
            x = va(u[2], c, sv)
            return None if x is None else ('a', f, x)
        parts = [va(x, c, sous_var) for x in u[1:]]
        return None if any(x is None for x in parts) else (kk,) + tuple(parts)
    return va(t, 0, False)

def lie(F, n, corps, s):
    sol = corps
    for _ in range(n):
        sol = ('l', sol)
    try:
        sol = nf_os(sol)
    except SansFormeNormale:
        INCOMPLET[0] = True
        return None
    s2 = dict(s); s2[F] = sol
    return s2

def flexible(F, vus, t, s, k):
    """?F x1 ... xn (motif, vus) =?= t sous k lieurs locaux."""
    h, args = epine(t)
    if h[0] == '?':
        vus2 = motif(args, k)
        if h[1] == F:
            if vus2 == vus:
                return s
            if vus2 is None:
                INCOMPLET[0] = True; return None
            # elagage : ?F x... = ?F y... -> ?F := ^... ?H (positions egales)
            H = FRAIS_OS[0]; FRAIS_OS[0] += 1
            n = len(vus)
            garde = [('v', n - p) for p in range(n) if vus[p] == vus2[p]]
            return lie(F, n, recompose(('?', H), garde), s)
        if vus2 is not None and not set(vus2) <= set(vus):
            # ?F x... = ?G y... avec des y hors des x : ?F := ^x... ?H z..., ?G := ^y... ?H z... (z commun)
            H = FRAIS_OS[0]; FRAIS_OS[0] += 1
            commun = [j for j in vus if j in vus2]
            n, m = len(vus), len(vus2)
            s = lie(F, n, recompose(('?', H), [('v', n - vus.index(j)) for j in commun]), s)
            return None if s is None else lie(h[1], m, recompose(('?', H), [('v', m - vus2.index(j)) for j in commun]), s)
    corps = abstrait_motif(resout_os(t, s), vus, k, F)
    if corps is None:
        return None
    return lie(F, len(vus), corps, s)

def unifie_os(a, b, s, k=0):
    """Unification d'ordre superieur (motifs de Miller) de a et b sous k lieurs locaux."""
    try:
        a, b = tete_os(a, s), tete_os(b, s)
    except SansFormeNormale:
        INCOMPLET[0] = True
        return None
    if a == b:
        return s
    if a[0] == 'l' and b[0] == 'l':
        return unifie_os(a[1], b[1], s, k + 1)
    if a[0] == 'l':
        return unifie_os(a[1], ('a', decale(b, 1), ('v', 1)), s, k + 1)
    if b[0] == 'l':
        return unifie_os(('a', decale(a, 1), ('v', 1)), b[1], s, k + 1)
    ha, aa = epine(a)
    hb, ab = epine(b)
    for (h, args, t) in ((ha, aa, b), (hb, ab, a)):
        if h[0] == '?':
            vus = motif(args, k)
            if vus is not None:
                return flexible(h[1], vus, t, s, k)
    if ha[0] == '?' or hb[0] == '?':
        # hors motif : structure de l'application (premier ordre) ; d'autres solutions (?F := ^x t,
        # projections) sont perdues : le "non" n'est plus definitif
        INCOMPLET[0] = True
        if a[0] == 'a' and b[0] == 'a':
            s = unifie_os(a[1], b[1], s, k)
            return None if s is None else unifie_os(a[2], b[2], s, k)
        return None
    if a[0] != b[0] or a[0] in ('v', 's'):
        return None
    for u, v in zip(a[1:], b[1:]):
        s = unifie_os(u, v, s, k)
        if s is None:
            return None
    return s

def canonique(t, noms):
    """Renomme les variables dans l'ordre d'apparition (0, 1, ...) en completant le dictionnaire noms :
    deux termes egaux au renommage pres ont la meme forme canonique."""
    if t[0] == '?':
        return ('?', noms.setdefault(t[1], len(noms)))
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(canonique(u, noms) for u in t[1:])

def sans_variables(t, libre):
    """Remplace les variables logiques : par le symbole ?n si libre is None, sinon par le terme libre."""
    if t[0] == '?':
        return ('s', '?%d' % t[1]) if libre is None else libre
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(sans_variables(u, libre) for u in t[1:])

# ---------------------------------------------------------------- chainage arriere
class Recherche:
    def __init__(self, clauses, trace=False):
        self.clauses = clauses
        self.index = Index(clauses)
        self.trace = trace
        self.compteur = 0          # pour renommer les variables des clauses
        self.limite_atteinte = False
        self.noeuds = 0

    def prouve(self, but, s, prof, ancetres):
        """Generateur de (substitution, arbre de preuve) pour le but (terme sans '=')."""
        self.noeuds += 1
        b = resout(but, s)
        # Boucle : le meme but (identique, variables comprises) est deja en cours de preuve.
        # On ne coupe PAS les buts egaux seulement au renommage des variables pres :
        # avec une regle recursive a gauche, cela perdrait des preuves.
        if b in ancetres:
            return
        if prof == 0:
            self.limite_atteinte = True
            return
        if self.trace:
            print('  ' * len(ancetres) + 'goal: ' + show(sans_variables(b, None)))
        for e in self.index.candidats(b):
            nom, n = e[1], e[2]
            base = self.compteur; self.compteur += n
            for s1, premisses, c in essais(e, b, base, s):
                for s2, preuves in self.prouve_tout(premisses, s1, prof - 1, ancetres + [b]):
                    yield s2, (nom, [('?', base + i) for i in range(n)], preuves, c)

    def prouve_tout(self, buts, s, prof, ancetres):
        if not buts:
            yield s, []
            return
        for s1, p in self.prouve(buts[0], s, prof, ancetres):
            for s2, ps in self.prouve_tout(buts[1:], s1, prof, ancetres):
                yield s2, [p] + ps

# ---------------------------------------------------------------- profondeur des termes (--term-depth)
def epine(t):
    """t = h a1 ... an : renvoie (h, [a1, ..., an])."""
    args = []
    while t[0] == 'a':
        args.append(t[2]); t = t[1]
    return t, args[::-1]

def recompose(h, args):
    for a in args:
        h = ('a', h, a)
    return h

def prof_terme(t):
    """Profondeur d'un terme : 1 pour un symbole ou une variable, 1 + celle du plus profond argument."""
    h, args = epine(t)
    sous = [prof_terme(a) for a in args] + ([prof_terme(h[1])] if h[0] == 'l' else [])
    return 1 + max(sous or [0])

def prof_but(t):
    """Profondeur d'un but : celle de son argument le plus profond (le symbole de tete ne compte pas)."""
    t = deballe(t)[0]
    return max([prof_terme(a) for a in epine(t)[1]] or [0])

def abstrait(t, d, frais, k=0):
    """Generalise t en un terme de profondeur au plus d : les sous-termes qui depasseraient sont
    remplaces par des variables fraiches. Sous k lieurs (--higher-order), un sous-terme contenant des
    indices locaux devient le motif ?G x... (une variable seule ne peut pas les contenir)."""
    h, args = epine(t)
    if not args and h[0] != 'l' and d >= 1:
        return t                      # symbole ou variable : profondeur 1
    if d <= 1:
        locaux = [j for j in range(1, k + 1) if libre(t, j)]
        return recompose(('?', frais(1)), [('v', j) for j in locaux])
    if h[0] == 'l':
        h = ('l', abstrait(h[1], d - 1, frais, k + 1))
    return recompose(h, [abstrait(a, d - 1, frais, k) for a in args])

# ---------------------------------------------------------------- tabulation
def map_arbre(f, arbre):
    """Applique f a tous les termes d'un arbre de preuve (nom, arguments, sous-preuves, but)."""
    nom, args, preuves, but = arbre
    return (nom, [f(a) for a in args], [map_arbre(f, p) for p in preuves], f(but))

def priorite(g):
    """Ordre de resolution des premisses d'une clause d'ordre superieur (la plus petite d'abord, a
    egalite l'ordre de la clause) : les premisses sans variable (simples verifications), puis les
    autres, et en dernier une variable seule ou un symbole applique seulement a des variables libres.
    Dans MP de safe_logic.prf, imp ?p q passe ainsi avant la garde prop ?p, qui enumererait toutes
    les propositions."""
    if not apparait_var(g):
        return 0
    h, args = epine(deballe(g)[0])
    return 2 if h[0] == '?' or all(a[0] == '?' for a in args) else 1

def apparait_var(t):
    if t[0] == '?':
        return True
    if t[0] in ('v', 's'):
        return False
    return any(apparait_var(u) for u in t[1:])

def contient(t, symboles_):
    if t[0] == 's':
        return t[1] in symboles_
    if t[0] in ('v', '?'):
        return False
    return any(contient(u, symboles_) for u in t[1:])

class Trouve(Exception):
    """Levee quand le but de Tabulation.cherche recoit sa premiere reponse."""

class Tabulation:
    """Chainage arriere avec tabulation (calcul de point fixe par passes successives).
    Chaque appel (sous-but, au renommage des variables pres) a une table de reponses, chacune avec
    sa preuve. Un appel deja evalue pendant la passe en cours renvoie les reponses deja connues au
    lieu d'etre relance : il n'y a donc pas de boucle infinie. On recommence des passes tant qu'une
    nouvelle reponse ou un nouvel appel apparait. Sans symbole de fonction, le nombre d'appels et de
    reponses est fini : la recherche termine toujours, et l'absence de reponse est un "non" definitif."""
    def __init__(self, clauses, max_reponses=100000, trace=False, court=False, prof_termes=None,
                 exclus=frozenset()):
        self.clauses = clauses
        # --term-depth : les appels plus profonds sont generalises (cela ne perd aucune reponse) et les
        # reponses plus profondes sont ecartees (cela peut en perdre : le "non" n'est plus definitif)
        self.prof_termes = prof_termes
        self.ecartees = 0
        self.index = Index(clauses)
        self.cible = None      # cle du but de cherche (arret a sa premiere reponse)
        self.exclus = exclus   # --exclude : les reponses contenant ces symboles sont ecartees
        self.clos = {}         # id -> arbre de la table sans variable (partage sans copie)
        self.mesures = {}      # id -> (arbre, (taille, profondeur)) pour les arbres de la table
        self.court = court     # garder pour chaque reponse la preuve la plus courte (taille, puis profondeur)
        self.max_reponses = max_reponses
        self.trace = trace
        self.table = {}        # appel canonique -> liste de (reponse canonique, arbre canonique, nb de variables)
        self.vues = {}         # appel canonique -> {reponse canonique : position dans la liste}
        self.nb_reponses = 0
        self.compteur = 0      # variables "vivantes" : numeros superieurs a tous ceux deja utilises
        self.change = False
        self.evalues = set()
        self.limite_atteinte = False
        self.avant = None      # --forward : signature -> faits (fait, arbre, nb de variables) satures en avant
        self.noms_avant = ()   # --forward : symboles de tete a saturer en avant
        self.max_avant = 5000  # --forward-max : au-dela, le predicat reste en chainage arriere
        self.avant_tous = False  # --forward : consulter aussi les appels avec variables (point fixe complet)
        self.avant_incomplet = None   # message si la saturation en avant n'est pas complete

    def frais(self, n):
        base = self.compteur; self.compteur += n; return base

    def debut(self, l):
        """Les variables fraiches doivent etre distinctes de celles du but."""
        def plus_grande(t):
            if t[0] == '?':
                return t[1]
            if t[0] in ('v', 's'):
                return -1
            return max(plus_grande(u) for u in t[1:])
        self.compteur = max(self.compteur, plus_grande(l) + 1)
        if self.prof_termes is not None:
            # le but lui-meme et ses reponses ne doivent pas etre coupes
            self.prof_termes = max(self.prof_termes, prof_but(l))
        if self.noms_avant and self.avant is None:
            self.sature_avant(l)

    # ------------------------------------------------------------ combinaison avec le chainage avant (--forward)
    def sature_avant(self, l):
        """--forward P1,P2,... : les predicats Pi (toutes les arites qu'ont les conclusions des clauses) sont
        satures en avant (forward_chaining.py, memes --term-depth, --exclude, --max, --shortest) avant la
        recherche ; un appel de l'un de ces predicats est alors une simple consultation des faits, sans
        evaluation des clauses (les gardes prop de D+T, cheres en chainage arriere)."""
        import forward_chaining as fc
        sigs = []         # signatures de ces predicats parmi celles des regles pertinentes pour le but l
        for _, _, ps, c, _ in fc.regles(self.clauses, l):
            for k in [fc.tete(c)] + [fc.tete(p) for p in ps]:
                if k is not None and k[0] in self.noms_avant and k not in sigs:
                    sigs.append(k)
        self.avant, incomplets = {}, []
        for k in sigs:
            but = recompose(('s', k[0]), [('?', i) for i in range(k[1])])
            sat = fc.Saturation(self.clauses, but, self.max_avant, False, self.prof_termes, self.exclus,
                                self.court)
            try:
                sature = sat.sature()
            except RecursionError:
                sature = False
            if sat.limite_atteinte or not sature:
                # trop de faits : le predicat reste en chainage arriere (rien n'est perdu)
                print('forward: %s/%d not saturated (%s), left to backward chaining'
                      % (k[0], k[1], sat.message(False)))
                continue
            if sat.ecartes:
                incomplets.append('%s/%d: %s' % (k[0], k[1], sat.message(False)))
            self.avant[k] = [(f, sat.faits[f][0], sat.faits[f][1]) for f in sat.ordre if fc.tete(f) == k]
            if self.trace:
                print('forward: %s/%d, %d facts (%s)' % (k[0], k[1], len(self.avant[k]), sat.message(not incomplets)))
        if incomplets:
            self.avant_incomplet = 'forward saturation incomplete for ' + '; '.join(incomplets)

    def signature_avant(self, g, tous=False):
        """La signature de g si elle est saturee en avant (--forward), sinon None. Quand la recherche
        s'arrete a la premiere preuve (cherche), un appel avec variables (prop ?x) est evalue en chainage
        arriere : lui donner d'un coup tous les faits multiplie les combinaisons des la premiere passe
        (thm (imp p1 p1) de axioms_clauses.prf a la profondeur 5 : plus d'une minute au lieu de 0,07 s) ; ses
        sous-appels clos restent des consultations. Avec le point fixe complet (toutes : buts avec
        variables, --shortest), tous les faits seront de toute facon utilises : tous les appels sont
        consultes."""
        if not self.avant or (apparait_var(g) and not (self.avant_tous or tous)):
            return None
        h, args = epine(deballe(g)[0])
        k = (h[1], len(args)) if h[0] == 's' else None
        return k if k in self.avant else None

    def reponses_avant(self, but, k):
        """Reponses de l'appel but (de signature k saturee en avant) : les instances de but par les faits,
        mises dans la table comme des reponses ordinaires."""
        cle_ = canonique(but, {})
        if cle_ in self.table:
            return list(self.table[cle_])
        res, vues = [], {}
        for fait, arbre, nv in self.avant[k]:
            base = self.frais(nv)
            s = unifie(but, renomme(fait, base) if nv else fait, {})
            if s is None:
                continue
            noms = {}
            rep = canonique(resout(but, s), noms)
            if nv:
                arbre = map_arbre(lambda t: canonique(resout(renomme(t, base), s), noms), arbre)
            if rep in vues:
                i = vues[rep]
                if self.court and self.mesure(arbre) < self.mesure(res[i][1]):
                    res[i] = (rep, arbre, len(noms))
                continue
            vues[rep] = len(res)
            res.append((rep, arbre, len(noms)))
            if not noms:
                self.clos[id(arbre)] = arbre
        self.table[cle_] = res; self.vues[cle_] = vues
        self.nb_reponses += len(res)
        if self.trace:
            print('call: %s (forward: %d answers)' % (show(sans_variables(but, None)), len(res)))
        return list(res)

    def appel(self, g):
        """L'appel a tabuler pour le sous-but g : g lui-meme, ou g generalise avec --term-depth."""
        if self.prof_termes is None or prof_but(g) <= self.prof_termes:
            return g
        c, v = deballe(g)
        h, args = epine(c)
        return emballe(recompose(h, [abstrait(a, self.prof_termes, self.frais) for a in args]), v)

    def reponses(self, but):
        """Reponses connues pour le but (en l'evaluant s'il ne l'a pas encore ete pendant cette passe)."""
        sig = self.signature_avant(but)
        if sig is not None:
            return self.reponses_avant(but, sig)
        k = canonique(but, {})
        if self.limite_atteinte:
            return list(self.table.get(k, []))
        if k not in self.table:
            if len(self.table) + self.nb_reponses >= self.max_reponses:
                self.limite_atteinte = True
                return []
            self.table[k] = []; self.vues[k] = {}; self.change = True
            if self.trace:
                print('call: ' + show(sans_variables(but, None)))
        if k not in self.evalues:
            self.evalues.add(k)
            self.evalue(but, k)
        return list(self.table[k])

    def evalue(self, but, k):
        for e in self.index.candidats(but):
            nom, n = e[1], e[2]
            base = self.frais(n)
            choix = any(p[0] == '?' for p in e[3])     # ordre superieur : premisse variable
            for s1, premisses, c in essais(e, but, base, {}):
                for s2, preuves in self.premisses(premisses, s1, choix):
                    noms = {}
                    rep = canonique(resout(but, s2), noms)
                    connue = rep in self.vues[k]
                    if connue and not self.court:
                        continue          # reponse deja connue : inutile de construire sa preuve
                    if self.prof_termes is not None and prof_but(rep) > self.prof_termes:
                        self.ecartees += 1
                        continue          # --term-depth : reponse trop profonde ecartee
                    if self.exclus and contient(rep, self.exclus):
                        self.ecartees += 1
                        continue          # --exclude : reponse avec un symbole exclu ecartee
                    arbre = (nom, [('?', base + i) for i in range(n)], preuves, c)
                    if connue:
                        # avec --shortest, on garde la preuve la plus courte. Les preuves qui l'utilisent
                        # sont reconstruites a la passe suivante (les mesures sont des entiers positifs
                        # qui ne font que diminuer : cela termine).
                        i = self.vues[k][rep]
                        if self.mesure(arbre) < self.mesure(self.table[k][i][1]):
                            self.table[k][i] = self.enregistre(rep, arbre, s2, noms)
                            self.change = True
                            if self.trace:
                                print('shorter proof: ' + show(sans_variables(rep, None)))
                        continue
                    self.vues[k][rep] = len(self.table[k])
                    self.table[k].append(self.enregistre(rep, arbre, s2, noms))
                    if k == self.cible:
                        raise Trouve      # cherche : le but a une preuve, inutile de finir la passe
                    self.nb_reponses += 1; self.change = True
                    if self.trace:
                        print('answer: ' + show(sans_variables(rep, None)))
                    if len(self.table) + self.nb_reponses >= self.max_reponses:
                        self.limite_atteinte = True
            if self.limite_atteinte:
                return

    def enregistre(self, rep, arbre, s, noms):
        """Arbre resolu par s et mis sous forme canonique (avec noms) ; renvoie l'entree de la table.
        Une sous-preuve sans variable venant de la table est reprise telle quelle, sans copie."""
        def construit(a):
            if id(a) in self.clos:
                return a
            nom, args, preuves, but = a
            return (nom, [canonique(resout(t, s), noms) for t in args], [construit(p) for p in preuves],
                    canonique(resout(but, s), noms))
        arbre = construit(arbre)
        self.mesures[id(arbre)] = (arbre, self.mesure(arbre))   # garde aussi l'arbre : id stable
        if not noms:
            self.clos[id(arbre)] = arbre
        return (rep, arbre, len(noms))

    def mesure(self, arbre):
        """(taille, profondeur) ; connue pour les arbres de la table."""
        m = self.mesures.get(id(arbre))
        if m is not None:
            return m[1]
        ms = [self.mesure(p) for p in arbre[2]]
        return (1 + sum(t for t, _ in ms), 1 + max([p for _, p in ms] or [0]))

    def premisses(self, buts, s, choix=False):
        """Generateur de (substitution, sous-preuves) pour une liste de premisses, resolues dans l'ordre
        de la clause, ou, si choix (clause avec une premisse variable), dans l'ordre de priorite ;
        les sous-preuves restent toujours dans l'ordre des premisses."""
        if not buts:
            yield s, []
            return
        i = min(range(len(buts)), key=lambda j: priorite(resout(buts[j], s))) if choix else 0
        g = resout(buts[i], s)
        reste = buts[:i] + buts[i + 1:]
        for rep, arbre, nv in self.reponses(self.appel(g)):
            base = self.frais(nv)
            rep2 = renomme(rep, base)
            s1 = unifie(g, rep2, s)
            if s1 is None:
                continue
            arbre2 = arbre if nv == 0 else map_arbre(lambda t: renomme(t, base), arbre)
            for s2, ps in self.premisses(reste, s1, choix):
                yield s2, ps[:i] + [arbre2] + ps[i:]

    # ------------------------------------------------------------ explication d'un "non" (--why)
    def explique(self, but, max_lignes=200):
        """Affiche pourquoi but n'a pas de reponse, a partir de la table calculee : pour chaque
        axiome dont la conclusion s'unifie avec le but, les premisses sans reponse (sous-buts
        qui ont echoue), expliquees a leur tour. Chaque sous-but n'est explique qu'une fois."""
        vus, feuilles = set(), []
        lignes_ecrites = [0]
        class Assez(Exception):
            pass
        def ecrit(ligne):
            if lignes_ecrites[0] >= max_lignes:
                raise Assez
            lignes_ecrites[0] += 1
            print(ligne)
        def affiche(t):
            return show(sans_variables(nomme_libres(canonique(t, {})), None))
        def echecs(premisses, s, res, choix=False):
            """Ajoute a res les premisses sans reponse rencontrees en resolvant premisses sous s
            (dans le meme ordre que la recherche, voir premisses)."""
            if not premisses:
                return
            i = min(range(len(premisses)), key=lambda j: priorite(resout(premisses[j], s))) if choix else 0
            g = resout(premisses[i], s)
            reste = premisses[:i] + premisses[i + 1:]
            a = self.appel(g)
            sig = self.signature_avant(a, True)
            reps = self.reponses_avant(a, sig) if sig is not None else self.table.get(canonique(a, {}))
            if not reps:                       # None (pas evalue) ou [] (aucune reponse)
                if all(g != h for h in res):
                    res.append(g)
                return
            for rep, _, nv in reps:
                s1 = unifie(g, renomme(rep, self.frais(nv)), s)
                if s1 is not None:
                    echecs(reste, s1, res, choix)
        def explique(g, marge):
            a = self.appel(g)
            if a is not g:                     # --term-depth : c'est l'appel generalise qui a ete tabule
                ecrit(marge + affiche(g) + ': generalized to ' + affiche(a))
                g = a
            k = canonique(g, {})
            if k in vus:
                ecrit(marge + affiche(g) + ' (see above)'); return
            vus.add(k)
            if self.signature_avant(g, True) is not None:
                if self.reponses_avant(g, self.signature_avant(g, True)):
                    ecrit(marge + affiche(g) + ': has answers'); return
                if not any(True for e in self.index.candidats(g) for _ in essais(e, g, self.frais(e[2]), {})):
                    feuilles.append(affiche(g))
                    ecrit(marge + affiche(g) + ': no axiom concludes it'); return
                ecrit(marge + affiche(g) + ': no fact (forward saturation%s)'
                      % (', incomplete' if self.avant_incomplet else ''))
                return
            if k not in self.table:
                ecrit(marge + affiche(g) + ': not evaluated (limit reached)'); return
            if self.table[k]:
                ecrit(marge + affiche(g) + ': has answers'); return
            lignes = []
            for e in self.index.candidats(g):
                nom, n = e[1], e[2]
                base = self.frais(n)
                for s1, premisses, _ in essais(e, g, base, {}):
                    res = []
                    echecs(premisses, s1, res, any(p[0] == '?' for p in e[3]))
                    lignes.append((nom, res))
            if not lignes:
                feuilles.append(affiche(g))
                ecrit(marge + affiche(g) + ': no axiom concludes it'); return
            ecrit(marge + affiche(g) + ':')
            for nom, res in lignes:
                if not res:
                    # toutes les premisses ont des reponses : la reponse obtenue a ete ecartee
                    ecrit(marge + '  by %s: premises proved, %s' % (nom,
                          'answer deeper than %d discarded' % self.prof_termes
                          if self.prof_termes is not None else 'answer not recorded (limit reached)'))
                    continue
                ecrit(marge + '  by %s: needs %s' % (nom, ', '.join(affiche(h) for h in res)))
                for h in res:
                    explique(h, marge + '    ')
        self.debut(but)
        print('why:')
        try:
            explique(but, '  ')
        except RecursionError:
            print('(explanation stopped: sub-goals nested too deeply)')
        except Assez:
            print('(explanation stopped after %d lines)' % max_lignes)
        # les feuilles : sous-buts qu'aucun axiome ne conclut (axiomes manquants possibles)
        print('failed sub-goals that no axiom concludes (%d): %s' % (len(feuilles), ', '.join(feuilles) or 'none'))

    def toutes(self, l):
        """Calcule toutes les reponses du but l (point fixe complet).
        Renvoie (liste de (reponse, arbre, nb de variables), complet, message)."""
        passes = 0
        self.avant_tous = True     # --forward : point fixe complet, tous les appels sont consultes
        self.debut(l)
        while True:
            passes += 1
            self.change = False
            self.evalues = set()
            try:
                reps = self.reponses(l)
            except RecursionError:
                return self.table.get(canonique(l, {}), []), False, 'calls nested too deeply'
            if self.limite_atteinte:
                return reps, False, 'limit of %d calls + answers reached' % self.max_reponses
            if not self.change:
                if self.ecartees:
                    return reps, False, self.message_ecartees(passes)
                if self.avant_incomplet:
                    return reps, False, self.avant_incomplet
                if ORDRE_SUP[0] and INCOMPLET[0]:
                    return reps, False, ('tabling complete, but higher-order unification incomplete'
                                         ' (non-pattern case): %d calls, %d answers, %d passes'
                                         % (len(self.table), self.nb_reponses, passes))
                return reps, True, ('tabling complete: %d calls, %d answers, %d passes'
                                    % (len(self.table), self.nb_reponses, passes))

    def message_ecartees(self, passes):
        raisons = []
        if self.prof_termes is not None:
            raisons.append('with terms deeper than %d' % self.prof_termes)
        if self.exclus:
            raisons.append('with an excluded symbol (%s)' % ', '.join(sorted(self.exclus)))
        return ('answers %s discarded; %d calls, %d answers, %d passes'
                % (' or '.join(raisons), len(self.table), self.nb_reponses, passes))

    def cherche(self, l):
        """Renvoie (arbre, nb de passes) ou (None, raison)."""
        passes = 0
        self.debut(l)
        # arret des la premiere reponse au but : sans cela, une clause recursive qui engendre des
        # appels toujours nouveaux (MP de D+T sans --term-depth) retarde la fin de la passe
        self.cible = canonique(l, {})
        while True:
            passes += 1
            self.change = False
            self.evalues = set()
            try:
                reps = self.reponses(l)
            except RecursionError:
                return None, 'no proof found (calls nested too deeply)'
            except Trouve:
                reps = self.table[self.cible]
            if reps:
                return reps[0][1], passes
            if self.limite_atteinte:
                return None, 'no proof found (limit of %d calls + answers reached)' % self.max_reponses
            if not self.change:
                if self.ecartees:
                    return None, 'no proof found (%s)' % self.message_ecartees(passes)
                if self.avant_incomplet:
                    return None, 'no proof found (%s)' % self.avant_incomplet
                if ORDRE_SUP[0] and INCOMPLET[0]:
                    return None, ('no proof found (tabling complete, but higher-order unification incomplete'
                                  ' (non-pattern case): %d calls, %d answers, %d passes)'
                                  % (len(self.table), self.nb_reponses, passes))
                return None, ('no proof (tabling complete: %d calls, %d answers, %d passes)'
                              % (len(self.table), self.nb_reponses, passes))

def profondeur(arbre):
    return 1 + max([profondeur(p) for p in arbre[2]] or [0])

def taille(arbre):
    """Nombre d'utilisations d'axiomes dans la preuve."""
    return 1 + sum(taille(p) for p in arbre[2])

def mesure(arbre):
    """Ordre des preuves pour --shortest : d'abord la taille, puis la profondeur."""
    return (taille(arbre), profondeur(arbre))

def texte_preuve(arbre, s, lemmes=None, developpe=False):
    """Ecrit la preuve dans la syntaxe des scripts. lemmes : {cle de sous-preuve : nom} (--share) ;
    une sous-preuve nommee est remplacee par son nom, sauf a la racine si developpe (sa definition)."""
    if lemmes and not developpe and cle(arbre) in lemmes:
        return lemmes[cle(arbre)]
    nom, args, preuves, but = arbre
    args = [resout(a, s) for a in args]
    # une variable restee libre peut recevoir n'importe quel terme : on prend [*]
    args = [sans_variables(a, IDENT) for a in args]
    inst = nom + ''.join(' ' + parenthese(show(a)) for a in args)
    if not preuves:
        return inst if not args else '$(' + inst + ')'
    # une sous-preuve s'ecrit toujours comme un nom ou un bloc $(...) : pas de parentheses a ajouter ;
    # le but n'est examine qu'une fois, ensuite g est une application, toujours entre parentheses
    def applique(g):
        for i, p in enumerate(reversed(preuves)):
            g = texte_preuve(p, s, lemmes) + ' ' + (g if i == 0 else '(' + g + ')')
        return g
    g = parenthese(show(sans_variables(resout(but, s), IDENT)))
    if nom in GARDEES:
        # A t… : P1 (… G) = P1 (… [*]) ; Q1 (… G) : P1 (… G) = G ; Q1 (… [*]) : P1 (… [*]) = [*]
        return '$(' + applique(g) + ' ; ' + inst + ' ; ' + applique('[*]') + ')'
    return '$(' + applique(g) + ' ; ' + inst + ')'

# ---------------------------------------------------------------- partage des sous-preuves (--share)
def cle(arbre):
    """Cle d'une sous-preuve (resolue) : deux sous-preuves de meme cle ont le meme texte."""
    nom, args, preuves, but = arbre
    return (nom, tuple(sans_variables(a, IDENT) for a in args), tuple(cle(p) for p in preuves),
            sans_variables(but, IDENT))

def partage(arbres):
    """Choisit les sous-preuves a nommer : celles qui apparaitraient au moins deux fois dans le texte
    final (dans les preuves ou dans les definitions des autres lemmes) et qui ne sont pas un simple
    axiome. Renvoie (lemmes {cle : nom}, definitions [(nom, texte)] dans l'ordre ou les ecrire)."""
    uniques = {}
    def collecte(a):
        k = cle(a)
        if k not in uniques:
            uniques[k] = a
            for p in a[2]:
                collecte(p)
    for a in arbres:
        collecte(a)
    # nombre d'apparitions dans le texte final ; une sous-preuve est plus petite que celle qui la
    # contient, donc on traite par taille decroissante : tous les parents passent avant les enfants
    apparitions = dict.fromkeys(uniques, 0)
    for a in arbres:
        apparitions[cle(a)] += 1
    nommees = []
    for k in sorted(uniques, key=lambda k: -taille(uniques[k])):
        c = apparitions[k]
        if c >= 2 and uniques[k][2]:
            nommees.append(k); c = 1          # ecrite une seule fois, dans sa definition
        if uniques[k][0] in GARDEES:
            c *= 2                            # clause gardee : chaque premisse est ecrite deux fois
        for p in uniques[k][2]:
            apparitions[cle(p)] += c
    lemmes, n = {}, 0
    for k in reversed(nommees):              # les plus petites d'abord : chacune n'utilise que les precedentes
        n += 1
        while 'lemma%d' % n in faith.macros:
            n += 1
        lemmes[k] = 'lemma%d' % n
    definitions = [(lemmes[k], texte_preuve(uniques[k], {}, lemmes, True)) for k in reversed(nommees)]
    return lemmes, definitions

def definit_lemmes(definitions, preuves_sans_partage, preuves):
    """Affiche les definitions, les enregistre pour faith ; renvoie leur texte pour pl et --write."""
    texte = ''
    for nom, t in definitions:
        print('& %s (%s).' % (nom, t))
        faith.macros[nom] = parse(t)
        texte += '& %s (%s).\n' % (nom, t)
    avant = sum(len(p) for p in preuves_sans_partage)
    apres = sum(len(p) for p in preuves) + sum(len(t) for _, t in definitions)
    print('sharing: %d lemma(s), %d characters instead of %d' % (len(definitions), apres, avant))
    return texte

def parenthese(x):
    """Ajoute des parentheses sauf si x est un nom ou un seul bloc [..], (..) ou $(..)."""
    if re.fullmatch(r"[A-Za-z0-9_'*]+", x):
        return x
    debut = 2 if x.startswith('$(') else 1 if x[:1] in '([' else 0
    if debut:
        niveau = 0
        for i, c in enumerate(x[debut - 1:], debut - 1):
            niveau += c in '([' and 1 or c in ')]' and -1 or 0
            if niveau == 0:
                if i == len(x) - 1:
                    return x
                break
    return '(' + x + ')'

def cherche(clauses, l, prof_max=20, trace=False):
    """Approfondissement iteratif. Renvoie (texte de preuve, profondeur) ou (None, raison)."""
    for prof in range(1, prof_max + 1):
        r = Recherche(clauses, trace)
        for s, arbre in r.prouve(l, {}, prof, []):
            return texte_preuve(arbre, s), prof
        if not r.limite_atteinte:
            if ORDRE_SUP[0] and INCOMPLET[0]:
                return None, 'no proof found (higher-order unification incomplete, depth %d)' % prof
            return None, 'no proof (search space exhausted at depth %d)' % prof
    return None, 'no proof found up to depth %d' % prof_max

# ---------------------------------------------------------------- buts avec variables
def lire_but(l_txt):
    """Lit le but ; les noms ?x sont des variables. Renvoie (terme, liste des noms de variables)."""
    noms = []
    def remplace(m):
        if m.group(1) not in noms:
            noms.append(m.group(1))
        return '__var_' + m.group(1)
    try:
        t = parse(re.sub(r'\?([A-Za-z_][A-Za-z0-9_]*)', remplace, l_txt))
    except Exception:
        raise ErreurLecture('the goal "%s" cannot be read (unbalanced parentheses?)' % l_txt)
    try:
        t = nf(t, PAS_BUT)
    except Exception:
        raise ErreurLecture('the goal "%s" has no normal form within %d steps' % (l_txt, PAS_BUT))
    def conv(u):
        if u[0] == 's' and u[1].startswith('__var_'):
            return ('?', noms.index(u[1][6:]))
        if u[0] in ('v', 's'):
            return u
        return (u[0],) + tuple(conv(v) for v in u[1:])
    return conv(t), noms

def nomme_libres(t):
    """Remplace la variable ('?', k) par le symbole _k+1 (pour l'affichage)."""
    if t[0] == '?':
        return ('s', '_%d' % (t[1] + 1))
    if t[0] in ('v', 's'):
        return t
    return (t[0],) + tuple(nomme_libres(u) for u in t[1:])

def verifie(preuve, l, r, l_txt, r_txt, fichier, pl, lemmes_txt=''):
    """Verifie la preuve par faith et, si pl est donne, par pl ; affiche le resultat.
    lemmes_txt : definitions des lemmes (--share), deja enregistrees pour faith."""
    if '=' in preuve or '=' in lemmes_txt:
        print('ERROR: the proof introduces an "="'); return False
    ok = verifie_faith(preuve, l, r)
    print('faith check: ' + ('ok' if ok else 'FAILED'))
    if pl:
        ok_pl, c = verifie_pl(pl, fichier, preuve, l_txt, r_txt, lemmes_txt)
        print('%s check: %s' % (os.path.basename(pl), 'ok' if ok_pl else 'FAILED %s' % (c,)))
        ok = ok and ok_pl
    return ok

def toutes_reponses(clauses, l, noms, r, r_txt, fichier, opts, tab=None, res=None):
    """Affiche toutes les reponses d'un but avec variables, chacune avec sa preuve verifiee.
    tab : le moteur (par defaut une Tabulation ; forward_chaining.py donne une Saturation).
    res : Resultat a completer (liste complete ou non, message) ; renvoie le code de sortie."""
    if tab is None:
        tab = Tabulation(clauses, opts['max'], opts['trace'], opts['court'], opts['prof_termes'], opts['exclus'])
        tab.noms_avant = opts.get('avant', ()); tab.max_avant = opts.get('max_avant', 5000)
    reps, complet, info = tab.toutes(l)
    if res is not None:
        res.complet, res.info = complet, info
    ok = True
    lemmes = None
    if opts['share'] and reps:
        lemmes, definitions = partage([a for _, a, _ in reps])
        opts['lemmes'] = definit_lemmes(definitions, [texte_preuve(a, {}) for _, a, _ in reps],
                                        [texte_preuve(a, {}, lemmes) for _, a, _ in reps])
    for i, (rep, arbre, nv) in enumerate(reps, 1):
        # valeurs des variables du but : unification de la reponse (renommee) avec le but
        s = unifie(l, renomme(rep, len(noms)), {})
        libres = {}   # variables restees libres, nommees _1, _2, ... dans l'ordre d'apparition
        nomme = lambda t: show(sans_variables(nomme_libres(canonique(resout(t, s), libres)), None))
        valeurs = ', '.join('%s = %s' % (x, nomme(('?', j))) for j, x in enumerate(noms))
        general = nomme(deballe(l)[0])
        inst = sans_variables(deballe(rep)[0], IDENT)   # dans la preuve, une variable restee libre est remplacee par [*]
        inst_txt = show(inst)
        preuve = texte_preuve(arbre, {}, lemmes)
        print('answer %d: %s   (%s)' % (i, general, valeurs))
        if libres:
            print('(%s: any value; proof given for [*])' % ', '.join('_%d' % (k + 1) for k in range(len(libres))))
        if opts['court']:
            print('proof (depth %d, size %d): %s' % (profondeur(arbre), taille(arbre), preuve))
        else:
            print('proof (depth %d): %s' % (profondeur(arbre), preuve))
        ok = verifie(preuve, inst, r, inst_txt, r_txt, fichier, opts['pl'], opts['lemmes']) and ok
        opts['ecrits'].append(('answer %d: %s' % (i, general), inst_txt, r_txt, preuve))
    if complet:
        print('%d answer(s), full list%s (%s)' % (len(reps), ', shortest proofs' if opts['court'] else '', info))
    else:
        print('%d answer(s), list possibly incomplete%s (%s)'
              % (len(reps), ', proofs possibly not the shortest' if opts['court'] else '', info))
    if not reps:
        if opts['why']:
            tab.explique(l)
        return 1
    return 0 if ok else 3

def ecrit_si_demande(code, fichier, l_txt, opts, programme='backward_chaining.py'):
    """Avec --write, ecrit le script si des preuves ont ete trouvees et toutes verifiees."""
    if not opts['write'] or not opts['ecrits']:
        return code
    if code != 0:
        print('script not written: a proof failed its check'); return code
    return code if ecrit_script(fichier, opts['write'], l_txt, opts['ecrits'], opts['pl'], opts['lemmes'],
                                programme) else 3

# ---------------------------------------------------------------- verification
def verifie_faith(preuve, l, r):
    L, R = concl(parse(preuve))
    return equiv(L, l) and equiv(R, r)

def enonce_preuve(l_txt, r_txt, preuve):
    """Texte ajoute au script : le but (pl affiche sa conclusion reduite), puis la preuve."""
    return '$((%s) = (%s)).\n%s.\n' % (l_txt, r_txt, preuve)

def lance_pl(pl, script):
    """Execute pl -Q sur le texte du script ; renvoie la liste des conclusions (proves, equals)."""
    with tempfile.NamedTemporaryFile('w', suffix='.prf', delete=False) as f:
        f.write(script); nom = f.name
    try:
        out = subprocess.run([pl, '-Q', nom], capture_output=True, text=True, timeout=60).stdout
    finally:
        os.unlink(nom)
    return re.findall(r'proves\s*:\s*(.*)\nequals\s*:\s*(.*)', out)

def verifie_pl(pl, fichier, preuve, l_txt, r_txt, lemmes_txt=''):
    """Fait verifier la preuve par pl : sa conclusion doit s'afficher comme celle de (l) = (r)."""
    script = lit_script(fichier)
    concls = lance_pl(pl, script + '\n' + lemmes_txt + enonce_preuve(l_txt, r_txt, preuve))
    return len(concls) >= 2 and concls[-1] == concls[-2], concls[-1] if concls else None

# ---------------------------------------------------------------- bibliotheque de lemmes (--library, --lemma)
# --library LIB.prf : LIB.prf est lue apres le script, ses lemmes servent comme des axiomes (un lemme est lu par
# sa conclusion, que calcule le noyau). --lemma NOM : une fois la preuve trouvee et verifiee, elle est ajoutee a
# LIB.prf sous la forme & NOM (preuve). (creee si besoin), apres un nouveau controle par faith et pl.
# --generalize a,b : les constantes a, b (absentes du script et de la bibliotheque : arbitraires) deviennent
# des variables liees, & NOM ^a ^b (preuve). conclut ^a ^b l = ^a ^b r, la forme d'un axiome ^a ^b (l = r).
# ----
# --library LIB.prf: LIB.prf is read after the script, its lemmas are used as axioms. --lemma NAME: the proof
# found and checked is appended to LIB.prf as & NAME (proof). --generalize a,b: arbitrary constants become
# bound variables, so the lemma has the form of an axiom ^a ^b (l = r).
BIBLIOTHEQUE = [None]      # chemin de la bibliotheque (--library) de l'appel en cours, ou None

def lit_script(fichier):
    """Texte du script suivi, avec --library, de celui de la bibliotheque (si elle existe deja)."""
    with open(fichier) as f:
        texte = f.read()
    lib = BIBLIOTHEQUE[0]
    if lib and os.path.exists(lib):
        with open(lib) as f:
            if not texte.endswith('\n'):
                texte += '\n'
            texte += f.read()
    return texte

def noms_definis(texte):
    return re.findall(r'[&{]\s*([A-Za-z_][A-Za-z0-9_]*)', re.sub(r'#[^\n]*', '', texte))

def mots(texte):
    return set(re.findall(r'[A-Za-z_][A-Za-z0-9_]*', re.sub(r'#[^\n]*', '', texte)))

def symboles(texte):
    """Symboles (constantes) des definitions du texte, apres lecture : pas les noms de variables liees."""
    vus = set()
    def parcours(t):
        if t[0] == 's':
            vus.add(t[1])
        elif t[0] != 'v':
            for u in t[1:]:
                parcours(u)
    for _, t in lire_axiomes(texte):
        parcours(t)
    return vus

def noms_bibliotheque():
    lib = BIBLIOTHEQUE[0]
    if not (lib and os.path.exists(lib)):
        return []
    with open(lib) as f:
        return noms_definis(f.read())

def lemmes_d_abord(axiomes):
    """Les lemmes de la bibliotheque d'abord : une instance d'un lemme demontre le but en une etape."""
    noms = set(noms_bibliotheque())
    return [a for a in axiomes if a[0] in noms] + [a for a in axiomes if a[0] not in noms]

def fige_bibliotheque():
    """Chaque lemme de la bibliotheque est enregistre pour faith comme l'axiome L = R qu'il demontre (calcule
    une fois par le noyau) : sinon chaque usage recalculerait sa preuve (faith n'a pas de cache)."""
    for nom in noms_bibliotheque():
        if nom in faith.macros and faith.macros[nom][0] != 'eq':
            faith.macros[nom] = ('eq',) + tuple(concl(faith.macros[nom]))

def prepare_bibliotheque(fichier, opts, l_txt='', r_txt=''):
    """Fixe BIBLIOTHEQUE pour cet appel et controle --library/--lemma/--generalize ; renvoie un message
    d'erreur (code 2) ou None."""
    lib, nom, gen = opts.get('library'), opts.get('lemma'), opts.get('generalize') or []
    BIBLIOTHEQUE[0] = lib
    if nom is None:
        return '--generalize requires --lemma NAME' if gen else None
    if not lib:
        return '--lemma requires --library LIB.prf'
    if os.path.exists(lib) and os.path.samefile(lib, fichier):
        return '--library: the library must differ from the input script'
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', nom):
        return '--lemma: %s is not a name' % nom
    deja = mots(lit_script(fichier))
    if nom in deja:
        return '--lemma: the name %s is already used in the script or the library' % nom
    if gen and opts.get('share'):
        return '--generalize cannot be combined with --share'
    but = mots(l_txt + ' ' + r_txt)
    try:
        consts = symboles(lit_script(fichier)) if gen else set()
    except ErreurLecture:
        consts = set()                # definition illisible : l'erreur est donnee par la lecture des axiomes
    for x in gen:
        if x in consts or x in noms_definis(lit_script(fichier)):
            return ('--generalize: %s occurs in the script or the library (only an arbitrary constant can be'
                    ' generalized)' % x)
        if x not in but:
            return '--generalize: %s does not occur in the goal' % x
    return None

def lemme_si_demande(code, fichier, l_txt, r_txt, preuve, lemmes_txt, opts, programme):
    """Avec --lemma, ajoute la preuve (verifiee : code 0) a la bibliotheque ; renvoie le code (3 si le
    lemme ne passe pas le controle)."""
    nom = opts.get('lemma')
    if nom is None:
        return code
    if code != 0:
        print('lemma not recorded: a proof failed its check'); return code
    lib, gen = opts['library'], opts.get('generalize') or []
    # definitions auxiliaires (--share, lemmes de la completion) renommees NOM_..., pour ne pas en heurter d'autres
    ren = {d: '%s_%s' % (nom, d) for d in noms_definis(lemmes_txt)}
    sub = lambda t: re.sub(r'[A-Za-z_][A-Za-z0-9_]*', lambda m: ren.get(m.group(0), m.group(0)), t)
    aux, preuve = sub(lemmes_txt), sub(preuve)
    if aux and not aux.endswith('\n'):
        aux += '\n'
    lie = ''.join('^%s ' % x for x in gen)
    corps = '%s(%s)' % (lie, preuve) if gen else preuve
    gl, gr = ('%s(%s)' % (lie, l_txt), '%s(%s)' % (lie, r_txt)) if gen else (l_txt, r_txt)
    lire_axiomes(aux)
    L, R = concl(parse(corps))
    if not (equiv(L, nf(parse(gl))) and equiv(R, nf(parse(gr)))):
        print('lemma not recorded: faith check of %s FAILED' % nom); return 3
    enonce = '%s(%s = %s)' % (lie, l_txt, r_txt) if gen else '%s = %s' % (l_txt, r_txt)
    entree = '# %s: %s   (%s)\n' % (nom, enonce, programme) + aux + '& %s (%s).\n' % (nom, corps)
    if opts.get('pl'):
        # lemme generalise : pl verifie son instance sur les constantes elles-memes, $(NOM a b) contre l = r
        # (equivalent : elles sont arbitraires ; pl-v12 eta-reduit a tort ^p (imp p p) en imp *) ; faith a
        # verifie la forme generalisee
        controle = enonce_preuve(l_txt, r_txt, '$(%s %s)' % (nom, ' '.join(gen))) if gen else enonce_preuve(gl, gr, nom)
        concls = lance_pl(opts['pl'], lit_script(fichier) + '\n' + entree + controle)
        ok = len(concls) >= 2 and concls[-1] == concls[-2]
        print('%s check of lemma %s: %s' % (os.path.basename(opts['pl']), nom, 'ok' if ok else 'FAILED'))
        if not ok:
            print('lemma not recorded'); return 3
    nouveau = not os.path.exists(lib)
    try:
        with open(lib, 'a') as f:
            if nouveau:
                f.write('# Library of lemmas written by --lemma, read after the script with --library\n'
                        '# Biblioth\u00e8que de lemmes \u00e9crite par --lemma, lue apr\u00e8s le script avec --library\n')
            f.write('\n' + entree)
    except OSError as e:
        print('lemma not recorded: %s' % e); return 3
    print('lemma %s recorded in %s: %s' % (nom, lib, enonce))
    return code

# ---------------------------------------------------------------- ecriture du resultat (--write)
def ecrit_script(fichier, sortie, but_txt, ecrits, pl, lemmes_txt='', programme='backward_chaining.py',
                 titre_lemmes='shared sub-proofs'):
    """Ecrit dans sortie le script d'origine suivi, pour chaque preuve, du but et de la preuve.
    ecrits : liste de (commentaire, l, r, preuve). Avec pl, le script ecrit est execute et chaque
    preuve doit avoir la meme conclusion que le but qui la precede."""
    script = lit_script(fichier)
    if not script.endswith('\n'):
        script += '\n'
    script += '\n# ---- Proofs found by %s, goal: %s ----\n' % (programme, but_txt)
    if lemmes_txt:
        script += '# %s\n' % titre_lemmes + lemmes_txt
    for commentaire, l_txt, r_txt, preuve in ecrits:
        if commentaire:
            script += '# %s\n' % commentaire
        script += enonce_preuve(l_txt, r_txt, preuve)
    try:
        with open(sortie, 'w') as f:
            f.write(script)
    except OSError as e:
        print('script not written: %s' % e); return False
    print('script written: %s (%d proof(s))' % (sortie, len(ecrits)))
    if pl:
        concls = lance_pl(pl, script)[-2 * len(ecrits):]
        ok = len(concls) == 2 * len(ecrits) and all(concls[i] == concls[i + 1] for i in range(0, len(concls), 2))
        print('%s check of %s: %s' % (os.path.basename(pl), sortie, 'ok' if ok else 'FAILED'))
        return ok
    return True

def texte_partage(arbre, opts):
    """Texte de la preuve ; avec --share, apres affichage des lemmes."""
    if not opts['share']:
        return texte_preuve(arbre, {})
    lemmes, definitions = partage([arbre])
    preuve = texte_preuve(arbre, {}, lemmes)
    opts['lemmes'] = definit_lemmes(definitions, [texte_preuve(arbre, {})], [preuve])
    return preuve

# ---------------------------------------------------------------- programme principal
class Resultat:
    """Result of recherche_preuve (the same for the three search programs), so that another program can chain them.
    code: exit code (0 proof(s) found and checked, 1 no proof, 2 goal or options not handled, 3 a check
    failed); etat: 'proof', 'no' (definitive, relative to the axioms the method uses), 'not_found' (not
    definitive), 'not_handled' or 'check_failed'; info: message of the search; preuves: list of (comment, l,
    r, proof), one per answer; lemmes: definitions the proofs use (--share, completion); ignores: names of
    the axioms the method does not use (a definitive no only holds without them).
    ----
    Resultat de recherche_preuve (le meme pour les trois programmes de recherche), pour qu'un autre programme puisse
    les enchainer : code de sortie, etat, message, preuves, lemmes, axiomes non utilises par la methode."""
    def __init__(self):
        self.code, self.etat, self.info = None, None, ''
        self.preuves, self.lemmes, self.ignores, self.complet = [], '', [], False

    def fin(self, code, complet=False):
        """Fixe le code et l'etat (complet : le non est definitif) ; renvoie le resultat."""
        self.code = code
        self.etat = {0: 'proof', 2: 'not_handled', 3: 'check_failed'}.get(code, 'no' if complet else 'not_found')
        return self

    @property
    def preuve(self):
        """Texte de la premiere preuve, ou None."""
        return self.preuves[0][3] if self.preuves else None

def options_defaut():
    """Options par defaut (les memes que sans option sur la ligne de commande)."""
    return {'prof': 20, 'pl': None, 'trace': False, 'id': False, 'max': 100000, 'court': False,
            'write': None, 'ecrits': [], 'share': False, 'lemmes': '',
            'why': False, 'prof_termes': None, 'exclus': frozenset(), 'avant': (),
            'max_avant': 5000, 'lemma': None, 'library': None, 'generalize': [], 'simp': False,
            'ordre_sup': False}

def main(argv):
    args, opts, i = [], options_defaut(), 0
    while i < len(argv):
        if argv[i] == '--depth': opts['prof'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--max': opts['max'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--id': opts['id'] = True; i += 1
        elif argv[i] == '--shortest': opts['court'] = True; i += 1
        elif argv[i] == '--write': opts['write'] = argv[i + 1]; i += 2
        elif argv[i] == '--share': opts['share'] = True; i += 1
        elif argv[i] == '--simp': opts['simp'] = True; i += 1
        elif argv[i] == '--higher-order': opts['ordre_sup'] = True; i += 1
        elif argv[i] == '--why': opts['why'] = True; i += 1
        elif argv[i] == '--term-depth': opts['prof_termes'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--exclude': opts['exclus'] = frozenset(x for x in argv[i + 1].split(',') if x); i += 2
        elif argv[i] == '--pl': opts['pl'] = argv[i + 1]; i += 2
        elif argv[i] == '--trace': opts['trace'] = True; i += 1
        elif argv[i] == '--forward': opts['avant'] = tuple(x for x in argv[i + 1].split(',') if x); i += 2
        elif argv[i] == '--forward-max': opts['max_avant'] = int(argv[i + 1]); i += 2
        elif argv[i] == '--lemma': opts['lemma'] = argv[i + 1]; i += 2
        elif argv[i] == '--library': opts['library'] = argv[i + 1]; i += 2
        elif argv[i] == '--generalize': opts['generalize'] = [x for x in argv[i + 1].split(',') if x]; i += 2
        else: args.append(argv[i]); i += 1
    if len(args) < 2:
        print('usage: python3 backward_chaining.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--simp] [--higher-order] [--trace] [--max N] [--shortest] [--share] [--why] [--term-depth N] [--exclude S1,S2,...] [--forward P1,P2,... [--forward-max N]] [--write OUT.prf] [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]] [--id [--depth N]]'); return 2
    return recherche_preuve(args[0], args[1], args[2] if len(args) > 2 else '[*]', opts).code

def recherche_preuve(fichier, l_txt, r_txt='[*]', opts=None):
    """Comme recherche_preuve_os ; --higher-order ne vaut que pour cet appel."""
    try:
        return recherche_preuve_os(fichier, l_txt, r_txt, opts)
    finally:
        ORDRE_SUP[0] = False

def recherche_preuve_os(fichier, l_txt, r_txt='[*]', opts=None):
    """Cherche une preuve de l = r (ou les reponses d'un but a variables) avec les axiomes du script fichier,
    affiche comme le programme et renvoie un Resultat. opts : options (celles qui manquent : par defaut)."""
    o = options_defaut()
    o.update(opts or {})
    opts, res = o, Resultat()
    if opts['write'] and os.path.exists(opts['write']) and os.path.samefile(opts['write'], fichier):
        print('--write: the output file must differ from the input script'); return res.fin(2)
    ORDRE_SUP[0], INCOMPLET[0] = opts['ordre_sup'], False
    if opts['ordre_sup'] and opts['simp']:
        print('--higher-order and --simp cannot be combined'); return res.fin(2)
    erreur = prepare_bibliotheque(fichier, opts, l_txt, r_txt)
    if erreur:
        print(erreur); return res.fin(2)
    try:
        axiomes = lemmes_d_abord(lire_axiomes(lit_script(fichier)))
    except ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    fige_bibliotheque()
    clauses = []
    for nom, t in axiomes:
        c = en_clause(nom, t)
        if c is None:
            print(raison_ignore(nom))
            res.ignores.append(nom)
        else:
            clauses.append(c)
    try:
        l, noms = lire_but(l_txt)
    except ErreurLecture as e:
        print('error: %s (%s)' % (e, fichier)); return res.fin(2)
    l0, cl = l, None
    if opts['simp']:
        # --simp (simp.py) : but et clauses simplifies par les equations orientees ; preuve recollee
        if noms:
            print('--simp: the goal must be closed (no ?x variable)'); return res.fin(2)
        import simp as sp
        axiomes, l, cl = sp.prepare_but_relationnel(axiomes, l, fichier, opts)
        clauses = [c for c in (en_clause(nom, t) for nom, t in axiomes) if c is not None]
    r = nf(parse(r_txt))
    if r != IDENT and (r[0] in ('l', 'eq', 'semi', 'dol') or r not in VALS):
        print('goal not handled: the right-hand side must be [*] or the right-hand side of an axiom'
              ' ^x... (... = V), V closed (e.g. top)'); return res.fin(2)
    but = emballe(l, r)      # but recherche ; la preuve est verifiee pour l = r
    if noms and opts['lemma']:
        print('--lemma: the goal must be closed (no ?x variable)'); return res.fin(2)
    if noms:
        if opts['id']:
            print('goal variables (?x) require tabling (without --id)'); return res.fin(2)
        code = ecrit_si_demande(toutes_reponses(clauses, but, noms, r, r_txt, fichier, opts, res=res), fichier, l_txt,
                                opts)
        res.preuves, res.lemmes = opts['ecrits'], opts['lemmes']
        return res.fin(code, res.complet)
    if opts['id'] and opts['court']:
        print('--shortest requires tabling (without --id)'); return res.fin(2)
    if opts['id'] and opts['share']:
        print('--share requires tabling (without --id)'); return res.fin(2)
    if opts['id'] and opts['why']:
        print('--why requires tabling (without --id)'); return res.fin(2)
    if opts['id'] and opts['prof_termes'] is not None:
        print('--term-depth requires tabling (without --id)'); return res.fin(2)
    if opts['id'] and opts['exclus']:
        print('--exclude requires tabling (without --id)'); return res.fin(2)
    if opts['id'] and opts['avant']:
        print('--forward requires tabling (without --id)'); return res.fin(2)
    if opts['id']:
        # ancienne methode : approfondissement iteratif sans tabulation
        preuve, info = cherche(clauses, but, opts['prof'], opts['trace'])
        if preuve is None:
            print(info); res.info = info
            return res.fin(1, info.startswith('no proof ('))
        print('proof (depth %d): %s' % (info, preuve))
    elif opts['court']:
        # preuve la plus courte : il faut le point fixe complet (on ne s'arrete pas a la premiere preuve)
        tab = Tabulation(clauses, opts['max'], opts['trace'], True, opts['prof_termes'], opts['exclus'])
        tab.noms_avant = opts['avant']; tab.max_avant = opts['max_avant']
        reps, complet, info = tab.toutes(but)
        if not reps:
            print(('no proof (%s)' if complet else 'no proof found (%s)') % info)
            if opts['why']:
                tab.explique(but)
            res.info = info
            return res.fin(1, complet)
        arbre = reps[0][1]
        preuve = texte_partage(arbre, opts)
        print('proof (depth %d, size %d): %s' % (profondeur(arbre), taille(arbre), preuve))
        print(('shortest proof (%s)' if complet else 'proof possibly not the shortest (%s)') % info)
    else:
        tab = Tabulation(clauses, opts['max'], opts['trace'], False, opts['prof_termes'], opts['exclus'])
        tab.noms_avant = opts['avant']; tab.max_avant = opts['max_avant']
        arbre, info = tab.cherche(but)
        if arbre is None:
            print(info)
            if opts['why']:
                tab.explique(but)
            res.info = info
            return res.fin(1, info.startswith('no proof ('))
        preuve = texte_partage(arbre, opts)
        print('proof (depth %d, %d passes): %s' % (profondeur(arbre), info, preuve))
    if cl is not None:
        preuve = sp.termine_relationnel(opts, cl, preuve)
        l = l0
    code = 0 if verifie(preuve, l, r, l_txt, r_txt, fichier, opts['pl'], opts['lemmes']) else 3
    opts['ecrits'].append(('', l_txt, r_txt, preuve))
    res.preuves, res.lemmes = opts['ecrits'], opts['lemmes']
    code = ecrit_si_demande(code, fichier, l_txt, opts)
    return res.fin(lemme_si_demande(code, fichier, l_txt, r_txt, preuve, opts['lemmes'], opts, 'backward_chaining.py'))

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
