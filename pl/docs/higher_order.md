# Higher-order clauses: `backward_chaining.py --higher-order`

With `--higher-order`, the backward chaining unifies higher-order patterns (Miller's patterns) and
beta-reduces after unification. Clauses and goals can then contain lambdas, and quantifiers can be written
as in higher-order abstract syntax: `all (^x (p x))`, with instantiation by application (`f t`). The kernel is
not changed: the proofs are checked by faith and pl as before (they compute conclusions up to βη).

French version: [higher_order_fr.md](higher_order_fr.md).

## 1. What changes

Without the option, unification is first-order: an application `?f ?t` is a term like any other, and a
variable that gets a lambda is never applied. In `tests/scripts/axioms_ordre_sup.prf`, comprehension is written

```
& Comp ^t ^f (f t (in t (set f)) = [*]).
& R (set (^x (not (in x x)))).
& Hnaa (not (in a a) = [*]).
```

The goal `in a R` unifies with the conclusion (`f := ^x (not (in x x))`, `t := a`), but the premise `f t` stays
`(^x (not (in x x))) a`, which matches nothing. Without the option, the answer is "no proof (tabling
complete …)", given as definitive, and it is wrong. With `--higher-order`, the premise becomes
`not (in a a)` and the proof is `$(Hnaa (in a (set [not (in * *)])) ; Comp a [not (in * *)])`.

**Beta-reduction after substitution.** The resolved terms (calls, answers, proofs) are put in βη-normal
form, like goals and axioms. A variable that gets a lambda and is applied (`f t`, `f (par n)`) is therefore
replaced by the body of the lambda, with `t` in place of the bound variable.

**Miller's patterns.** Under k binders of the term, a pattern is `?F x1 … xn`, where the xi are distinct
variables bound by these binders. `?F x1 … xn =?= t` has a most general solution `?F := ^x1 … ^xn t`, if `t`
contains no other variable bound by these binders (otherwise there is no solution: a variable cannot
capture a bound variable). Examples (`tests/scripts/ordre_sup.py`):

| Pair | Unifier |
|---|---|
| `all (^x (and (?P x) (?Q x)))` and `all (^x (and (p x) (q x)))` | `P = p, Q = q` |
| `all (^x (all (^y (?F y x))))` and `all (^x (all (^y (r x y))))` | `F = ^a ^b (r b a)` |
| `all (^x ?Y)` and `all (^x (p x))` | none (`?Y` would capture `x`) |
| `all (^x (all (^y (?F x y))))` and the same with `?F y x` | `F = ^a ^b ?H` (pruning) |
| `pair ?F (?F a)` and `pair (^x (g x x)) ?Z` | `F = ^x (g x x), Z = g a a` |

η is taken into account: `^x (?F x)` and `all p` give `F = p` (a lambda against a non-lambda: η-expansion).

**Outside the patterns.** A variable applied to anything else than distinct bound variables (`?F a`,
`?f ?t` with `?t` a logic variable, `?F x x`) is unified as without the option, on the structure of the
application (`?F a =?= p a` gives `F = p`). This keeps the reading of `MP` in `safe_logic.prf` (`p q`: premise `p`,
conclusion `q`). Other solutions (`F = ^x (p a)`, projections) are lost: the search notes it, and its "no" is
then given as not definitive ("higher-order unification incomplete (non-pattern case)"). The same goes for a
pruning that is not handled (a bound variable outside the arguments of a pattern, under another variable).
With the option, a clause conclusion `f t` (`Inst ^f ^t (all f (f t) = [*])`) is allowed; it is outside the
patterns.

**Clauses with lambdas.** Without the option, a clause that contains a lambda under an application is
ignored (`imp [*] = [*]`). With it, only `[*]` under an application makes a clause ignored.

**`--term-depth`.** A call that is too deep is generalized, as without the option. Under a binder, a subterm
that contains bound variables becomes a pattern `?G x …`, not a variable alone, which could not take them.

## 2. Eigenvariables: a counter

The unification gives instantiation (left of `all`, right of `ex`), not fresh variables (right of `all`, left
of `ex`). `scripts/axioms_seq_ho.prf` (the calculus of `axioms_seq_quant.prf`) numbers them with a counter, as
`axioms_seq_peano.prf` does: `sq n G D`, where `n` is the number of the next eigenvariable `par n`. The goal
`seq G D` starts the counter at `z`:

