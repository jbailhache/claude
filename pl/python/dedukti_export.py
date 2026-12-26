# Export of a Proof Logic script to Dedukti, so that its proofs are checked by an independent kernel.
# python3 dedukti_export.py FILE.prf [-o OUT.dk] [--check DK] [--fuel N]
#   reads FILE.prf as faith.py does, and writes a Dedukti file (to OUT.dk, or to the standard output):
#   - a theory of the kernel: terms (tm, app, lam in HOAS, and equ, semi, dol, red for proofs used as
#     terms), the judgment eq L R ("a proof of L = R"), and its rules: refl, sym, trans, a congruence per
#     constructor, beta and eta;
#   - one constant per symbol of the script, and one axiom per axiom node a = b used: a schema over its
#     free De Bruijn indices (an axiom under lambdas of the script is a schema over the terms they bind);
#   - for each definition and expression of the script, a theorem whose type is the conclusion computed by
#     faith, and whose proof is the derivation of that conclusion in the theory: each $ becomes the
#     sequence of its beta and eta steps, each ; the matching case it uses; for @, the proof term is
#     reduced first, and each axiom it instantiates is exported as an instance of the axiom schema.
#   --check DK: runs "DK check OUT.dk" on the result (DK is the dk program of Dedukti).
# Dedukti checks that each conclusion is derived from the axioms listed; it says nothing about the
# consistency of these axioms. A true sealed assertion || S P is not an axiom: it is proved by P (checked
# again by Dedukti; a named theorem when it is closed), also under a lambda and in the instances made by @.
# Refused: statements with operators that faith does not read (pl-v12 extensions / \ ? ~ ` and the
# unknown _), and conclusions without a normal form within N steps of reduction (--fuel N, 20000).
# Exit code: 0 written (and checked), 1 file not found or Dedukti refuses, 2 a statement cannot be exported.
# ----
# Export d'un script Proof Logic vers Dedukti, pour faire verifier ses preuves par un noyau independant :
# theorie du noyau (termes en HOAS, jugement eq L R, refl, sym, trans, congruences, beta, eta), une constante
# par symbole, un axiome par axiome utilise, et pour chaque definition et expression un theoreme dont le
# type est la conclusion calculee par faith ; chaque $ devient la suite de ses etapes beta et eta ; pour @,
# chaque axiome instancie par la reduction est une instance du schema d'axiome.
import re, subprocess, sys
import faith

THEORY = """(; Theory of the kernel of Proof Logic: terms, the judgment eq L R, and its rules. ;)
tm : Type.
app : tm -> tm -> tm.
lam : (tm -> tm) -> tm.
equ : tm -> tm -> tm.
semi : tm -> tm -> tm.
dol : tm -> tm.
red : tm -> tm.
eq : tm -> tm -> Type.
refl : a : tm -> eq a a.
sym : a : tm -> b : tm -> eq a b -> eq b a.
trans : a : tm -> b : tm -> c : tm -> eq a b -> eq b c -> eq a c.
capp : a : tm -> b : tm -> c : tm -> d : tm -> eq a b -> eq c d -> eq (app a c) (app b d).
clam : f : (tm -> tm) -> g : (tm -> tm) -> (x : tm -> eq (f x) (g x)) -> eq (lam f) (lam g).
cequ : a : tm -> b : tm -> c : tm -> d : tm -> eq a b -> eq c d -> eq (equ a c) (equ b d).
csemi : a : tm -> b : tm -> c : tm -> d : tm -> eq a b -> eq c d -> eq (semi a c) (semi b d).
cdol : a : tm -> b : tm -> eq a b -> eq (dol a) (dol b).
cred : a : tm -> b : tm -> eq a b -> eq (red a) (red b).
beta : f : (tm -> tm) -> a : tm -> eq (app (lam f) a) (f a).
eta : a : tm -> eq (lam (x => app a x)) a.
"""
RESERVED = {'tm', 'app', 'lam', 'equ', 'semi', 'dol', 'red', 'eq', 'refl', 'sym', 'trans', 'capp', 'clam',
            'cequ', 'csemi', 'cdol', 'cred', 'beta', 'eta', 'Type', 'def', 'thm', 'injective', 'private'}
