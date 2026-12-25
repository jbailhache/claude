# Simplification to normal forms: `simp.py` and the `--simp` option

`python/simp.py` rewrites terms to their normal forms with the equations of the script, each one oriented
by an order on terms, with no search and no completion. It is the cheapest of the methods: a goal whose
two sides have the same normal form is proved at once, with a proof that the kernel checks.

The same simplification is used by the other programs (`--simp` option of `backward_chaining.py`,
`forward_chaining.py` and `equational_search.py`) and by `prove.py`, which tries it first and then lets
the other methods work on the simplified goal.

French version: [simp_fr.md](simp_fr.md).

## 1. Principle

**Rules.** Each first-order equation `^x... (L = R)` of the script (and of the library, `--library`) is
oriented by the lexicographic path order (LPO). The precedence is the default one of
`equational_search.py --complete`: each axiom is oriented as written when possible. An equation that the
LPO cannot orient, such as commutativity `plus x y = plus y x`, is left out and listed. Value clauses
(`... = top`) are not rules. The other definitions are not used either: the ones that are not first-order
(a lambda, or a variable applied to arguments as in `s x y z = x z (y z)`), clauses `... = [*]`, guarded
clauses.

**Normal form.** A rule rewrites an instance of its left side, anywhere in the term (leftmost-outermost
position first), into the instance of its right side. Each step makes the term smaller for the LPO, so
simplification always ends. It is bounded anyway by `--max-steps N` (1000 by default).

**Proof.** A step is an instance of an axiom placed in its context, for instance
`mul a (inv_g b)` for `mul a (mul (inv b) b) = mul a e`. The proof of `l = r` is the chain
`$(l ; steps from l to the normal form ; steps from r to the normal form, backwards)`. It is checked by
faith and, with `--pl`, by pl.

**Verdict.** Equal normal forms: proof, code 0. Different normal forms: "no proof found", code 1, never
definitive. The rules are not a complete system: no critical pair is computed, as completion would do, and
the equations that are left out are not used. For instance, in the group, `mul (mul (inv a) a) b`
simplifies to `mul (inv a) (mul a b)` (associativity comes first) and not to `b`.

## 2. Command syntax

```
python3 simp.py FILE.prf "l" ["r"] [--pl PATH_TO_PL] [--max-steps N] [--trace] [--write OUT.prf]
                [--library LIB.prf [--lemma NAME [--generalize C1,C2,...]]]
```

With one term only, `simp.py` gives its normal form and the proof of `t = normal form`. `--trace` shows each
step. `--write`, `--library`, `--lemma`, `--generalize` work as in the other programs
([library.md](library.md)). The goal must be closed (no `?x` variable: code 2) and first-order (code 2).

## 3. Examples

From `python/`:

```
python3 simp.py ../tests/scripts/axioms_groupe.prf "mul (mul e a) (mul (inv b) b)" "a"
```

```
simplification rules (5):
  assoc: mul (mul ?0 ?1) ?2 -> mul ?0 (mul ?1 ?2)
  neutre_g: mul e ?0 -> ?0
  neutre_d: mul ?0 e -> ?0
  inv_g: mul (inv ?0) ?0 -> e
  inv_d: mul ?0 (inv ?0) -> e
normal form of mul (mul e a) (mul (inv b) b): a (4 step(s))
normal form of a: a (0 step(s))
proof (simp, normal form a, 4 rewriting steps): $(((((mul (mul e a) (mul (inv b) b) ; assoc e a (mul (inv b) b)) ; ...
faith check: ok
```

`"inv (inv (mul e a))" "mul a e"`: normal forms `inv (inv a)` and `a`, no proof (code 1). The rules
cannot prove `inv (inv a) = a`: it needs an expansion (`a = mul a e`, then `e = mul (inv x) x`).

## 4. The `--simp` option of the other programs

