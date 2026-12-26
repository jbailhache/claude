# Import of the propositional calculus of a Metamath database (set.mm) into a Proof Logic script.
# python3 metamath_import.py FILE.mm [-o OUT.prf] [--max N] [--upto LABEL] [--no-seal]
# python3 metamath_import.py FILE.mm --split DIR [--part-size N] [--max N] [--upto LABEL] [--no-seal]
#   reads FILE.mm up to its first variable that is not a wff (set.mm: the first setvar, before the
#   predicate calculus), checks each proof as Metamath does (scopes, mandatory hypotheses, compressed
#   proofs, substitutions, essential hypotheses), and writes a Proof Logic script (to OUT.prf, or to the
#   standard output):
#   - the formulas are terms: a wff variable ph is a symbol, a syntax axiom such as wi ( ph -> ps ) is a
#     symbol applied to its arguments (wi ph ps), in the order of its variables;
#   - |- F is thm F = [*]; an axiom $a |- F over the variables ph ... becomes & name ^ph ... (thm F = [*]);
#     ax-mp (with hypotheses) becomes the clause & ax_mp ^ph ^ps (thm (wi ph ps) (thm ph (thm ps)) = [*]);
#     the axioms come first (set.mm proves idi and a1ii before ax-mp);
#   - a theorem $p is written in deduction form: hypotheses e1 ... en and conclusion C give the statement
#     thm (wi e1 (... (wi en C))) = [*]; its proof is the proof of Metamath (a use of a theorem with
#     hypotheses: an instance and n steps of modus ponens), whose hypotheses are discharged by the
#     deduction theorem: with ax-1 and ax-2 for one hypothesis; all at once for n >= 2, with
#     G(x) = h1 -> (... -> (hn -> x)) and the sealed helper schemas dd_Kn (x -> G(x)),
#     dd_Sn (G(a -> b) -> (G(a) -> G(b))) and dd_Pn_i (G(hi)), each proved from the schema of rank n - 1;
#   - each theorem is a sealed assertion
#       & name ^ph ... (|| (thm F = [*]) ((thm F) ; P)).
#     checked once, and used as an axiom schema afterwards (--no-seal: | instead of ||, each use checks
#     the proof again);
#   - a theorem with the statement of an earlier one (variables numbered in the order of the lambdas)
#     defines nothing: in pl, the node of a second definition would be the node of the first one, which
#     would be renamed; its proof is checked by | (thm F = [*]) (...), and its uses go to the first name;
#   - subproofs used more than once in a proof are defined once (& name__N (...).), before the theorem.
#   --max N: the first N theorems only; --upto LABEL: up to the theorem LABEL (included).
#   --split DIR: the script in parts DIR/part01.prf ... of N theorems at most (--part-size, 50 by
#     default), for pl-v15, whose table of nodes (MAXPROOFS) is too small for the whole of set.mm; each
#     part holds the axioms, the statements of the theorems of the parts before (as axioms) and its own
#     theorems with their proofs.
# Labels: - and . become _, and a label that starts with a digit gets the prefix mm_ (3syl: mm_3syl).
# Exit code: 0 written, 1 file not found, 2 a statement cannot be read, a proof is wrong or a bad option.
# ----
# Import du calcul propositionnel d'une base Metamath (set.mm) en script Proof Logic : formules = termes
# (wi ph ps), |- F = thm F = [*], axiomes = schemas (en tete), ax-mp = clause, theoreme = assertion
# scellee en forme deduction (hypotheses dechargees par le theoreme de la deduction ; n >= 2 : toutes a
# la fois avec les schemas dd_Kn, dd_Sn, dd_Pn_i), enonce deja defini : verifie sans definition, preuves
# verifiees comme le fait Metamath avant d'etre traduites ; --split : parties pour pl-v15 (MAXPROOFS).
import re, sys

class MMError(Exception):
    pass

# ---- reading the database
def tokens(text):
    """the tokens of the database, comments $( ... $) removed."""
    out = []
    toks = text.split()
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == '$(':
            while i < len(toks) and toks[i] != '$)':
                i += 1
            i += 1
            continue
        if t == '$[':
            raise MMError('file inclusion $[ ... $] is not handled')
        if t[0] == '$' and t not in KEYWORDS:
            raise MMError('unknown keyword %s' % t)
        out.append(t)
        i += 1
    return out

