# Lemma library (--library, --lemma, --generalize) — user guide

*French version: [library_fr.md](library_fr.md).*

The search programs (`backward_chaining.py`, `forward_chaining.py`, `equational_search.py`,
`congruence_closure.py`, `hilbert.py`) and `prove.py` can **keep the theorems they prove**. A theorem is written into a library as a
proof logic definition `& NAME (proof).`. With `--library`, they read it again and use it as an axiom.

The kernel needs nothing new for this. A definition is read through its conclusion, which the kernel
computes. A lemma that concludes `L = R` is therefore used like the axiom `L = R`. A proof under `^a ^b`
concludes `^a ^b L = ^a ^b R`, which has the form of the axiom `^a ^b (L = R)`. The library stays external
to the kernel. Each lemma is checked by `faith.py` (and by pl with `--pl`) before it is written, and
again in every proof that uses it.

## 1. Options

| Option | Meaning |
|---|---|
| `--library LIB.prf` | Read `LIB.prf` after the script. Its lemmas are used as axioms, and tried first. |
| `--lemma NAME` | Once the proof is found and checked, append it to `LIB.prf` as `& NAME (proof).` (needs `--library`; the file is created if it does not exist). |
| `--generalize C1,C2,…` | With `--lemma`: the constants `C1`, `C2`, … become bound variables, `& NAME ^C1 ^C2 (proof).`, a lemma for every value. |

Each entry of the library has a comment line with its statement and the program that found it:

```
# inv_mul: ^a ^b (inv (mul a b) = mul (inv b) (inv a))   (equational_search.py)
& inv_mul (^a ^b ($((((((((((inv (mul a b) ; neutre_d (inv (mul a b))) ; … ; mul (neutre_g (inv b)) (inv a))))).
```

**Checks before writing.** The lemma is recorded only if all of these hold. Otherwise nothing is written,
and the program exits with code 3.
- The proof passed its checks.
- `faith` computes the expected conclusion for the lemma, generalized if asked.
- With `--pl`, pl reads the script, the library and the new entry, and gives the lemma the conclusion of
  its statement (line `pl-v15 check of lemma NAME: ok`). For a generalized lemma, pl checks its instance
  on the constants themselves, `$(NAME a b)` against `l = r`: this is equivalent, since they are arbitrary,
  and pl-v12 wrongly eta-reduces a statement such as `^p (imp p p)` into `imp *`.

**Generalization.** Only an *arbitrary* constant can be generalized: one that is no symbol of the script or the library (a bound
variable of the same name does not count), so no axiom says anything about it. Otherwise the option is refused before the search
(code 2). The kernel then checks that the conclusion is the generalized goal. In a group, `a` and `b` in
`inv (mul a b) = mul (inv b) (inv a)` are arbitrary. In `axioms_seq_classical.prf`, the atoms are arbitrary,
so `⊢ p ∨ ¬p` proved for `p` holds for every formula.

**Auxiliary definitions.** These are the shared sub-proofs of `--share` (`lemma1`, …) and the rules of the
completion (`kb7`, …). They are written before the lemma and renamed `NAME_lemma1`, `NAME_kb7`, … so that
two lemmas never clash. `--generalize` cannot be combined with `--share`: a shared sub-proof would keep the
constant.

**Lemmas first.** The lemmas of the library are tried before the axioms. A goal that is an instance of a
lemma is proved in one step, as with a `simp` lemma. For faith, each lemma is recorded as the axiom
`L = R` it proves, so a proof that uses it does not check its proof again (faith has no cache).

**Refused** (code 2):
- `--lemma` without `--library`, or `--generalize` without `--lemma`;
- a name already used in the script or the library;
- a library that is the input script;
- a constant to generalize that occurs in the script or the library, or not in the goal;
- `--generalize` with `--share`;
- a goal with variables `?x`.

## 2. Examples

From `python/`, with `T=../tests/scripts` (these are the `lemma` cases of `tests/run_tests.sh`).