**`equational_search.py --simp`** (closed first-order goal): both sides are simplified first. If their
normal forms are equal, the proof is the chain. Otherwise the search (or the completion with `--complete`)
works on the simplified goal `l' = r'`, and the proof of the original goal is glued:
`$(l ; steps from l to l' ; (proof of l' = r') ; steps from r to r', backwards)`.

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv (mul e a))" "mul a e" --simp
```

simplifies the goal to `inv (inv a) = a` (97 terms explored instead of 116), then glues
`$(inv (inv (mul e a)) ; inv (inv (neutre_g a)) ; ($(...)) ; neutre_d a)`.

**`backward_chaining.py --simp`, `forward_chaining.py --simp`** (closed goal, `l = [*]` or `l = top`): the
goal is simplified, and so are the clauses. A Horn clause or a value clause `^x... (C = V)` whose body `C`
can be rewritten becomes a lemma

```
& simp1 (^v0 ($(((pair v0 (bon v0) ; pair (neutre v0) (bon v0)) ; Pp v0)))).
```

recorded for faith as the axiom `^v0 (C' = V)` that it proves, and given to pl with the proof. Clauses are
often written on terms in normal form while goals are not; after simplification, the two meet again. In
`tests/scripts/axioms_simp_mixte.prf`:

```
& neutre ^x (plus zero x = x).
& succ_plus ^x ^y (plus (succ x) y = succ (plus x y)).
& Pz (pair zero = [*]).
& Ps ^n (pair n (pair (succ (succ n))) = [*]).
& Pp ^n (pair (plus zero n) (bon n) = [*]).
```

`backward_chaining.py axioms_simp_mixte.prf "pair (plus (succ zero) (succ zero))"`: no proof (the goal
does not unify with `pair (succ (succ n))`); with `--simp`: the goal becomes `pair (succ (succ zero))`,
proved by `Pz`, `Ps`. The goal `bon (plus zero (succ (succ zero)))` also needs the simplified clause `simp1`.
Guarded clauses (`^x (P1 (C = [*]))`) are not simplified.

## 5. In `prove.py`

The analysis lists the simplification rules, says whether the goal can be simplified (`can be simplified`)
and, for a relational goal, which clauses can be. Then:

- **equational goal, closed, first-order, that can be simplified**: first attempt `simp.py` (0.01 s in
  general), then the attempts of `equational_search.py` with `--simp`;
- **relational goal, closed, with a goal or clauses that can be simplified**: the attempts of the chainings
  get `--simp`.

`axioms_combinateurs.prf` `f a`: proved at attempt 1 (`backward_chaining.py --simp`: `f a` rewritten to
`g b` by `eq1`, then `eq2`) instead of attempt 3 (rewriting search). With a library that holds
`inv_mul`, `inv (mul (mul c d) f) = mul (inv f) (mul (inv d) (inv c))` is proved by `simp.py` in two
steps.

## 6. Limits

- No critical pair: different normal forms say nothing (`mul (mul (inv a) a) b` and `b` in the group).
  Use `equational_search.py --complete`, which computes a complete system when there is one.
- Unoriented equations are not used, even in their decreasing instances (the ordered completion does it).
- Goals with variables and goals that are not first-order are not handled.
- `prove.py`: the chainings with `--simp` see the simplified goal only; a "no" stays the "no" of the
  chainings, which does not end the plan when there are equations.

## 7. Calling the simplification from Python

```python
import simp as sp
res = sp.recherche_preuve('../tests/scripts/axioms_groupe.prf', 'mul e a', 'a', {'pl': None})
print(res.code, res.etat, res.preuves)
```

`sp.Simp(axioms, terms, words)` builds the rules (`regles`, `non_orientees`); `normalise(t)` returns the
chain `[(t, None), (t1, p1), ...]` and whether the normal form was reached; `colle(cl, proof, cr)` glues a
proof; `simplifie_clauses(axioms, simp, words)` simplifies the clauses.