KEYWORDS = {'$c', '$v', '$f', '$e', '$d', '$a', '$p', '$=', '$.', '${', '$}', '$)'}

class Assertion:
    def __init__(self, label, kind, typecode, math, floats, essentials, proof):
        self.label = label; self.kind = kind; self.typecode = typecode; self.math = math
        self.floats = floats            # [(label, var)] mandatory variable hypotheses, in order
        self.essentials = essentials    # [(label, math)] essential hypotheses, in order
        self.hyps = None                # mandatory hypotheses in database order: ('f', var) or ('e', math)
        self.proof = proof
        self.term = None                # the formula as a term (|- assertions)
        self.eterms = []                # the terms of the essential hypotheses

class Database:
    def __init__(self):
        self.consts = set(); self.vars = set()
        self.assertions = {}            # label -> Assertion
        self.order = []                 # labels of the assertions, in order
        self.floats = {}                # label -> (typecode, var) for active and past $f
        self.stopped = None             # why the reading stopped

    def read(self, toks, upto=None, maxp=None):
        scopes = [{'f': [], 'e': [], 'vars': []}]   # active $f and $e, in order (label, ...)
        active_f = {}                                # var -> label of its active $f
        i = 0; label = None; nthm = 0
        def stmt():
            nonlocal i
            j = toks.index('$.', i)
            body = toks[i:j]; i = j + 1
            return body
        while i < len(toks):
            t = toks[i]; i += 1
            if t == '${':
                scopes.append({'f': [], 'e': [], 'vars': []})
            elif t == '$}':
                sc = scopes.pop()
                for (lab, typ, v) in sc['f']:
                    active_f.pop(v, None)
                for v in sc['vars']:
                    self.vars.discard(v)
            elif t == '$c':
                self.consts.update(stmt())
            elif t == '$v':
                vs = stmt()
                self.vars.update(vs); scopes[-1]['vars'].extend(vs)
            elif t == '$d':
                stmt()
            elif t[0] != '$':
                label = t
            elif t == '$f':
                body = stmt()
                if len(body) != 2:
                    raise MMError('$f %s: two tokens expected' % label)
                typ, v = body
                if typ != 'wff':
                    self.stopped = 'first %s variable (%s, %s)' % (typ, v, label)
                    return
                scopes[-1]['f'].append((label, typ, v)); active_f[v] = label
                self.floats[label] = (typ, v)
            elif t == '$e':
                body = stmt()
                scopes[-1]['e'].append((label, body[0], body[1:]))
            elif t in ('$a', '$p'):
                body = stmt() if t == '$a' else None
                if t == '$p':
                    j = toks.index('$=', i)
                    body = toks[i:j]; i = j + 1
                    k = toks.index('$.', i)
                    proof = toks[i:k]; i = k + 1
                else:
                    proof = None
                typ, math = body[0], body[1:]
                for x in math:
                    if x not in self.consts and x not in self.vars:
                        raise MMError('%s: unknown token %s' % (label, x))
                if any(x in self.vars and x not in active_f for x in math):
                    raise MMError('%s: a variable without $f' % label)
                # mandatory hypotheses: all active $e, $f of the variables in the statement or in the $e
                es = [(lab, [ty] + m) for sc in scopes for (lab, ty, m) in sc['e']]
                used = set(x for x in math if x in self.vars)
                for (lab, m) in es:
                    used |= set(x for x in m[1:] if x in self.vars)
                fs = [(lab, v) for sc in scopes for (lab, ty, v) in sc['f'] if v in used]
                a = Assertion(label, t, typ, math, fs, es, proof)
                a.hyps = self.hyp_order(scopes, used)
                self.assertions[label] = a; self.order.append(label)
                if t == '$p':
                    nthm += 1
                    if (upto is not None and label == upto) or (maxp is not None and nthm >= maxp):
                        self.stopped = 'last theorem asked (%s)' % label
                        return
        self.stopped = 'end of the file'

    def hyp_order(self, scopes, used):
        """mandatory hypotheses in the order of the database: ('f', label, var) or ('e', label, math)."""
        items = []
        for sc in scopes:
            for (lab, ty, v) in sc['f']:
                if v in used:
                    items.append((self.seq[lab], ('f', lab, v)))
            for (lab, ty, m) in sc['e']:
                items.append((self.seq[lab], ('e', lab, [ty] + m)))
        items.sort()
        return [x for (_, x) in items]