**Group: a lemma that avoids a long search.** `inv (mul a b) = mul (inv b) (inv a)` needs 9 rewriting steps
(747 terms explored):

```
python3 equational_search.py $T/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --library groupe_lib.prf --lemma inv_mul --generalize a,b --pl ../src/pl-v15
```

Without the library, `inv (mul (mul c d) f) = mul (inv f) (mul (inv d) (inv c))` reaches the limit of
20000 terms (0.8 s). With it, the proof has 2 steps (6 terms, 0.05 s):

```
python3 equational_search.py $T/axioms_groupe.prf "inv (mul (mul c d) f)" "mul (inv f) (mul (inv d) (inv c))" --library groupe_lib.prf
proof (2 rewriting steps, 6 terms explored): $(((inv (mul (mul c d) f) ; inv_mul (mul c d) f) ; mul (inv f) (inv_mul c d)))
```

Adding `--lemma inv_mul3 --generalize c,d,f` records this proof too: a lemma proved with a lemma. The same
goal then takes 1 step, `inv_mul3 c d f`.

**Completion.** With `--complete`, the rules of the completion the proof uses are written too
(`im_kb2`, …, `im_kb7`):

```
python3 equational_search.py $T/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --complete --library kb_lib.prf --lemma im --generalize a,b
```

**Sequent calculus: excluded middle for every formula.**

```
python3 backward_chaining.py ../scripts/axioms_seq_classical.prf "seq nil (cons (or p (not p)) nil)" --term-depth 4 --library seq_lib.prf --lemma tiers --generalize p
python3 backward_chaining.py ../scripts/axioms_seq_classical.prf "seq nil (cons (or (imp (and q r) (or q r)) (not (imp (and q r) (or q r)))) nil)" --term-depth 7 --library seq_lib.prf
proof (depth 1, 1 passes): $(tiers (imp (and q r) (or q r)))
```

**Facts and closed equations.** A closed lemma is a fact for the chainings and a hypothesis for the
congruence closure:

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --library famille_lib.prf --lemma gac
python3 congruence_closure.py $T/axioms_congruence.prf "f a" "a" --library cc_lib.prf --lemma fa
python3 congruence_closure.py $T/axioms_congruence.prf "g (f a) d" "g a d" --library cc_lib.prf
proof (congruence closure, 1 step; …): (g (f a) d ; ((g (f a) ; g ((f a ; fa)))) d)
```

**Reading a library with pl.** The script followed by its library is an ordinary script:

```
cat $T/axioms_groupe.prf groupe_lib.prf > all.prf && ../src/pl-v15 -Q all.prf
```

**Hilbert-style search.** For `hilbert.py`, a generalized lemma is a schema (`schema id: imp x0 x0`):

```
python3 hilbert.py ../scripts/axioms_prop-v10.prf "imp p p" --library prop_lib.prf --lemma id --generalize p
python3 hilbert.py ../scripts/axioms_prop-v10.prf "imp (imp q r) (imp q r)" --library prop_lib.prf
proof (1 steps, 0 passes, 1 facts): $(id (imp q r))
```

**prove.py.** The options are checked once, then passed to each attempt. The analysis counts the lemmas
among the axioms, and only the attempt that finds the proof records the lemma (none with `--plan`):

```
python3 prove.py $T/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --library groupe_lib.prf --lemma inv_mul --generalize a,b
python3 prove.py $T/axioms_groupe.prf "inv (mul (mul c d) f)" "mul (inv f) (mul (inv d) (inv c))" --library groupe_lib.prf
```

## 3. Limits

- In a sequent calculus, a theorem `⊢ F` is used directly only when it is an instance of the goal. To use
  it as a premise, a cut rule is needed (sound in G3c, but not in `axioms_sets_quant.prf` without its guard
  `pr`).
- The library is not selected: every lemma is tried. With many lemmas, the search slows down.
- A lemma with variables `?x` in the goal is not possible: give constants and `--generalize`.