CONS = {'eq': 'equ', 'semi': 'semi', 'dol': 'dol', 'red': 'red'}
CONG = {'a': 'capp', 'eq': 'cequ', 'semi': 'csemi', 'dol': 'cdol', 'red': 'cred'}

class ExportError(Exception):
    pass

def free(t, c):
    """the free De Bruijn indices of t under c binders, as seen from outside them."""
    if t[0] == 'v':
        return {t[1] - c} if t[1] > c else set()
    if t[0] == 's':
        return set()
    if t[0] == 'l':
        return free(t[1], c + 1)
    r = set()
    for u in faith.kids(t):
        r |= free(u, c)
    return r

def subst_multi(t, m, d):
    """t with each free index i (under d binders: i - d) replaced by m[i - d], shifted under the binders."""
    if t[0] == 'v':
        if t[1] <= d:
            return t
        return faith.shift(d, 1, m[t[1] - d])
    if t[0] == 's':
        return t
    if t[0] == 'l':
        return ('l', subst_multi(t[1], m, d + 1))
    return faith.rebuild(t, [subst_multi(u, m, d) for u in faith.kids(t)])

class Exporter:
    def __init__(self):
        self.symbols = {}         # name in the script -> Dedukti name
        self.decls = []           # declarations of symbols and axioms, in order
        self.axioms = {}          # (a, b, depth) -> Dedukti name
        self.axiom_notes = []     # comments for the axioms
        self.sealed = {}          # id of a node l = r read for a true sealed assertion -> its proof P
        self.lemma_names = {}     # (l, r) of a closed sealed node -> name of the theorem already written
        self.keep = []            # keeps these nodes alive (their ids stay valid)
        self.done = {}            # id of a defined value -> (Dedukti name, L, R)
        self.body = []            # theorems
        self.spines = {}          # #k -> (a, b, fs): axiom nodes replaced before the reduction of @
        self.names = set(RESERVED)

    # ---- names
    def fresh(self, base):
        n = re.sub(r'[^A-Za-z0-9_]', '_', base)
        if n in self.names or not re.match(r'[A-Za-z_]', n) or re.match(r'x[0-9]+$', n):
            n = 'pl_' + n
        k = n; i = 1
        while k in self.names:
            i += 1; k = '%s_%d' % (n, i)
        self.names.add(k)
        return k
    def symbol(self, s):
        if s not in self.symbols:
            d = self.fresh(s)
            self.symbols[s] = d
            self.decls.append('%s : tm.' % d)
        return self.symbols[s]

    # ---- terms: ctx is the list of the names of the bound variables, innermost first
    def term(self, t, ctx):
        k = t[0]
        if k == 'v':
            if t[1] > len(ctx):
                raise ExportError('free De Bruijn index %d' % t[1])
            return ctx[t[1] - 1]
        if k == 's':
            return self.symbol(t[1])
        if k == 'l':
            x = 'x%d' % len(ctx)
            return '(lam (%s => %s))' % (x, self.term(t[1], [x] + ctx))
        if k == 'a':
            return '(app %s %s)' % (self.term(t[1], ctx), self.term(t[2], ctx))
        if k in ('eq', 'semi'):
            return '(%s %s %s)' % (CONS[k], self.term(t[1], ctx), self.term(t[2], ctx))
        return '(%s %s)' % (CONS[k], self.term(t[1], ctx))

    # ---- proofs of t = t' by one step of reduction, as faith.step and faith.eta choose it
    def step(self, t, ctx, eta):
        k = t[0]
        if not eta and k == 'a' and t[1][0] == 'l':
            x = 'x%d' % len(ctx)
            r = faith.beta(t[1][1], t[2])
            return r, '(beta (%s => %s) %s)' % (x, self.term(t[1][1], [x] + ctx), self.term(t[2], ctx))
        if eta and k == 'l':
            b = t[1]
            if b[0] == 'a' and b[2] == ('v', 1) and not faith.occurs(1, b[1]):
                r = faith.shift(-1, 1, b[1])
                return r, '(eta %s)' % self.term(r, ctx)
        if k in ('v', 's'):
            return None
        if k == 'l':
            x = 'x%d' % len(ctx)
            s = self.step(t[1], [x] + ctx, eta)
            if s is None:
                return None
            r = ('l', s[0])
            return r, '(clam (%s => %s) (%s => %s) (%s : tm => %s))' % (
                x, self.term(t[1], [x] + ctx), x, self.term(s[0], [x] + ctx), x, s[1])
        ks = faith.kids(t)
        for i, u in enumerate(ks):
            s = self.step(u, ctx, eta)
            if s is not None:
                n = list(ks); n[i] = s[0]
                r = faith.rebuild(t, n)
                if len(ks) == 1:
                    return r, '(%s %s %s %s)' % (CONG[k], self.term(u, ctx), self.term(s[0], ctx), s[1])
                args = []
                for j, v in enumerate(ks):
                    if j == i:
                        args.append((self.term(v, ctx), self.term(s[0], ctx), s[1]))
                    else:
                        tv = self.term(v, ctx)
                        args.append((tv, tv, '(refl %s)' % tv))
                return r, '(%s %s %s %s %s %s %s)' % (CONG[k], args[0][0], args[0][1], args[1][0], args[1][1],
                                                      args[0][2], args[1][2])
        return None

    def reduce(self, t, ctx):
        """normal form n of t (faith.nf) and a proof of t = n (None if t is normal)."""
        steps = []
        for _ in range(self.fuel):
            s = self.step(t, ctx, False)
            if s is None:
                s = self.step(t, ctx, True)
                if s is None:
                    break
            steps.append((t, s[0], s[1]))
            t = s[0]
        else:
            raise ExportError('no normal form within %d steps' % self.fuel)
        if not steps:
            return t, None
        n = t
        pf = steps[-1][2]
        for (a, b, p) in reversed(steps[:-1]):
            pf = '(trans %s %s %s %s %s)' % (self.term(a, ctx), self.term(b, ctx), self.term(n, ctx), p, pf)
        return n, pf

    def joint(self, x, y, ctx):
        """a proof of x = y when they have the same normal form."""
        nx, px = self.reduce(x, ctx)
        ny, py = self.reduce(y, ctx)
        if nx != ny:
            raise ExportError('two sides matched by ; have different normal forms')
        tx, ty, tn = self.term(x, ctx), self.term(y, ctx), self.term(nx, ctx)
        if px is None:
            px = '(refl %s)' % tx
        if py is None:
            py = '(refl %s)' % ty
        return '(trans %s %s %s %s (sym %s %s %s))' % (tx, tn, ty, px, ty, tn, py)

    def trans(self, a, b, c, p, q, ctx):
        return '(trans %s %s %s %s %s)' % (self.term(a, ctx), self.term(b, ctx), self.term(c, ctx), p, q)
    def sym(self, a, b, p, ctx):
        return '(sym %s %s %s)' % (self.term(a, ctx), self.term(b, ctx), p)

    # ---- proofs: returns (L, R, Dedukti proof of eq L R), as faith.concl computes L and R
    def proof(self, e, ctx):
        if id(e) in self.done:
            name, L, R = self.done[id(e)]
            return L, R, name
        k = e[0]
        if k in ('v', 's'):
            t = self.term(e, ctx)
            return e, e, '(refl %s)' % t
        if k == 'l':
            x = 'x%d' % len(ctx)
            L, R, p = self.proof(e[1], [x] + ctx)
            return ('l', L), ('l', R), '(clam (%s => %s) (%s => %s) (%s : tm => %s))' % (
                x, self.term(L, [x] + ctx), x, self.term(R, [x] + ctx), x, p)
        if k == 'a':
            sp = self.spine(e)
            if sp is not None:
                sym, args = sp
                L, R = self.instance(sym, args)
                P = self.instance(sym, args, True)
                if P is not None:     # instance of a sealed node: proved by the instance of its proof
                    L2, R2, p = self.proof(P, ctx)
                    if (L2, R2) != (L, R):
                        raise ExportError('the proof of a sealed assertion does not conclude its statement')
                    return L, R, p
                a, b, fs, _ = self.spines[sym]
                name = self.schema(a, b, fs)
                return L, R, '(%s%s)' % (name, ''.join(' ' + self.term(self.decode(u), ctx) for u in args))
            L1, R1, p = self.proof(e[1], ctx)
            L2, R2, q = self.proof(e[2], ctx)
            return ('a', L1, L2), ('a', R1, R2), '(capp %s %s %s %s %s %s)' % (
                self.term(L1, ctx), self.term(R1, ctx), self.term(L2, ctx), self.term(R2, ctx), p, q)
        if k == 'eq':
            if id(e) in self.sealed:
                return self.lemma(e, ctx)
            return e[1], e[2], self.axiom(e[1], e[2], ctx)
        if k == 'dol':
            L, R, p = self.proof(e[1], ctx)
            nL, pl = self.reduce(L, ctx)
            nR, pr = self.reduce(R, ctx)
            if pr is not None:
                p = self.trans(L, R, nR, p, pr, ctx)
            if pl is not None:
                p = self.trans(nL, L, nR, self.sym(L, nL, pl, ctx), p, ctx)
            return nL, nR, p
        if k == 'red':
            return self.proof(faith.nf(self.encode(e[1])), ctx)
        if k == 'semi':
            a, b, p = self.proof(e[1], ctx)
            c, d, q = self.proof(e[2], ctx)
            if faith.equiv(a, c):      # b = a = c = d
                return b, d, self.trans(b, a, d, self.sym(a, b, p, ctx),
                                        self.trans(a, c, d, self.joint(a, c, ctx), q, ctx), ctx)
            if faith.equiv(b, c):      # a = b = c = d
                return a, d, self.trans(a, b, d, p, self.trans(b, c, d, self.joint(b, c, ctx), q, ctx), ctx)
            if faith.equiv(a, d):      # b = a = d = c
                return b, c, self.trans(b, a, c, self.sym(a, b, p, ctx),
                                        self.trans(a, d, c, self.joint(a, d, ctx), self.sym(c, d, q, ctx), ctx),
                                        ctx)
            if faith.equiv(b, d):      # a = b = d = c
                return a, c, self.trans(a, b, c, p,
                                        self.trans(b, d, c, self.joint(b, d, ctx), self.sym(c, d, q, ctx), ctx),
                                        ctx)
            d = self.decode(e)
            return d, d, '(refl %s)' % self.term(d, ctx)
        raise ExportError('unknown node %r' % (k,))

    # ---- axioms: an axiom node a = b is a schema over its free De Bruijn indices fs (1 = innermost binder)
    def schema(self, a, b, fs):
        """name of the Dedukti axiom  y1 : tm -> ... -> ym : tm -> eq A B, A and B with yj for index fs[j]."""
        fake = [None] * max(fs or [0])
        for j, f in enumerate(fs):
            fake[f - 1] = 'y%d' % (j + 1)
        ty = '%seq %s %s' % (''.join('y%d : tm -> ' % (j + 1) for j in range(len(fs))),
                             self.term(a, fake), self.term(b, fake))
        if ty not in self.axioms:
            name = self.fresh('ax%d' % (len(self.axioms) + 1))
            self.axioms[ty] = name
            self.decls.append('%s : %s.' % (name, ty))
            self.axiom_notes.append((name, faith.show(a) + ' = ' + faith.show(b), len(fs)))
        return self.axioms[ty]

    def axiom(self, a, b, ctx):
        fs = sorted(free(('eq', a, b), 0))
        name = self.schema(a, b, fs)
        return '(%s%s)' % (name, ''.join(' ' + ctx[f - 1] for f in fs)) if fs else name

    # ---- @: the proof term is reduced; each axiom node with free indices is first replaced by a spine
    # (#k v_f1 ... v_fm #D), so that the reduction instantiates it: after the reduction, the spine
    # (#k t1 ... tm #D) is the instance of schema k on t1 ... tm. #D prevents an eta step that the axiom
    # node does not allow.
    def encode(self, t):
        k = t[0]
        if k in ('v', 's'):
            return t
        if k == 'eq':
            fs = sorted(free(t, 0))
            if not fs:
                return t
            sym = '#%d' % len(self.spines)
            self.spines[sym] = (t[1], t[2], fs, self.sealed.get(id(t)))
            r = ('s', sym)
            for f in fs:
                r = ('a', r, ('v', f))
            return ('a', r, ('s', '#D'))
        return faith.rebuild(t, [self.encode(u) for u in faith.kids(t)])

    def spine(self, t):
        """(symbol, arguments) if t is a spine (#k t1 ... tm #D), else None."""
        args = []
        while t[0] == 'a':
            args.append(t[2]); t = t[1]
        if t[0] != 's' or t[1] not in self.spines:
            return None
        args.reverse()
        a, b, fs, P = self.spines[t[1]]
        if len(args) > len(fs) + 1:
            return None           # an instance applied to arguments: the spine is the function part
        if len(args) != len(fs) + 1 or args[-1] != ('s', '#D'):
            raise ExportError('an axiom instance lost its form during the reduction')
        return t[1], args[:-1]

    def instance(self, sym, args, proof=False):
        a, b, fs, P = self.spines[sym]
        m = dict(zip(fs, [self.decode(u) for u in args]))
        if proof:
            return subst_multi(P, m, 0) if P is not None else None
        return subst_multi(a, m, 0), subst_multi(b, m, 0)

    def decode(self, t):
        if t[0] in ('v', 's'):
            return t
        sp = self.spine(t) if t[0] == 'a' else None
        if sp is not None:
            L, R = self.instance(*sp)
            return ('eq', L, R)
        return faith.rebuild(t, [self.decode(u) for u in faith.kids(t)])

    def lemma(self, e, ctx):
        """a sealed node: proved by its proof P (a named theorem when it is closed)."""
        key = (e[1], e[2])
        if key in self.lemma_names:
            return e[1], e[2], self.lemma_names[key]
        L, R, p = self.proof(self.sealed[id(e)], ctx)
        if (L, R) != key:
            raise ExportError('the proof of a sealed assertion does not conclude its statement')
        if free(e, 0):
            return L, R, p
        name = self.fresh('lemma%d' % (len(self.lemma_names) + 1))
        self.body.append('(; sealed: %s ;)\nthm %s : eq %s %s\n  := %s.' % (
            faith.show(L) + ' = ' + faith.show(R), name, self.term(L, []), self.term(R, []), p))
        self.lemma_names[key] = name
        return L, R, name

    def seal(self, node, P):
        self.sealed[id(node)] = P
        self.keep.append(node); self.keep.append(P)

    # ---- statements of the script
    def statement(self, name, e):
        try:
            L0, R0 = faith.concl(e)
        except RecursionError:
            raise ExportError('%s: recursion too deep' % name)
        except Exception:
            raise ExportError('%s: no normal form within %d steps' % (name, self.fuel))
        L, R, p = self.proof(e, [])
        if (L, R) != (L0, R0):
            raise ExportError('the derivation does not give the conclusion computed by faith')
        if id(e) in self.done and self.done[id(e)][0] == p:
            return
        d = self.fresh(name)
        self.body.append('(; %s ;)\nthm %s : eq %s %s\n  := %s.' % (
            faith.show(L) + ' = ' + faith.show(R), d, self.term(L, []), self.term(R, []), p))
        self.done[id(e)] = (d, L, R)