# ---- formulas as terms: a variable 'ph', or (label, [args]) for a syntax axiom
class Grammar:
    def __init__(self):
        self.rules = []                 # (label, pattern, vars in order of the hypotheses)
    def add(self, a):
        vs = [x[2] for x in a.hyps if x[0] == 'f']
        self.rules.append((a.label, a.math, vs))
    def parse(self, math, isvar):
        memo = {}
        def p(i):
            if i in memo:
                return memo[i]
            res = []
            if i < len(math) and isvar(math[i]):
                res.append((math[i], i + 1))
            for (lab, pat, vs) in self.rules:
                for (sub, j) in match(pat, 0, i, {}):
                    res.append(((lab, [sub[v] for v in vs]), j))
            memo[i] = res
            return res
        def match(pat, k, i, sub):
            if k == len(pat):
                yield dict(sub), i
                return
            x = pat[k]
            if x in self.patvars:
                for (t, j) in p(i):
                    sub[x] = t
                    yield from match(pat, k + 1, j, sub)
                    del sub[x]
            elif i < len(math) and math[i] == x:
                yield from match(pat, k + 1, i + 1, sub)
        r = [t for (t, j) in p(0) if j == len(math)]
        if len(r) != 1:
            raise MMError('%s parse%s of the formula %s' % ('no' if not r else 'several', '' if not r else 's',
                                                           ' '.join(math)))
        return r[0]

def subst(t, s):
    if isinstance(t, str):
        return s.get(t, t)
    return (t[0], [subst(u, s) for u in t[1]])

# ---- proofs: decompression and checking, building a proof tree
def decompress(a, db):
    """the list of steps of a proof: labels, or ('Z',) to save the top of the stack, or ('S', k) to reuse
    the k-th saved step."""
    p = a.proof
    if not p or p[0] != '(':
        return p
    k = p.index(')')
    labels = [x[2] if False else x[1] for x in a.hyps] + p[1:k]
    letters = ''.join(p[k + 1:])
    steps = []; num = 0
    for c in letters:
        if c == '?':
            raise MMError('%s: incomplete proof' % a.label)
        if 'U' <= c <= 'Y':
            num = num * 5 + (ord(c) - ord('U') + 1)
        elif 'A' <= c <= 'T':
            num = num * 20 + (ord(c) - ord('A') + 1)
            if num <= len(labels):
                steps.append(labels[num - 1])
            else:
                steps.append(('S', num - len(labels) - 1))
            num = 0
        elif c == 'Z':
            steps.append(('Z',))
        else:
            raise MMError('%s: bad character %s in the compressed proof' % (a.label, c))
    return steps

class Node:
    """a proof of |- F (F a term): ('hyp', i), ('inst', label, terms), ('mp', minor, major)."""
    __slots__ = ('kind', 'args', 'F', 'deps')
    def __init__(self, kind, args, F):
        self.kind = kind; self.args = args; self.F = F
        self.deps = None