```
& Start ^g ^d (sq z g d (seq g d) = [*]).
& AllR ^n ^f ^g ^d ^e (sel (all f) d e (sq (s n) g (cons (f (par n)) e) (sq n g d)) = [*]).
& AllL ^n ^f ^t ^g ^h ^d (sel (all f) g h (cand g d t (sq n (cons (f t) h) d (sq n g d))) = [*]).
```

`par n` is in neither `G` nor `D`, since every `par m` of the sequent has `m < n`. The candidates of `AllL`
(`cand`) are the closed terms of the atoms of the sequent, or the element `a`. To look under a quantifier, the
occurrence relation opens it with the placeholder constant `o` (`OcAll ^t ^f (oc t (f o) (oc t (all f)) = [*])`):
a term that contains `o` is not closed and is not a candidate.

All the explicit substitution of `axioms_seq_quant.prf` disappears (`sub`, the de Bruijn indices of the object
language `v z`, `cl n`), and so do the witness terms `ce f`, which contained their formula. Same verdicts as
`axioms_seq_quant.prf`, without `--term-depth` (`axioms_seq_quant.prf`: 8 to 11):

| Goal | `axioms_seq_ho.prf` |
|---|---|
| `imp (all (^x (p x))) (p a)` | proof, 0.07 s |
| `imp (all (^x (imp (p x) (q x)))) (imp (all (^x (p x))) (all (^x (q x))))` | proof, 0.3 s |
| `imp (ex (^x (all (^y (r x y))))) (all (^y (ex (^x (r x y)))))` | proof, 0.2 s |
| the converse, `imp (all (^y (ex (^x (r x y))))) (ex (^x (all (^y (r x y)))))` | definitive "no", 0.1 s |
| drinker with `ex` / with `exm (s z)` | definitive "no" / proof |
| two instances with `all` / with `allm (s z)` | definitive "no" / proof, 1 s |

The goals are written with lambdas, `seq nil (cons (imp (all (^x (p x))) (p a)) nil)`, from `python/`:

```
python3 backward_chaining.py ../scripts/axioms_seq_ho.prf "seq nil (cons (imp (ex (^x (all (^y (r x y))))) (all (^y (ex (^x (r x y)))))) nil)" --higher-order --pl ../src/pl-v15
```

Without `--higher-order`, `distr` gets a definitive "no" that is wrong (case `seqho_sans_os`): the premise
`f t` is not reduced.

## 3. In `prove.py`

The analysis lists the higher-order axioms: a variable applied inside an argument (`cons (f t) h`; not at the
head of a premise, as `p q` in `MP`), or a lambda that contains a variable (`all (^x (and (P x) (Q x)))`). A
closed lambda (`[*]`, a definition) is a constant for the first-order search. If there are any, the attempts of
the backward chaining get `--higher-order`, and those of the forward chaining (which does not beta-reduce) are
left out. In the scripts of the repository, only `axioms_seq_ho.prf` and `axioms_ordre_sup.prf` are detected.

## 4. Limits

- Backward chaining only (`forward_chaining.py` does not have the option).
- No pruning under another variable, no higher-order unification outside the patterns: the "no" is then not
  definitive.
- `--higher-order` and `--simp` cannot be combined.
- Without the option, a clause that applies a variable that gets a lambda (`Comp`, `AllL`) gives wrong
  definitive "no"s (first-order mode, unchanged).
- The counter must be written in the clauses (`sq n …`); a universal goal ("for a fresh `c`, prove …", λProlog's
  `pi`) is not available.

## 5. Tests

`tests/scripts/axioms_ordre_sup.prf` (10 cases `bc os_*`), `scripts/axioms_seq_ho.prf` (11 cases `bc seqho_*`),
the unification test `tests/scripts/ordre_sup.py` (`ordre_sup_unification`), and `prove.py` (`pv ordre_sup`,
`pvr run_ordre_sup`, `pvr run_ordre_sup_os`). The proofs are checked by pl-v12 to pl-v15.
