# `prove.py`: choosing the search method and its options

`python/prove.py` looks at the axioms of a script and at the goal, and chooses which of the three search
programs to use — `backward_chaining.py`, `forward_chaining.py`, `equational_search.py` — and with which
options. It is being written in steps:

1. the three programs can be called from Python (`recherche_preuve`, see the section "Calling the search
   from Python" of their guides) — done;
2. analysis of the axioms and of the goal, and the plan, shown by `--plan` — this guide;
3. running the plan: one attempt after another until a proof or a definitive "no" (not yet);
4. tests and documentation of the whole.

As with the three programs, the search is external to the kernel: every proof found is checked again by
`faith` and, with `--pl`, by `pl`.

## Usage

From `python/`:

```
python3 prove.py FILE.prf "l" ["r"] --plan
```

`r` defaults to `[*]`. With `--plan`, the analysis and the plan are shown and nothing is searched. Without
`--plan`, the same is shown, followed by a message saying that running the plan is not implemented yet
(exit code 2).

## 1. Analysis of the axioms

Each definition `& name expr.` of the script is classified:

| Kind | Example | Used by |
|---|---|---|
| Horn clause `... = [*]` | `& gp ^x ^y ^z (parent x y (parent y z (grandparent x z)) = [*]).` | the chainings, and the rewriting (as an equation `L = [*]`) |
| guarded clause `^x... (P1 (... (C = [*])))` | `AK` of `scripts/clauses.prf` | the chainings |
| value clause `... = V`, `V` a closed mark | `RPA ... = top` of `scripts/safe_logic.prf` | the chainings |
| clause with a variable premise | `MP` of `safe_logic.prf` | the chainings (higher order) |
| equation `L = R`, `R` not `[*]` | `mul (inv x) x = e` | `equational_search.py` |
| other definition | `& I [*].` | none |

A value clause `... = V` is only one when `V` is a mark that occurs nowhere else, like `top`: in
`tests/scripts/groupe.prf`, `mul (inv x) x = e` is an equation, since `e` also occurs in `mul e x = x`.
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
  smaller.

## 3. The plan

The plan is a list of attempts, from the cheapest to the most general. Each attempt is shown with the
command line that would run it alone, and with the reason for it.

**Relational goal, Datalog**: `backward_chaining.py`, then `forward_chaining.py` in case the former reaches
its limit.

**Relational goal with function symbols or variable premises**: `backward_chaining.py` with
`--term-depth N` for `N`, `N + 1`, `N + 2`, first with the excluded constants if there are any, then
without them, each with `--max 20000`; then `forward_chaining.py --magic` with the largest `N`.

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

## 4. Examples

```
$ python3 prove.py ../scripts/safe_logic.prf "imp p1 p1" --plan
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
  1. python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 3 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  2. python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  ...
  7. python3 forward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 5 --magic
     (goal-directed saturation, larger limit)
the plan stops at the first proof or at a definitive "no"
```

The second attempt is the one that finds the proof (0.16 s).

```
$ python3 prove.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --plan
axioms:
  equations (3): assoc, com, zero_g
    permutative (1): com
    expansive (1): zero_g
    also read as clauses by the chainings (1): zero_g
goal: plus a b = plus b a: equational, closed
plan:
  1. python3 equational_search.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --max 2000
     (small goal: best-first rewriting search)
  2. python3 equational_search.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --ordered
     (permutative equations (com): ordered completion, then search with the proved rules)
the plan stops at the first proof or at a definitive "no"
```

## 5. Limits

- `--max` counts calls and answers, not time: in `safe_logic.prf`, `imp p1 p1` with `--term-depth 3` and
  without `--exclude` fails after 33 s with fewer than 20000 calls and answers. Running the plan (step 3)
  will need a time budget per attempt.
- In `scripts/clauses.prf`, `thm (imp p1 p1)` fails with `--term-depth 4` in 3.6 s, then is proved at
  once with `--term-depth 5`: a deeper bound can be cheaper, because the search stops at the first proof.
- The constants to exclude are only a guess: a proof may need a constant that is not in the goal. That is
  why the same depths are tried again without exclusion.