def check_proof(a, db, gr):
    """checks the proof of a as Metamath does; returns the proof tree of its conclusion."""
    stack = []; saved = []
    ftypes = {}
    own = {}
    for h in a.hyps:
        own[h[1]] = h
    ei = {lab: n for n, (lab, m) in enumerate(a.essentials)}
    for st in decompress(a, db):
        if isinstance(st, tuple):
            if st[0] == 'Z':
                saved.append(stack[-1]); continue
            if st[1] >= len(saved):
                raise MMError('%s: bad reference in the compressed proof' % a.label)
            stack.append(saved[st[1]]); continue
        if st in own:
            h = own[st]
            if h[0] == 'f':
                stack.append(('wff', h[2]))
            else:
                n = ei[st]
                stack.append(('|-', Node('hyp', (n,), a.eterms[n])))
            continue
        if st in db.floats:          # a $f of a dummy variable
            typ, v = db.floats[st]
            stack.append(('wff', v)); continue
        if st not in db.assertions:
            raise MMError('%s: unknown label %s' % (a.label, st))
        b = db.assertions[st]
        n = len(b.hyps)
        if len(stack) < n:
            raise MMError('%s: stack underflow at %s' % (a.label, st))
        args = stack[len(stack) - n:]; del stack[len(stack) - n:]
        s = {}; ess = []
        for (h, x) in zip(b.hyps, args):
            if h[0] == 'f':
                if x[0] != 'wff':
                    raise MMError('%s: %s expects a wff for %s' % (a.label, st, h[2]))
                s[h[2]] = x[1]
            else:
                if x[0] != '|-':
                    raise MMError('%s: %s expects a proof' % (a.label, st))
                ess.append(x[1])
        if b.typecode == 'wff':
            vs = [h[2] for h in b.hyps if h[0] == 'f']
            stack.append(('wff', (st, [s[v] for v in vs])))
            continue
        for (node, et) in zip(ess, b.eterms):
            if node.F != subst(et, s):
                raise MMError('%s: hypothesis of %s does not match' % (a.label, st))
        F = subst(b.term, s)
        terms = [s[h[2]] for h in b.hyps if h[0] == 'f']
        if st == 'ax-mp':
            stack.append(('|-', Node('mp', (ess[0], ess[1]), F)))
            continue
        if ess and b.kind == '$a':
            raise MMError('%s: axiom with hypotheses %s (only ax-mp is translated)' % (a.label, st))
        node = Node('inst', (st, terms), deduction_form(b.eterms, b.term, s))
        for e in ess:             # modus ponens with each hypothesis, in order
            node = Node('mp', (e, node), node.F[1][1])
        stack.append(('|-', node))
    if len(stack) != 1 or stack[0][0] != '|-' or stack[0][1].F != a.term:
        raise MMError('%s: the proof does not end with its statement' % a.label)
    return stack[0][1]

IMP = 'wi'
def imp(x, y):
    return (IMP, [x, y])

def deduction_form(eterms, term, s):
    F = subst(term, s)
    for e in reversed(eterms):
        F = imp(subst(e, s), F)
    return F

# ---- deduction theorem: a proof of F from the hypothesis h -> a proof of h -> F
def deps_of(node):
    """the numbers of the hypotheses used by a proof node (memoized, iteratively: proofs are deep)."""
    st = [node]
    while st:
        n = st[-1]
        if n.deps is not None:
            st.pop(); continue
        if n.kind == 'hyp':
            n.deps = frozenset(n.args); st.pop()
        elif n.kind == 'inst':
            n.deps = frozenset(); st.pop()
        else:
            todo = [c for c in n.args if c.deps is None]
            if todo:
                st.extend(todo)
            else:
                n.deps = n.args[0].deps | n.args[1].deps; st.pop()
    return node.deps

def depends(node, i):
    return i in deps_of(node)

def mp(minor, major):
    if major.F[0] != IMP or major.F[1][0] != minor.F:
        raise MMError('internal: modus ponens on %r and %r' % (minor.F, major.F))
    return Node('mp', (minor, major), major.F[1][1])

def ax1(x, y):
    return Node('inst', ('ax-1', [x, y]), imp(x, imp(y, x)))

def ax2(x, y, z):
    return Node('inst', ('ax-2', [x, y, z]), imp(imp(x, imp(y, z)), imp(imp(x, y), imp(x, z))))

IDENT = [None]      # label of an assertion already defined with the statement ph -> ph, if any
def ident(h):
    if IDENT[0] is not None:
        return Node('inst', (IDENT[0], [h]), imp(h, h))
    s1 = ax1(h, imp(h, h))
    s2 = ax2(h, imp(h, h), h)
    s3 = mp(s1, s2)
    return mp(ax1(h, h), s3)

def discharge(node, i, h, memo):
    """a proof of h -> F from the proof node of F, the hypothesis number i (formula h) discharged."""
    k = id(node)
    if k in memo:
        return memo[k][1]
    if node.F == h:
        r = ident(h)
    elif not depends(node, i):
        r = mp(node, ax1(node.F, h))
    else:
        A, AB = node.args
        dA = discharge(A, i, h, memo)
        dAB = discharge(AB, i, h, memo)
        r = mp(dA, mp(dAB, ax2(h, A.F, node.F)))
    memo[k] = (node, r)
    return r

