# `prove.py`: choosing the search method and its options

`python/prove.py` looks at the axioms of a script and at the goal, and chooses which of the three search
programs to use — `backward_chaining.py`, `forward_chaining.py`, `equational_search.py` — and with which
options. It is being written in steps:

1. the three programs (and `hilbert.py`, added later) can be called from Python (`recherche_preuve`, see the section "Calling the search
   from Python" of their guides) — done;
2. analysis of the axioms and of the goal, and the plan, shown by `--plan` — done;
3. running the plan: one attempt after another until a proof or a definitive "no" — done;
4. tests and documentation of the whole, and an evaluation on all the test goals (section 6) — done.

As with the three programs, the search is external to the kernel: every proof found is checked again by
`faith` and, with `--pl`, by `pl`.

## Usage

From `python/`:

```
python3 prove.py FILE.prf "l" ["r"] [--plan] [--verbose] [--times] [--time-limit S]
                 [--pl PATH_TO_PL] [--share] [--write OUT.prf]
```

`r` defaults to `[*]`. Without option, the plan is run (section 4).

| Option | Effect |
|---|---|
| `--plan` | shows the analysis and the plan, searches nothing |
| `--verbose` | shows the analysis and the plan, then runs it, with the whole output of every attempt (lines marked by a vertical bar) |
| `--times` | shows the time of each attempt |
| `--time-limit S` | at most `S` seconds per attempt (default 10) |
| `--pl PATH` | each proof found is also checked by the C implementation `PATH` |
| `--share` | sub-proofs written several times are defined once as lemmas |
| `--write OUT.prf` | the proof found is written, with the input script, to `OUT.prf` |
| `--library LIB.prf`, `--lemma NAME`, `--generalize C1,…` | passed to each attempt: lemma library read after the script, proof found recorded as a lemma ([library.md](library.md)) |

Exit code: 0 proof (or answers) found and checked, 1 no proof (definitive or not), 2 goal not handled,
wrong options, or a definition or the goal cannot be read (unbalanced parentheses: the message names the
definition), 3 a check failed.

A definition whose sides have no normal form within 500 reduction steps (a fixed point such as
`Y [imp * false]` in `axioms_contrad-v12.prf`) is listed under "without a normal form (not used)" and
ignored by all the programs (before, reading it never ended, even with `--plan`). The axioms of the
scripts need at most 3 steps.

**Axioms written for the kernel.** An axiom such as `MP (imp [*] = [*])` (`axioms_prop-v10.prf`,
`axioms_lob.prf`) is used by the kernel through substitution in context: from `imp p q = [*]` and
`p = [*]`, it gets `imp [*] q = [*]`, that is `q = [*]`. The chainings would read it as the useless fact
`imp [*]`: they ignore it (`axiom ignored (a lambda term such as [*] in the clause, ...)`), and since it is
an equation for `prove.py`, their "no" no longer ends the plan. The rewriting may then use it:
`prove.py ../scripts/axioms_prop-v10.prf "imp p p"` finds a proof at attempt 7 (`imp p p = imp [*] (imp p p)`
by `MP` backwards, then `AK`, `AS`). Before, the answer was a wrong definitive "no". Such axioms are best
rewritten as clauses for the search, as in `scripts/axioms_lob_search.prf`
(`MP ^p ^q (imp p q (p q) = [*])`).

**`hilbert.py` for these axioms.** When the goal is `l = [*]` and the script has such a modus ponens
(`S [*] = [*]`, `S` a symbol used with two arguments elsewhere) and at least one schema, the analysis
shows `modus ponens written for the kernel: MP (imp [*] = [*]), used by hilbert.py`, and the plan starts
with `hilbert.py --max 1000` ([hilbert.md](hilbert.md)): a Hilbert-style forward search where modus ponens
is a primitive rule, with proofs written as in the script (`$(MP B ; (imp HA B ; HAB))`).
`prove.py ../scripts/axioms_ltn.prf "f"` and `prove.py ../scripts/axioms_prop-v10.prf "imp p p"` are proved
at attempt 1 (0.01 s; without it, `f` was not proved, and `imp p p` at attempt 7 by rewriting). The limit
of 1000 facts keeps a failure short: about 4 s on `axioms_lob.prf`. Its "no proof found" is never
definitive. `--share` is not given to it.

**Give it the axioms only.** Most scripts of `scripts/` contain both the axioms of a theory and the
proofs of theorems (and expressions to compute). The search needs the axioms only: the proofs are not
axioms, and some of them use operators or unknowns `_` that the search does not handle. `axioms.py`
writes, for each such script `FOO.prf`, a script `axioms_FOO.prf` next to it, with the axioms and the
term definitions they may use (like `I [*]` or the combinators), each with the comment lines above it:

```
python3 axioms.py ../scripts/*.prf             (writes axioms_FOO.prf for each script that needs one)
python3 axioms.py --check ../scripts/lob.prf   (only says what is kept and left out)
python3 prove.py ../scripts/axioms_safe_logic.prf "imp p1 p1"
```

A definition is an axiom if it contains an equality (`l = r`, at the top or under premises as in
`AK ^p ^q (prop p (... = I))`) and no proof operator (`` ; $ / \ ` ? @ ~ | `` and the unknown `_`) and no name of an
axiom or theorem; a term definition if it has neither; otherwise it is a theorem (`Step3 $(A3 (nec L) C)`).
A line without `&` is an expression to compute. Scripts without any axiom (`fac.prf`, `rep.prf`, ...) get no
`axioms_` copy. Scripts that already contain axioms only are themselves named `axioms_*.prf`
(`scripts/axioms_clauses.prf`, `scripts/axioms_lob_search.prf`, `python/axioms_famille.prf`, the scripts of
`tests/scripts/`): `axioms.py` finds nothing to remove in them. `scripts/` has 22 written `axioms_` scripts.

The last three options are those of the three search programs, with the same meaning (see their guides).
`prove.py` gives them to every attempt, but only the attempt that finds the proof uses them: the others
find nothing to check, share or write. The command line shown for that attempt contains them, so that it
can be run alone with the same result.

### `--pl PATH`

**What it does.** Every proof found is always checked by `faith.py`, the Python implementation of the
kernel (`faith check: ok`). With `--pl`, it is also checked by a compiled C implementation, the reference
one: the input script is run by `PATH`, followed by the goal and the proof, and the conclusion of the proof
must be that of the goal (`pl-v15 check: ok`). With `--write`, the written script is run again by `PATH`.

**When to use it.** When the proof must be accepted by the reference implementation and not only by
`faith.py`: before publishing a proof or keeping it in a script. `PATH` must be an executable (compile it
first: `cd ../src && make`); otherwise `prove.py` stops at once (exit code 2), before any attempt.

If a check fails, the attempt ends with exit code 3, and the plan stops there: a proof that a kernel
refuses is a fault of the search program, not a reason to try another one.

```
$ python3 prove.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
attempt 1/2: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
  -> proof found
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
proof found by attempt 1: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
```

### `--share`

**What it does.** The sub-proofs that would be written several times in the proof are defined once, as
lemmas `& lemma1 (...).` printed before the proof, and replaced by their name. Only what makes the text
shorter is named, and the message `sharing: N lemma(s), X characters instead of Y` gives the gain. The
proof with the lemmas is checked as the proof without them (by `faith.py`, and by `pl` with `--pl`).

**When to use it.** For long proofs that repeat sub-proofs, which is frequent with the chainings (the same
`prop` or `thm` lemma used several times); the gain is smaller for rewriting proofs, whose repeated parts
are mostly contexts that differ from one step to the next. If nothing is worth naming, the proof is
unchanged.

```
$ python3 prove.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
attempt 1/2: python3 backward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
  -> proof found
& lemma1 ($(p3 ($(p4 (ancestor dave eve) ; anc1 dave eve) (ancestor charles eve)) ; anc2 charles dave eve)).
sharing: 1 lemma(s), 223 characters instead of 307
proof (depth 5, 1 passes): $($(p2 (lemma1 (ancestor brenda eve)) ; anc2 brenda charles eve) (lemma1 (common brenda charles eve)) ; com brenda charles eve)
faith check: ok
proof found by attempt 1: python3 backward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
```

### `--write OUT.prf`

**What it does.** When a proof is found, the attempt writes to `OUT.prf` the input script, followed by a
comment naming the program that found the proof and the goal, the lemmas if any (`--share`, rules of the
completion), then the goal `$((l) = (r)).` and its proof — or, for a goal with variables, each answer with
its proof. The written script can be read again by the C implementation (checked at once with `--pl`) or
by the search programs, whose lemmas then become axioms (a library). Nothing is written if no proof is
found or if a proof fails its check. `OUT.prf` must differ from the input script; otherwise `prove.py`
stops at once (exit code 2).

**When to use it.** To keep a proof found, as a Proof Logic script.

```
$ python3 prove.py axioms_famille.prf "grandparent allan charles" --write gp.prf --pl ../src/pl-v15
attempt 1/2: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15 --write gp.prf
  -> proof found
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
script written: gp.prf (1 proof(s))
pl-v15 check of gp.prf: ok
proof found by attempt 1: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15 --write gp.prf
```

End of `gp.prf`:

```
# ---- Proofs found by backward_chaining.py, goal: grandparent allan charles ----
$((grandparent allan charles) = ([*])).
$(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles).
```

## 1. Analysis of the axioms

Each definition `& name expr.` of the script is classified:

| Kind | Example | Used by |
|---|---|---|
| Horn clause `... = [*]` | `& gp ^x ^y ^z (parent x y (parent y z (grandparent x z)) = [*]).` | the chainings, and the rewriting (as an equation `L = [*]`) |
| guarded clause `^x... (P1 (... (C = [*])))` | `AK` of `scripts/axioms_clauses.prf` | the chainings |
| value clause `... = V`, `V` a closed mark | `RPA ... = top` of `scripts/safe_logic.prf` | the chainings |
| clause with a variable premise | `MP` of `safe_logic.prf` | the chainings (higher order) |
| equation `L = R`, `R` not `[*]` | `mul (inv x) x = e` | `equational_search.py` |
| other definition | `& I [*].` | none |

A value clause `... = V` is only one when `V` is a mark that occurs nowhere else, like `top`: in
`tests/scripts/axioms_groupe.prf`, `mul (inv x) x = e` is an equation, since `e` also occurs in `mul e x = x`.
Equations are also described as:

- **not first-order**: a side has a lambda, or a variable applied to arguments (`s x y z = x z (y z)`);
  completion does not use them;
- **permutative**: both sides are equal up to a permutation of the variables, as for commutativity
  `plus x y = plus y x`; no order can orient them, so only the ordered completion (`--ordered`) handles them;
- **expansive**: a side is a variable alone (`mul e x = x`), or one side has variables that the other one
  does not have (`mul (inv x) x = e`); the rewriting search uses these directions from left to right too;
- **also read as clauses by the chainings**: `^x (mul e x = x)` is accepted by `backward_chaining.py` as
  a clause, because `^x x` is `[*]`; `f a = g b` is accepted as a value clause. In both cases it is an
  equation for `prove.py`.

## 2. Analysis of the goal

The goal `l = r` is **relational** when `r` is `[*]` or the value `V` of a value clause (`top`), and
**equational** otherwise. It is **closed** or has **variables** `?x`.

For a relational goal, only the clauses relevant to the goal are looked at: those whose conclusion has the
signature (head symbol, number of arguments) of the goal, then of their premises, and so on (as in
`forward_chaining.py`). They tell:

- whether there are **function symbols** — an argument that is neither a symbol nor a variable, as
  `imp p q` in `thm (imp p q)` — or **variable premises**. Without either (**Datalog**), the chainings
  always terminate and their "no" is definitive. Otherwise, terms must be bounded with `--term-depth N`;
- the **deepest argument** of the goal and of these clauses: the first value of `N`;
- the **constants** of these clauses that do not occur in the goal. For `imp p1 p1` in `safe_logic.prf`,
  these are `p2`, `p3`, `bot`: the first attempts exclude them (`--exclude`), which makes the search much
  smaller. When the goal has no constant at all (`imp ?x ?x`), the first constant of the clauses (`p1`) is
  kept: excluding all of them would leave no answer.

## 3. The plan

The plan is a list of attempts, from the cheapest to the most general. Each attempt is shown with the
command line that would run it alone, and with the reason for it.

**Modus ponens written for the kernel** (goal `l = [*]`): first `hilbert.py --max 1000` (section 1).

**Higher-order axioms** ([higher_order.md](higher_order.md)): if a clause applies a variable inside an argument
(`cons (f t) h`) or has a lambda that contains a variable, the attempts of the backward chaining get
`--higher-order`, and those of the forward chaining are left out (it does not beta-reduce).

**Simplification** ([simp.md](simp.md)): the first-order equations that the LPO orients are simplification
rules (line `simplification rules` of the analysis). A closed equational goal that they rewrite (`can be
simplified`) is first given to `simp.py` (normal forms, 0.01 s in general), and the attempts of
`equational_search.py` get `--simp`: they work on the simplified goal, and the proof of the original goal is
glued. For a closed relational goal, if the goal or some clauses can be simplified, the attempts of the
chainings get `--simp` (goal and clauses simplified). `axioms_combinateurs.prf` `f a`: attempt 1 instead of 3.

**Relational goal, Datalog**: `backward_chaining.py`, then `forward_chaining.py` in case the former reaches
its limit.

**Relational goal with function symbols or variable premises**: `backward_chaining.py` with
`--term-depth N` for `N`, `N + 1`, `N + 2`, first with the excluded constants if there are any, then
without them; without exclusion, at each depth `forward_chaining.py --term-depth N --magic` (goal-directed
saturation), then `backward_chaining.py`, each with `--max 20000`. Trying `--magic` at each depth, and
not only at `N + 2` after all the backward attempts, is what proves `scripts/axioms_lob_search.prf` (section 7).

**Relational goal and equations among the axioms**: then `equational_search.py`. The chainings do not use
the equations, so their "no" does not end the plan.

**Equational goal, closed**: `equational_search.py --max 2000` (small goals are proved at once); then,
if there are first-order equations and the goal is first-order, `--complete` (`--ordered` if an equation
is permutative), which goes on with the rewriting search and the proved rules if it does not decide the
goal; and `--ordered` in case the completion fails. Without first-order equations:
`equational_search.py` with its default limit.

**Equational goal with variables**: narrowing, with `--complete` (or `--ordered`) when the equations
allow it, then with the directions of the equations.

The plan stops at the first proof (or, for a goal with variables, at the first attempt that gives
answers), or at a definitive "no".

## 4. Running the plan

The attempts are run one after the other. Each one runs in a separate process (the search programs keep
global state, and an attempt stopped by the time limit must not leave anything behind), with its output
captured. For each attempt, one line gives its command line, and one line its result:

- `proof found` (or `N answer(s)` for a goal with variables): the plan stops; the output of the attempt
  (proof, checks by `faith` and `pl`, written script) is shown, then the attempt that found it;
- a definitive "no" (a complete tabling or saturation without function symbol, or a complete system of
  rewrite rules): the plan stops, exit code 1 — except for a "no" of the chainings when there are
  equations, which they do not use;
- `no proof found (...)`, with the reason (limit reached, answers discarded by `--term-depth` or
  `--exclude`, ...), `time limit of S s reached`, or `goal not handled by this program`: the next attempt
  is run.

If every attempt fails, `prove.py` says so and returns 1.

```
$ python3 prove.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --times
attempt 1/9: python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 3 --max 20000 --exclude bot,p2,p3
  -> no proof found (answers with terms deeper than 3 or with an excluded symbol (bot, p2, p3) discarded; 33 calls, 33 answers, 3 passes) (0.03 s)
attempt 2/9: python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
  -> proof found (0.13 s)
proof (depth 6, 2 passes): $($(prop1 ...
faith check: ok
proof found by attempt 2: python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
```

The command line of the attempt that found the proof can be run alone to find the same proof again.

Other results, with `tests/scripts/`:

| Goal | Result |
|---|---|
| `axioms_famille.prf` `parent charles allan` | definitive "no" by the backward chaining (attempt 1) |
| `axioms_clauses.prf` `thm (imp p1 p1)` | attempts 1 and 2 (`--term-depth 4`, `--magic` then backward) fail (3.6 s), attempt 3 (`--term-depth 5 --magic`) finds the proof (0.9 s) |
| `axioms_groupe.prf` `mul a b = mul b a` | attempt 1 reaches its limit, attempt 2 (`--complete`): definitive "no" |
| `axioms_monoide_commutatif.prf`, sum of 8 terms in another order | attempt 1 reaches its limit, attempt 2 (`--ordered`) finds the proof (1.1 s) |
| `axioms_combinateurs.prf` `f a` | the chainings say "no", not definitive (the axiom `f a = g b` is an equation); the rewriting proves it (attempt 3) |
| `axioms_groupe.prf` `mul ?x a = e` | narrowing with `--complete`: `x = inv a` |

## 5. Examples of plans

```
$ python3 prove.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --plan
axioms:
  Horn clauses (6): prop1, prop2, prop3, propbot, propimp, MP
  guarded clauses (2): AK, AS
  value clauses (1): RPA
  clauses with a variable premise (1): MP
  other definitions (not used) (1): I
goal: imp p1 p1 = [*]: relational (r = [*]), closed
relevant clauses: function symbols imp; variable premises; deepest argument 3
constants absent from the goal: bot, p2, p3
plan:
  1. python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 3 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  2. python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  ...
  9. python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 5 --max 20000
     (terms bounded)
the plan stops at the first proof or at a definitive "no"
```

The second attempt is the one that finds the proof (0.16 s).

```
$ python3 prove.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --plan
axioms:
  equations (3): assoc, com, zero_g
    permutative (1): com
    expansive (1): zero_g
    also read as clauses by the chainings (1): zero_g
goal: plus a b = plus b a: equational, closed
plan:
  1. python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --max 2000
     (small goal: best-first rewriting search)
  2. python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --ordered
     (permutative equations (com): ordered completion, then search with the proved rules)
the plan stops at the first proof or at a definitive "no"
```

## 6. Evaluation

`tests/prove_eval.py` takes every goal of the test cases of the three programs (`tests/run_tests.sh`,
`tests/rpa_tests.sh`, `tests/forward_chaining_tests.sh`), whose options were chosen by hand, runs
`prove.py` on it without any option, and compares the exit codes (several minutes; not part of
`run_tests.sh`):

```
python3 tests/prove_eval.py [--time-limit S] [--only]
```

On the 83 distinct goals (December 2026, 10 s per attempt):

| Tests (best case) | `prove.py` | Goals |
|---|---|---|
| proof | proof | 63 |
| no proof | no proof | 17 |
| goal or options not handled | proof or no proof | 3 |

`prove.py` finds every proof found with hand-chosen options. The 3 other goals are error cases of the tests
(`--id` with `--term-depth`, a right-hand side `bot` that is not a value, a goal `l = [*]` with variables given
to `equational_search.py`), which `prove.py` handles with another program or other options. The
evaluation found one fault, corrected since: for `imp ?x ?x` (`safe_logic.prf`), every constant was
excluded, `p1` included, and no answer was left.

All the goals take 295 s, mostly in the failures: a goal without proof runs every attempt, up to 68 s
(`imp p1 p2` in `safe_logic.prf`: 9 attempts, 5 stopped by the time limit). With the previous plan
(`--magic` only once, at the largest depth, after all the backward attempts): 212 s, up to 47 s, and no
proof for `axioms_lob_search.prf`; the other results are the same.

## 7. Limits

- `--max` counts calls and answers, not time: in `safe_logic.prf`, `imp p1 p1` with `--term-depth 3` and
  without `--exclude` fails after 33 s with fewer than 20000 calls and answers. Hence the time limit per
  attempt (`--time-limit`, 10 s by default).
- With the time limit, the result can depend on the speed of the machine: an attempt close to the limit
  can succeed on one machine and be stopped on another, and the next attempts are then tried.
- In `scripts/axioms_clauses.prf`, `thm (imp p1 p1)` fails with `--term-depth 4` in 3.6 s, then is proved at
  once with `--term-depth 5` (`--magic`): a deeper bound can be cheaper, because the search stops at the
  first proof.
- The constants to exclude are only a guess: a proof may need a constant that is not in the goal. That is
  why the same depths are tried again without exclusion.
- Scripts written for the kernel are not always usable by the search, even reduced to their axioms.
  `scripts/axioms_lob.prf` (Löb's theorem) writes modus ponens as `imp [*] = [*]`, necessitation as
  `nec [*] = [*]` and Löb's sentence as an equation: `prove.py axioms_lob.prf C` finds no proof
  (`hilbert.py`, attempt 1, uses modus ponens and necessitation but not the equation).
  `scripts/axioms_lob_search.prf` is the same theorem written for the search (modus ponens and necessitation as
  clauses, B1 and B2 as rules, Löb's sentence as two implications). `forward_chaining.py` proves `C` with
  `--term-depth 4 --magic` in about 5 s, `backward_chaining.py` with `--term-depth 4` in about 25 s.
  `prove.py` without options finds it at attempt 6 (`--term-depth 4 --magic`) after 27 s: the first
  attempts exclude `L` (absent from the goal, needed by the proof) or use up their 10 s.
