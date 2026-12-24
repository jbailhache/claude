# congruence_closure.py — user guide

*French version: [congruence_closure_fr.md](congruence_closure_fr.md). See also
[equational_search.md](equational_search.md) and [backward_chaining.md](backward_chaining.md).*

`python/congruence_closure.py` **decides** whether an equality `l = r` between two closed terms follows
from the closed equations of the script, by reflexivity, symmetry, transitivity and congruence. This is
congruence closure (Nelson-Oppen, Downey-Sethi-Tarjan): a decision procedure, with no search. The program
never stops on a limit: it gives a proof or a "no", and this "no" is definitive (unless a term contains a
lambda, see section 1).

The decision is external to the kernel. Each proof found is a proof logic expression, checked again by
`faith.py` and, with `--pl`, by the C implementation.

## 1. Principle

**Hypotheses.** Each axiom of the script whose conclusion is a closed equality `L = R` (with no head
lambda) is a hypothesis. Example (`tests/scripts/axioms_congruence.prf`):

```
& H1 (f (f (f a)) = a).
& H2 (f (f (f (f (f a)))) = a).
& H3 (b = c).
& H4 (g b d = e).
& H5 (h = k).
& Q ^x (m x x = x).
```

A quantified axiom such as `Q` (`^x (m x x = x)`) is not used. The program prints it
(`not used (not closed equations): Q`), and a "no" only holds for the other axioms.

**Terms.** Terms are curried applications: `g b d` is `((g b) d)`. The congruence rule is therefore the
one of application in the kernel: if `p` proves `a = b` and `q` proves `c = d`, then `p q` proves
`a c = b d`. It also applies to function symbols: from `h = k`, the program derives `h (f a) = k a`.
Terms are taken in βη normal form.

**Algorithm.** The subterms of the hypotheses and of the goal are put into equivalence classes
(union-find). Each hypothesis merges two classes. A signature table maps each application `u v` to the
pair (class of `u`, class of `v`). When two classes merge, the applications that use the smaller one get
a new signature, and two applications with the same signature are merged too (congruence). This stops at
a fixed point. The goal is proved if `l` and `r` are in the same class.

**Proof.** Each merge adds an edge between two terms, labelled with its reason: a hypothesis, or a
congruence between two applications (proof forest of Nieuwenhuis and Oliveras). The proof of `s = t`
follows the path from `s` to `t` in this forest: `s ; e1 ; … ; ek`, where each `ei` is the name of a
hypothesis or, for a congruence between `f1 x1` and `f2 x2`, the application `P1 P2` of the proofs of
`f1 = f2` and of `x1 = x2` (computed in the same way). A term is the proof of its own reflexivity. The
generalized transitivity `;` chains the edges in either orientation; the leading `s` orients the chain
from `s` to `t`, which a congruence needs.

**Lambdas.** A lambda (also `[*]`, which is `^x x`) is an atom: there is no congruence under a binder and
no β-reduction between classes. From `u = [*]`, the program derives `u = ^x x`, but not `u a = a`. If a
term contains a lambda, a failure is therefore not definitive: the program prints
`no proof found … (terms with lambdas: not definitive)`.

## 2. Command syntax

Run the program from the `python/` directory:

```
python3 congruence_closure.py FILE.prf "l" "r" [options]
```

| Argument | Meaning |
|---|---|
| `FILE.prf` | The script that contains the equations. |
| `"l"`, `"r"` | The two sides of the goal: closed terms (no `?x` variable). |

| Option | Description |
|---|---|
| `--pl PATH` | Also check the proof with the C implementation. |
| `--classes` | Print the classes that contain more than one term. |
| `--share` | Repeated sub-proofs defined once as lemmas (as in `equational_search.py`). |
| `--write OUT.prf` | Write the script followed by the goal and its proof (read again by `--pl`). |
| `--library LIB.prf`, `--lemma NAME`, `--generalize C1,…` | Read a lemma library after the script; record the proof found as a lemma ([library.md](library.md)). |

An unknown option is refused (`unknown option: …`, code 2).

## 3. Output and exit codes

```
not used (not closed equations): Q
proof (congruence closure, 2 steps; 16 terms, 5 hypotheses, 8 merges): ((f a ; f (((a ; H2) ; f ((f (f (f (f a))) ; f ((f (f (f a)) ; H1))))))) ; H1)
  f a
  = f (f (f a))   [congruence]
  = a   [H1]
faith check: ok
pl-v15 check: ok
```

The first line gives the proof; the next ones, the path from `l` to `r`, with the reason of each step (the
name of the hypothesis, or `congruence`).

| Code | Meaning |
|---|---|
| 0 | Proof found and checked. |
| 1 | No proof: `no proof: …` (definitive) or `no proof found: …` (a lambda in a term). |
| 2 | Goal or options not handled (variable in the goal, unknown option, unreadable script or goal). |
| 3 | A check failed. |

## 4. Examples

From `python/`, with `T=../tests/scripts`:

```
python3 congruence_closure.py $T/axioms_congruence.prf "f a" "a"                       # f³a = a, f⁵a = a ⊢ f a = a
python3 congruence_closure.py $T/axioms_congruence.prf "g c d" "e"                     # b = c, g b d = e
python3 congruence_closure.py $T/axioms_congruence.prf "h (f a)" "k a"                 # h = k: congruence on the function
python3 congruence_closure.py $T/axioms_congruence.prf "f a" "b"                       # definitive "no"
python3 congruence_closure.py $T/axioms_congruence.prf "m a a" "a"                     # "no": quantified Q not used
python3 congruence_closure.py $T/axioms_congruence.prf "g b d" "g c d" --classes
python3 congruence_closure.py $T/axioms_congruence.prf "f (f a)" "f (f (f (f a)))" --share
python3 congruence_closure.py $T/axioms_congruence_chaine.prf "g (f c0) c30" "g (f c30) c0"
python3 congruence_closure.py $T/axioms_congruence_lambda.prf "u a" "a"                # not definitive (lambda)
```

`--classes` prints, for `axioms_congruence.prf`:

```
class: a = f a = f (f a) = f (f (f a)) = f (f (f (f a))) = f (f (f (f (f a))))
class: b = c
class: e = g b d = g c d
class: h = k
class: g b = g c
```

**Comparison with `equational_search.py`.** On `f a = a`, both programs find a proof (about 0.05 s). But
`equational_search.py` searches: without `--complete`, its failure is never definitive. On a chain of 300
hypotheses `c0 = c1`, …, `c299 = c300`, `g (f c0) c300 = g (f c300) c0` is proved by the closure in 0.06 s
(proof checked again by `pl-v15`); `equational_search.py` reaches its limit of 20000 terms (0.5 s).

## 5. Limits

- Closed equations only: a quantified axiom (`^x (m x x = x)`) is not instantiated.
- No variable in the goal.
- Lambdas: atoms, with no β-reduction between classes (a failure is then not definitive).

## 6. Calling the decision from Python

As for the other programs, `recherche_preuve(fichier, l, r, opts)` does what the command line does and
returns a `Resultat` of `backward_chaining.py` (`code`, `etat`, `info`, `preuves`, `lemmes`, `ignores`):

```python
import congruence_closure as cc
res = cc.recherche_preuve('../tests/scripts/axioms_congruence.prf', 'f a', 'b')
print(res.code, res.etat)    # 1 no
```