def deduction(node, eterms):
    for i in reversed(range(len(eterms))):
        node = discharge(node, i, eterms[i], {})
        for n in walk(node):
            n.deps = None
        # the hypothesis i is no longer used: hypotheses j < i stay leaves
    return node

def gamma(hs, x):
    for h in reversed(hs):
        x = imp(h, x)
    return x

class Helpers:
    """schemas for the discharge of n >= 2 hypotheses h1 ... hn at once, G(x) = h1 -> (... -> (hn -> x)):
    K: x -> G(x); S: G(a -> b) -> (G(a) -> G(b)); P_i: G(hi). Each one is defined as a sealed theorem, proved
    once from the schema of rank n - 1 (G'(x) = h2 -> (... -> x)) by a proof tree of constant size, whose
    hypotheses are discharged one after the other:
      K: from x and h1, G'(x) by K';                                    (rank 1: x, from x and h1)
      S: from G(a -> b), G(a) and h1: G'(a -> b), G'(a), then G'(b) by S'; (rank 1: ax-2)
      P_1: K' on h1; P_i (i > 1): from h1, G'(hi) by P'_(i-1).          (rank 1: ph -> ph)"""
    def __init__(self, w):
        self.w = w; self.done = {}
    def get(self, kind, n, i=None):
        k = (kind, n, i)
        if k in self.done:
            return self.done[k]
        hs = ['dh%d' % (j + 1) for j in range(n)]
        h1, rest = hs[0], hs[1:]
        if kind == 'K':
            params = hs + ['dx']
            if n == 1:
                tree = Node('hyp', (0,), 'dx')
            else:
                tree = mp(Node('hyp', (0,), 'dx'), self.inst('K', n - 1, rest + ['dx']))
            hyps = ['dx', h1]
        elif kind == 'P':
            params = hs
            if n == 1:
                tree = Node('hyp', (0,), h1)
                hyps = [h1]
            elif i == 0:
                tree = self.inst('K', n - 1, rest + [h1]); hyps = []
            else:
                tree = self.inst('P', n - 1, rest, i - 1); hyps = [h1]
        else:
            params = hs + ['da', 'db']
            gab = gamma(hs, imp('da', 'db')); ga = gamma(hs, 'da')
            if n == 1:
                ab = mp(Node('hyp', (2,), h1), Node('hyp', (0,), gab))
                a = mp(Node('hyp', (2,), h1), Node('hyp', (1,), ga))
                tree = mp(a, ab)
            else:
                ab = mp(Node('hyp', (2,), h1), Node('hyp', (0,), gab))
                a = mp(Node('hyp', (2,), h1), Node('hyp', (1,), ga))
                tree = mp(a, mp(ab, self.inst('S', n - 1, rest + ['da', 'db'])))
            hyps = [gab, ga, h1]
        node = deduction(tree, hyps)
        F = node.F
        key = statement_key(F, params)
        name = self.w.statements.get(key)
        if name is None:
            name = self.w.pl('dd_%s%d' % (kind, n) + ('_%d' % (i + 1) if i is not None else ''))
            self.w.statements[key] = name
            lam = ''.join('^%s ' % v for v in params)
            p = self.w.proof(node, shared_nodes(node, name), {})
            f = self.w.term(F, False)
            self.w.out.append('# %s: helper for the discharge of %d hypothes%s (%s)' % (
                name, n, 'is' if n == 1 else 'es', {'K': 'x -> G(x)', 'S': 'G(a -> b) -> (G(a) -> G(b))',
                          'P': 'G(h%d)' % ((i or 0) + 1)}[kind]))
            self.w.out.append('& %s %s(%s (thm %s = [*]) ((thm %s) ; %s)).' % (
                name, lam, '||' if self.w.seal else '|', f, f, p))
            end_block(self.w, 'theorem', name, '& %s %s(thm %s = [*]).' % (name, lam, f))
        self.done[k] = (name, params, F)
        return self.done[k]
    def inst(self, kind, n, terms, i=None):
        name, params, F = self.get(kind, n, i)
        return Node('inst', (('pl', name), terms), subst(F, dict(zip(params, terms))))