def unsupported(enonce):
    """the characters of a statement that faith does not read (operators of pl-v12 such as / \\ ? ~ ` %,
    the unknown _), or None."""
    reste = re.sub(r"\[|\]|\(|\)|\*|'|=|;|\$|@|\^|\|\||\||&|\s", ' ', enonce)
    mots = [w for w in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', reste) if w == '_']
    autres = re.sub(r'[A-Za-z0-9_]+|\s', '', reste)
    if autres or mots:
        return ' '.join(sorted(set(autres) | set(mots)))
    return None

def export(texte, fuel=20000):
    ex = Exporter()
    original = faith.assertion
    def assertion(S, P, scelle=False):
        r = original(S, P, scelle)
        if scelle and r is not P:
            ex.seal(r, P)
        return r
    faith.assertion = assertion
    abstrait_original = faith.abstrait
    def abstrait(v, t, k):     # a sealed node rewritten by an abstraction stays sealed, with its proof
        r = abstrait_original(v, t, k)
        if id(t) in ex.sealed:
            ex.seal(r, abstrait_original(v, ex.sealed[id(t)], k))
        return r
    faith.abstrait = abstrait
    nf_original = faith.nf
    faith.nf = lambda t, fuel=fuel: nf_original(t, fuel)
    ex.fuel = fuel
    n = 0
    try:
        for enonce in re.sub(r'#[^\n]*', '', texte).split('.'):
            enonce = enonce.strip()
            if not enonce:
                continue
            m = re.match(r'[&{]\s*([A-Za-z_][A-Za-z0-9_]*)\s+(.*)$', enonce, re.S)
            u = unsupported(m.group(2) if m else enonce)
            if u:
                raise ExportError('not read by faith (%s): %s' % (u, ' '.join(enonce.split())[:200]))
            try:
                e = faith.parse(m.group(2) if m else enonce)
            except Exception:
                raise ExportError('cannot read: ' + ' '.join(enonce.split()))
            ex.keep.append(e)
            if m:
                faith.macros[m.group(1)] = e
                name = m.group(1)
            else:
                n += 1
                name = 'expr%d' % n
            ex.statement(name, e)
    finally:
        faith.assertion = original
        faith.abstrait = abstrait_original
        faith.nf = nf_original
    out = ['(; Exported from Proof Logic by dedukti_export.py. ;)', THEORY,
           '(; Symbols and axioms of the script. ;)']
    out += ex.decls
    for (name, txt, k) in ex.axiom_notes:
        out.append('(; %s : %s%s ;)' % (name, txt, ' (schema over %d term%s)' % (k, 's' if k > 1 else '') if k else ''))
    out.append('')
    out += ex.body
    return '\n'.join(out) + '\n', ex

def main():
    args = sys.argv[1:]
    sortie = None; dk = None; fichiers = []; fuel = 20000
    i = 0
    while i < len(args):
        if args[i] == '-o' and i + 1 < len(args):
            sortie = args[i + 1]; i += 2
        elif args[i] == '--fuel' and i + 1 < len(args) and args[i + 1].isdigit():
            fuel = int(args[i + 1]); i += 2
        elif args[i] == '--check' and i + 1 < len(args):
            dk = args[i + 1]; i += 2
        elif args[i].startswith('-'):
            print('unknown option: ' + args[i]); sys.exit(2)
        else:
            fichiers.append(args[i]); i += 1
    if len(fichiers) != 1 or (dk and not sortie):
        print('usage: python3 dedukti_export.py FILE.prf [-o OUT.dk] [--check DK] [--fuel N]   (--check needs -o)')
        sys.exit(2)
    try:
        texte = open(fichiers[0]).read()
    except OSError:
        print('Cannot open file %s.' % fichiers[0]); sys.exit(1)
    try:
        dkt, ex = export(texte, fuel)
    except ExportError as err:
        print('error: %s' % err); sys.exit(2)
    if sortie is None:
        sys.stdout.write(dkt); sys.exit(0)
    open(sortie, 'w').write(dkt)
    print('%s: %d symbols, %d axioms, %d theorems' % (sortie, len(ex.symbols), len(ex.axioms), len(ex.body)))
    for (name, txt, k) in ex.axiom_notes:
        print('  axiom %s: %s%s' % (name, txt, ' (schema over %d term%s)' % (k, 's' if k > 1 else '') if k else ''))
    if dk:
        r = subprocess.run([dk, 'check', sortie], capture_output=True, text=True)
        msg = (r.stdout + r.stderr).strip()
        msg = re.sub(r'\x1b\[[0-9;]*m', '', msg)
        print(msg)
        sys.exit(0 if r.returncode == 0 else 1)

if __name__ == '__main__':
    main()