def deduction_multi(node, hs, helpers):
    """a proof of G(F) from the proof node of F that uses the hypotheses hs (n >= 2), discharged at once."""
    n = len(hs); memo = {}
    def d(x):
        k = id(x)
        if k in memo:
            return memo[k]
        if x.F in hs:
            r = helpers.inst('P', n, hs, hs.index(x.F))
        elif not deps_of(x):
            r = mp(x, helpers.inst('K', n, hs + [x.F]))
        else:
            A, AB = x.args
            r = mp(d(A), mp(d(AB), helpers.inst('S', n, hs + [A.F, x.F])))
        memo[k] = r
        return r
    # iteratively from the leaves (proofs are deep)
    order = []; seen = set(); st = [(node, False)]
    while st:
        x, ready = st.pop()
        if ready:
            order.append(x); continue
        if id(x) in seen:
            continue
        seen.add(id(x)); st.append((x, True))
        if x.kind == 'mp' and x.F not in hs and deps_of(x):
            st.extend((c, False) for c in x.args)
    for x in order:
        d(x)
    return d(node)

def walk(node):
    seen = set(); out = []
    st = [node]
    while st:
        n = st.pop()
        if id(n) in seen:
            continue
        seen.add(id(n)); out.append(n)
        if n.kind == 'mp':
            st.extend(n.args)
    return out

# ---- Proof Logic text
def name(label, used):
    n = re.sub(r'[^A-Za-z0-9_]', '_', label)
    if n[0].isdigit():
        n = 'mm_' + n
    return n

class Writer:
    def __init__(self, db, seal=True):
        self.db = db; self.seal = seal
        self.names = {}; self.taken = set(['thm', 'ax_mp'])
        self.out = []                   # lines of the current block
        self.blocks = []                # (kind, label, lines, statement line or None)
        self.statements = {}            # statement_key -> name of the assertion defined with it
    def pl(self, label):
        if label not in self.names:
            n = name(label, self.taken)
            k = n; i = 1
            while k in self.taken:
                i += 1; k = '%s_%d' % (n, i)
            self.taken.add(k); self.names[label] = k
        return self.names[label]
    def term(self, t, top=True):
        if isinstance(t, str):
            return t
        if not t[1]:
            return self.pl(t[0])
        s = ' '.join([self.pl(t[0])] + [self.term(u, False) for u in t[1]])
        return s if top else '(' + s + ')'
    def proof(self, node, shared, local):
        k = id(node)
        if k in local:
            return local[k]
        if node.kind == 'inst':
            lab, ts = node.args
            nm = lab[1] if isinstance(lab, tuple) else self.pl(lab)
            if ts:
                s = '$(%s %s)' % (nm, ' '.join(self.term(t, False) for t in ts))
            else:
                s = '$%s' % nm
        elif node.kind == 'hyp':
            raise MMError('internal: hypothesis left in a proof')
        else:
            A, AB = node.args
            a = self.term(A.F, False); b = self.term(node.F, False)
            pa = self.proof(A, shared, local); pab = self.proof(AB, shared, local)
            s = '($(ax_mp %s %s) ; $(%s (thm %s (thm %s))) ; $(%s (thm %s)))' % (
                a, b, paren(pab), a, b, paren(pa), b)
        if k in shared:
            # the same text twice would be the same node in pl, and a second definition of a node renames
            # it (the first name becomes unknown): one definition per text
            if ('text', s) in local:
                s = local[('text', s)]
            else:
                n = '%s__%d' % (shared[k][0], len(local) + 1)
                self.out.append('& %s %s.' % (n, s if s.startswith('(') else '(' + s + ')'))
                local[('text', s)] = n
                s = n
        local[k] = s
        return s

def paren(s):
    return s if re.match(r'^[A-Za-z0-9_]+$', s) else '(' + s + ')'

def vars_of(a):
    return [h[2] for h in a.hyps if h[0] == 'f']

def statement_key(F, vs):
    """the statement with its variables numbered in the order of the lambdas: two assertions with the same
    key are the same node in pl."""
    return repr(subst(F, {v: '#%d' % k for (k, v) in enumerate(vs)}))

def shared_nodes(node, nm):
    """the proof nodes used more than once in the proof tree (defined once, before the theorem)."""
    count = {}
    for n in walk(node):
        if n.kind == 'mp':
            for c in n.args:
                count[id(c)] = count.get(id(c), 0) + 1
    return {k: (nm,) for (k, c) in count.items() if c > 1}

def end_block(w, kind, label, stmt=None):
    w.blocks.append((kind, label, w.out, stmt)); w.out = []

def discharge_all(node, eterms, helpers):
    if len(eterms) >= 2:
        return deduction_multi(node, eterms, helpers)
    return deduction(node, eterms)

def translate(db, gr, w, upto=None):
    helpers = Helpers(w)
    stats = {'axioms': 0, 'theorems': 0, 'syntax': 0, 'duplicates': 0}
    # syntax and axioms first: the deduction theorem uses ax-1 and ax-2, and set.mm proves idi and a1ii
    # before stating them
    first = [l for l in db.order if db.assertions[l].kind == '$a']
    for label in first + [l for l in db.order if db.assertions[l].kind == '$p']:
        a = db.assertions[label]
        if a.typecode == 'wff':
            gr.add(a); stats['syntax'] += 1
            continue
        if a.typecode != '|-':
            raise MMError('%s: typecode %s' % (label, a.typecode))
        isvar = lambda x: x in db.vars
        a.term = gr.parse(a.math, isvar)
        a.eterms = [gr.parse(m[1:], isvar) for (lab, m) in a.essentials]
        vs = vars_of(a)
        lam = ''.join('^%s ' % v for v in vs)
        if a.kind == '$a':
            stats['axioms'] += 1
            if label == 'ax-mp':
                if vs != ['ph', 'ps'] or a.eterms != ['ph', imp('ph', 'ps')] or a.term != 'ps':
                    raise MMError('ax-mp is not modus ponens')
                w.taken.discard('ax_mp'); w.names['ax-mp'] = 'ax_mp'; w.taken.add('ax_mp')
                w.out.append('& ax_mp ^ph ^ps (thm (%s ph ps) (thm ph (thm ps)) = [*]).' % w.pl(IMP))
                end_block(w, 'axiom', label)
                continue
            if a.eterms:
                raise MMError('%s: axiom with hypotheses' % label)
            key = statement_key(a.term, vs)
            if key in w.statements:
                raise MMError('%s: same statement as %s' % (label, w.statements[key]))
            w.statements[key] = w.pl(label)
            w.out.append('& %s %s(thm %s = [*]).' % (w.pl(label), lam, w.term(a.term, False)))
            end_block(w, 'axiom', label)
            continue
        stats['theorems'] += 1
        F = deduction_form(a.eterms, a.term, {})
        key = statement_key(F, vs)
        same = w.statements.get(key)
        if same is not None:
            # same statement (same variables, same order) as an assertion already defined: in pl, the sealed
            # node would be that node, and a new definition would rename it; the proof is checked by an
            # assertion that defines nothing, and the label is a new name for the old one
            stats['duplicates'] += 1
            node = discharge_all(check_proof(a, db, gr), a.eterms, helpers)
            if node.F != F:
                raise MMError('%s: internal, deduction form' % label)
            w.out.append('# %s: same statement as %s' % (label, same))
            p = w.proof(node, shared_nodes(node, label), {})
            f = w.term(F, False)
            w.out.append('| (thm %s = [*]) ((thm %s) ; %s).' % (f, f, p))
            w.names[label] = same
            end_block(w, 'duplicate', label)
            continue
        node = discharge_all(check_proof(a, db, gr), a.eterms, helpers)
        if node.F != F:
            raise MMError('%s: internal, deduction form' % label)
        nm = w.pl(label)
        w.statements[key] = nm
        p = w.proof(node, shared_nodes(node, nm), {})
        f = w.term(F, False)
        w.out.append('& %s %s(%s (thm %s = [*]) ((thm %s) ; %s)).' % (
            nm, lam, '||' if w.seal else '|', f, f, p))
        end_block(w, 'theorem', label, '& %s %s(thm %s = [*]).' % (nm, lam, f))
        if IDENT[0] is None and key == statement_key(imp('ph', 'ph'), ['ph']):
            IDENT[0] = label
    return stats

def main():
    args = sys.argv[1:]
    out = None; maxp = None; upto = None; seal = True; files = []; split = None; size = 50
    i = 0
    while i < len(args):
        x = args[i]
        if x == '-o' and i + 1 < len(args):
            out = args[i + 1]; i += 2
        elif x == '--max' and i + 1 < len(args) and args[i + 1].isdigit():
            maxp = int(args[i + 1]); i += 2
        elif x == '--upto' and i + 1 < len(args):
            upto = args[i + 1]; i += 2
        elif x == '--split' and i + 1 < len(args):
            split = args[i + 1]; i += 2
        elif x == '--part-size' and i + 1 < len(args) and args[i + 1].isdigit() and int(args[i + 1]) > 0:
            size = int(args[i + 1]); i += 2
        elif x == '--no-seal':
            seal = False; i += 1
        elif x.startswith('-'):
            print('unknown option: ' + x); sys.exit(2)
        else:
            files.append(x); i += 1
    if len(files) != 1 or (split and out):
        print('usage: python3 metamath_import.py FILE.mm [-o OUT.prf] [--max N] [--upto LABEL] [--no-seal]'
              ' [--split DIR [--part-size N]]   (not -o with --split)')
        sys.exit(2)
    try:
        text = open(files[0]).read()
    except OSError:
        print('Cannot open file %s.' % files[0]); sys.exit(1)
    db = Database(); gr = Grammar(); w = Writer(db, seal)
    try:
        toks = tokens(text)
        db.seq = {}
        for n, t in enumerate(toks):
            if n + 1 < len(toks) and toks[n + 1] in ('$f', '$e', '$a', '$p'):
                db.seq.setdefault(t, n)
        db.read(toks, upto, maxp)
        gr.patvars = db.vars | set(v for (typ, v) in db.floats.values())
        stats = translate(db, gr, w)
    except MMError as e:
        print('error: %s' % e); sys.exit(2)
    head = ['# Propositional calculus imported from %s by metamath_import.py (%s).'
            % (files[0].split('/')[-1], db.stopped),
            '# %d syntax axioms, %d axioms, %d theorems (%d with the statement of an earlier one); |- F is'
            % (stats['syntax'], stats['axioms'], stats['theorems'], stats['duplicates']),
            '# thm F = [*], a theorem with hypotheses e1 ... en is in deduction form'
            ' thm (wi e1 (... (wi en C))) = [*].', '']
    summary = '%d syntax axioms, %d axioms, %d theorems, %d with the statement of an earlier one (%s)' % (
        stats['syntax'], stats['axioms'], stats['theorems'], stats['duplicates'], db.stopped)
    if split is None:
        txt = '\n'.join(head + [l for b in w.blocks for l in b[2]]) + '\n'
        if out is None:
            sys.stdout.write(txt)
        else:
            open(out, 'w').write(txt)
            print('%s: %s' % (out, summary))
        return
    # parts: each one has the axioms, the statements of the theorems of the parts before (as axioms: they
    # are proved there), then its theorems with their proofs
    import os
    os.makedirs(split, exist_ok=True)
    axioms = [l for b in w.blocks if b[0] == 'axiom' for l in b[2]]
    rest = [b for b in w.blocks if b[0] != 'axiom']
    parts = []; cur = []; n = 0
    for b in rest:
        cur.append(b)
        if b[0] != 'duplicate':
            n += 1
        if n == size:
            parts.append(cur); cur = []; n = 0
    if cur:
        parts.append(cur)
    before = []
    for k, part in enumerate(parts):
        f = os.path.join(split, 'part%02d.prf' % (k + 1))
        first = [b[1] for b in part if b[0] == 'theorem']
        lines = head + ['# Part %d of %d: theorems %s to %s.' % (k + 1, len(parts), first[0], first[-1])
                        if first else '# Part %d of %d.' % (k + 1, len(parts)), '', '# Axioms.'] + axioms
        if before:
            lines += ['', '# Theorems proved in the parts before (statements only).'] + before
        lines += ['', '# Theorems of this part.'] + [l for b in part for l in b[2]]
        open(f, 'w').write('\n'.join(lines) + '\n')
        before += [b[3] for b in part if b[0] == 'theorem']
    print('%s: %d parts; %s' % (split, len(parts), summary))

if __name__ == '__main__':
    main()
