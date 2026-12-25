# backward_chaining.py — user guide

*French version: [backward_chaining_fr.md](backward_chaining_fr.md). See also
[forward_chaining.md](forward_chaining.md) and [equational_search.md](equational_search.md).*

`python/backward_chaining.py` searches automatically for a proof of a goal `l = r` from the axioms of
a Proof Logic script, by **backward chaining**. It starts from the goal, looks for an axiom whose
conclusion matches it, and then searches for proofs of the premises of this axiom, and so on.

By default the search uses **tabling**. Each sub-goal (a "call") is evaluated once, and its answers
are kept in a table and reused. The search is repeated in passes until the tables no longer change.
Thanks to tabling, the search ends on left-recursive axioms (`ancestor x y` defined from
`ancestor x z`) and, without function symbols, it always ends.

The search is outside the kernel. Every proof it finds is a Proof Logic expression, checked again by
`faith.py` and, with `--pl`, by the C implementation.

## 1. Axioms used

An axiom `& name (...)` of the script is used if it has one of these forms. Here `Pi` are the
premises and `C` is the conclusion.

| Form | Example |
|---|---|
| Horn clause `^x… (P1 (… (Pk C))) = [*]` | `& gp ^x ^y ^z (parent x y (parent y z (grandparent x z)) = [*]).` |
| Fact (Horn clause without premise) | `& f1 (parent allan brenda = [*]).` |
| Guarded clause `^x… (P1 (… (Pk (C = [*]))))` | `& AK (^a ^b (prop a (prop b (thm (imp a (imp b a)) = [*])))).` |
| Value clause `^x… (P1 (… C)) = V`, with `V` closed (for example `top`) | `& RPA ^p (prop p (imp (imp (imp p bot) bot) p) = top).` |
| Clause with a variable premise (higher order) | `& MP ^p ^q (prop p (prop q (imp p q (p q))) = I).` |

Any other axiom is reported as `axiom ignored (...)` and is not used. So is an axiom
written for the kernel with a lambda term such as `[*]` inside the clause (`MP (imp [*] = [*])` of
`lob.prf`: it would be the useless fact `imp [*]`; see the guide of `prove.py`). Examples of scripts:
`python/axioms_famille.prf`, `tests/scripts/*.prf`, `scripts/axioms_clauses.prf`, `scripts/safe_logic.prf`.

The proof of a goal `G` by a Horn clause `A` is `$(Q1 (… G) ; A t…)`, where `Q1, …` are the proofs of
the premises and `t…` the values of the variables of `A`. For a guarded clause it is
`$(Q1 (… G) ; A t… ; Q1 (… [*]))`.

## 2. Command syntax

Run the program from the `python/` directory:

```
python3 backward_chaining.py FILE.prf "l" ["r"] [options]
```

| Argument | Meaning |
|---|---|
| `FILE.prf` | The script that contains the axioms. |
| `"l"` | The left-hand side of the goal, in Proof Logic syntax and between quotes. Variables are written `?x`, `?y`, … (for example `"ancestor allan ?x"`). |
| `"r"` | The right-hand side of the goal (optional). The default is `[*]`. Otherwise it must be the right-hand side `V` of a value clause (for example `top`). |

Options can appear anywhere on the command line. An option with a value (`--max N`) takes the next
argument. Be careful with spelling: an unknown option is not rejected but read as an argument (for
example as the right-hand side `r`), which gives a misleading error.

| Option | Short description |
|---|---|
| `--pl PATH` | Also check each proof with the C implementation. |
| `--trace` | Print each call and each answer. |
| `--max N` | Stop after N calls + answers; default 100000. |
| `--shortest` | Give the shortest proof. |
| `--share` | Define each repeated sub-proof once, as a lemma. |
| `--why` | After a failure, explain which sub-goals failed. |
| `--term-depth N` | Generalize calls and discard answers deeper than N. |
| `--exclude S1,S2,…` | Discard answers that contain one of these symbols. |
| `--write OUT.prf` | Write the script followed by the goal and its proof. |
| `--library LIB.prf`, `--lemma NAME`, `--generalize C1,…` | Read a lemma library after the script; record the proof found as a lemma ([library.md](library.md)). |
| `--forward P1,P2,… [--forward-max N]` | Saturate these predicates by forward chaining first, then look their calls up. |
| `--id [--depth N]` | Old method: iterative deepening without tabling, up to depth N (default 20). |

## 3. Output and exit codes

**Goal without variable.** The program prints the proof, then the checks:

```
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

The depth is that of the proof tree. The number of passes is the number of tabling passes done
before the proof was found. The search stops at the first proof of the goal.

**Goal with variables.** The program prints every answer, each with its proof and its checks, then
the number of answers:

```
answer 1: ancestor allan brenda   (x = brenda)
proof (depth 2): $(f1 (ancestor allan brenda) ; anc1 allan brenda)
faith check: ok
...
7 answer(s), full list (tabling complete: 16 calls, 23 answers, 2 passes)
```

**Messages when the search ends.**

| Message | Meaning |
|---|---|
| `tabling complete` | Every call has all its answers. `no proof (...)` is then a definitive no, and `full list` means that all answers are listed. |
| `limit of N calls + answers reached` | The search stopped on `--max`. |
| `answers with terms deeper than N … discarded` | Answers were discarded by `--term-depth` or `--exclude`. |
| `calls nested too deeply` | The calls became too deep for Python (function symbols without `--term-depth`). |

In the last three cases, the result is not definitive: `no proof found` or
`list possibly incomplete`.

| Exit code | Meaning |
|---|---|
| 0 | Proof found (or at least one answer). |
| 1 | No proof (or no answer). |
| 2 | Error in the command (missing argument, right-hand side not handled, incompatible options, and so on). |
| 3 | A proof failed its check. |

## 4. Examples

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles"
python3 backward_chaining.py axioms_famille.prf "grandparent brenda eve"
python3 backward_chaining.py axioms_famille.prf "ancestor allan ?x"
python3 backward_chaining.py ../tests/scripts/axioms_famille_gauche.prf "ancestor allan eve"
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))"
```

The second example gives a definitive no, because the script has no function symbol:

```
no proof (tabling complete: 3 calls, 1 answers, 2 passes)
```

The fourth example uses a left-recursive axiom (`ancestor x y` and `parent y z` give
`ancestor x z`), which makes a naive backward search (Prolog) loop; tabling handles it.

With function symbols (`s` in `axioms_nat.prf`, `imp` in `axioms_clauses.prf`), the calls can become deeper and
deeper. Use `--term-depth`, `--exclude` or `--max` in that case (see below).

## 5. Options

### `--pl PATH`

**Syntax.** `--pl PATH_TO_PL`, where `PATH_TO_PL` is a compiled C implementation (`../src/pl-v15`,
`../src/pl-v14`, …).

**When to use it.** Use it when you need the proof to be accepted by the reference implementation
and not only by `faith.py`. This is the case before you publish a proof or write it in a script. The
C implementation must have been compiled first (`cd ../src && make`, or
`cc -O2 -DGLOBAL -o pl-v15 pl-v15.c`).

**Examples.**

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
```
```
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
```

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --pl ../src/pl-v15
```

### `--trace`

**Syntax.** `--trace` (no value).

**When to use it.** Use it to understand how the search progresses, or why it does not end. With
tabling, each new call is printed as `call: ...` and each new answer as `answer: ...`. With `--id`,
each goal is printed as `goal: ...`, indented by its depth. On a large search the output is very
long; use it with small scripts, or together with `--max`.

**Examples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --trace
```
```
call: nat (s (s zero))
call: nat (s zero)
call: nat zero
answer: nat zero
answer: nat (s zero)
proof (depth 3, 1 passes): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --id --trace
```
```
goal: nat (s (s zero))
goal: nat (s (s zero))
  goal: nat (s zero)
goal: nat (s (s zero))
  goal: nat (s zero)
    goal: nat zero
proof (depth 3): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

### `--max N`

**Syntax.** `--max N`, where N is a positive integer. N counts the calls and the answers together.
The default is 100000.

**When to use it.** Use it to bound the time and memory of a search that may not end, for example
with function symbols and no `--term-depth`. A small value is also useful to see the first answers.
When the limit is reached, the result is not definitive.

**Examples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero" --max 50
```
```
no proof found (limit of 50 calls + answers reached)
```

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat ?n" --max 6
```
```
...
5 answer(s), list possibly incomplete (limit of 6 calls + answers reached)
```

### `--shortest`

**Syntax.** `--shortest` (no value). Not with `--id`.

**When to use it.** Use it when you want the shortest proof (fewest axiom uses, then least depth)
and not just the first one found. By default the search stops at the first proof, which can be long.
With `--shortest`, the tabling goes to its complete fixed point and keeps the shortest proof of each
answer, which takes longer: on large search spaces (`thm (imp p1 p1)` in `axioms_clauses.prf`), it can
take several minutes. The output gives the size of the proof (number of axiom uses), and says
`shortest proof` only if the tabling is complete. With a goal with variables, each answer gets its
shortest proof.

**Examples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_court.prf "ch a d"
```
```
proof (depth 4, 1 passes): $(e1 ($(e2 ($(e3 (ch c d) ; ch1 c d) (ch b d)) ; ch2 b c d) (ch a d)) ; ch2 a b d)
```

```
python3 backward_chaining.py ../tests/scripts/axioms_court.prf "ch a d" --shortest
```
```
proof (depth 2, size 2): $(e4 (ch a d) ; ch1 a d)
shortest proof (tabling complete: 12 calls, 9 answers, 2 passes)
faith check: ok
```

```
python3 backward_chaining.py ../tests/scripts/axioms_court.prf "ch a ?y" --shortest
python3 backward_chaining.py axioms_famille.prf "ancestor allan eve" --shortest
```

### `--higher-order`

Unifies higher-order patterns (Miller) and beta-reduces after unification: clauses and goals can
contain lambdas, quantifiers can be written `all (^x (p x))` and instantiated by application (`f t`). Outside the
patterns, unification stays first-order and the "no" is then not definitive. Details, examples and limits:
[higher_order.md](higher_order.md) (`scripts/axioms_seq_ho.prf`, `tests/scripts/axioms_ordre_sup.prf`).

### `--simp`

Simplifies the goal and the clauses first with the equations of the script oriented by the LPO
([simp.md](simp.md)): a clause `^x... (C = V)` whose body can be rewritten becomes a lemma `simpN`, given to pl
with the proof; the proof of the simplified goal is glued to the steps of the goal. Closed goals only. Useful
when the clauses are written on terms in normal form and the goal is not (`tests/scripts/axioms_simp_mixte.prf`:
`"pair (plus (succ zero) (succ zero))" --simp`).

### `--share`

**Syntax.** `--share` (no value). Not with `--id`.

**When to use it.** Use it when the proof is long and repeats sub-proofs, which is frequent in
logic (the same `prop` or `thm` lemma used several times). Each repeated sub-proof is defined once,
as `& lemma1 (...).`, before the proof. The proof becomes shorter and easier to read, and it is
still checked.

**Examples.**

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share
```
```
& lemma1 ($(P1 (P1 (thm (imp p1 (imp p1 p1)))) ; AK p1 p1 ; P1 (P1 [*]))).
& lemma2 ($(P1 (P1 (prop (imp p1 p1))) ; PIMP p1 p1 ; P1 (P1 [*]))).
...
sharing: 5 lemma(s), 607 characters instead of 2202
proof (depth 5, 2 passes): $(lemma5 (lemma1 (thm (imp p1 p1))) ; MP (imp p1 (imp p1 p1)) (imp p1 p1) ; lemma5 (lemma1 [*]))
faith check: ok
```

This finds again the proof of `scripts/deriv32.prf` (AS, AK, MP), in 0.06 s.

```
python3 backward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
```

### `--why`

**Syntax.** `--why` (no value). Not with `--id`.

**When to use it.** Use it when the search fails and you want to know why: an axiom may be missing,
or a premise may be wrong. After the failure, the program prints the tree of failed sub-goals: for
each axiom that could conclude a sub-goal, the premises it needs. A sub-goal that no axiom concludes
is marked `no axiom concludes it`. A sub-goal already explained is marked `(see above)`. The list of
the failed sub-goals that no axiom concludes comes at the end; this is usually where an axiom is
missing. With `--term-depth`, a sub-goal whose premises are proved but whose answer is too deep is
marked `premises proved, answer deeper than N discarded`. The explanation has at most 200 lines.

**Examples.**

```
python3 backward_chaining.py axioms_famille.prf "ancestor eve allan" --why
```
```
no proof (tabling complete: 4 calls, 0 answers, 2 passes)
why:
  ancestor eve allan:
    by anc1: needs parent eve allan
      parent eve allan: no axiom concludes it
    by anc2: needs parent eve _1
      parent eve _1: no axiom concludes it
    by anc3: needs ancestor eve _1
      ancestor eve _1:
        ...
failed sub-goals that no axiom concludes (2): parent eve allan, parent eve _1
```

```
python3 backward_chaining.py axioms_famille.prf "cousin charles hugo" --why
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 3 --why
```

The last example fails because depth 3 is too small for this proof (depth 5 is needed).

### `--term-depth N`

**Syntax.** `--term-depth N`, where N is a positive integer. Not with `--id`. The depth of a goal
is that of its deepest argument; a symbol or a variable has depth 1, and `s (s zero)` has depth 3.

**When to use it.** Use it whenever the script has function symbols (`s`, `imp`, …). Without it,
calls can become deeper and deeper (`p zero` calls `p (s zero)`, which calls `p (s (s zero))`, …),
and the search ends only on `--max` or on `calls nested too deeply`. With `--term-depth N`, a call
deeper than N is generalized (its deep sub-terms are replaced by variables), so the number of calls
is finite and the search always ends. Answers deeper than N are discarded. If nothing is discarded,
the result is still definitive (`tabling complete`). Choose N at least as large as the depth of the
terms needed by the proof. If N is too small, the proof is not found. If N is too large, the search
is slow.

**Examples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero"
```
```
no proof found (calls nested too deeply)
```

```
python3 backward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero" --term-depth 3
```
```
no proof (tabling complete: 4 calls, 0 answers, 2 passes)
```

Here the no is definitive.

```
python3 backward_chaining.py ../tests/scripts/axioms_peano.prf "plus ?a ?b (s (s zero))" --term-depth 3
```
```
...
3 answer(s), full list (tabling complete: 3 calls, 6 answers, 2 passes)
```

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5
```

### `--exclude S1,S2,…`

**Syntax.** `--exclude S1,S2,...`: a list of symbols separated by commas, without spaces. Not with
`--id`.

**When to use it.** Use it when the script has several atoms or constants and the proof does not
need some of them. In `safe_logic.prf`, for example, the clause MP has a variable premise, so the
search tries formulas built with every atom (`p1`, `p2`, `p3`, `bot`). The proof of `imp p1 p1`
does not use `p2`, `p3` or `bot`: excluding them makes the search end quickly. Do not exclude a
symbol that the proof needs. Discarded answers make the result not definitive.

**Examples.**

```
python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot
```

This takes 0.15 s; without `--exclude`, no proof is found in 2 minutes.

```
python3 backward_chaining.py ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --exclude p2,p3
```

This proves `p1 → ¬¬p1 → p1` with AK, RPA and MP in 0.05 s. Its right-hand side is `top`, the mark
of the value clause RPA, so the goal is written with `top` around the formula.

```
python3 backward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3
```

This goal has the right-hand side `top` and a variable: it gives 4 answers (`p = p1`, `p2`, `p3`,
`bot`). With `--exclude p2,p3`, it gives only the answers `p1` and `bot`.

### `--write OUT.prf`

**Syntax.** `--write OUT.prf`, where `OUT.prf` must be different from the input script.

**When to use it.** Use it to keep the proof found as a Proof Logic script that the C
implementation can read. The output file contains the input script, then the goal
(`$((l) = (r)).`) and its proof (or, for a goal with variables, each answer with its proof). With
`--pl`, the written script is checked again by the C implementation. The script is not written if a
proof failed its check.

**Examples.**

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --write gp.prf --pl ../src/pl-v15
```
```
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
script written: gp.prf (1 proof(s))
pl-v15 check of gp.prf: ok
```

End of `gp.prf`:

```
# ---- Proofs found by backward_chaining.py, goal: grandparent allan charles ----
$((grandparent allan charles) = ([*])).
$(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles).
```

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share --write thm.prf
```

With `--share`, the lemmas are written before the proof.

### `--forward P1,P2,…` and `--forward-max N`

**Syntax.** `--forward P1,P2,…`, where `P1`, `P2`, … are predicate names (head symbols, such as
`prop`), separated by commas; optionally `--forward-max N` (default 5000). Not with `--id` (error,
exit code 2).

**What it does.** It combines forward and backward chaining. Before the search, the predicates
`P1`, `P2`, … are saturated by forward chaining (`forward_chaining.py`, with the same `--term-depth`,
`--exclude` and `--shortest`). During the search, a call of one of these predicates is then looked up
in the facts found, instead of being evaluated with the axioms. This applies:
- always to ground calls (without variable), such as the guard `prop (imp p1 p1)`;
- to calls with variables (`prop ?x`) only when the complete fixed point is computed anyway (goal
  with variables, `--shortest`). When the search stops at the first proof, giving all the facts at
  once to a call with variables multiplies the combinations from the first pass.

If the saturation of a predicate reaches N facts, the predicate is left to backward chaining, and a
line `forward: P/n not saturated (...), left to backward chaining` is printed; nothing is lost. If
facts were discarded by `--term-depth` or `--exclude` during the saturation, the result says
`forward saturation incomplete for ...`. With `--trace`, a line `forward: P/n, K facts (...)` gives
the size of each saturation, and a call looked up in the facts is printed as `call: ... (forward: K
answers)`. With `--why`, a looked-up call without fact is shown as `no fact (forward saturation)`.
The answers and the proofs are the same as without the option.

**When to use it.** For predicates that are cheap and finite to saturate, used as guards by many
axioms: `prop` in `safe_logic.prf` with `--exclude`. The gain is real only when the complete fixed
point is computed; for a search that stops at the first proof, the saturation can cost more than it
saves:

| Goal (`safe_logic.prf`) | Without | With `--forward prop` |
|---|---|---|
| `imp p1 p1`, `--term-depth 4 --exclude p2,p3,bot --shortest` | 0.64 s | 0.22 s |
| `imp ?p ?p`, `--term-depth 4 --exclude p2,p3,bot` | 0.61 s | 0.21 s |
| `imp (imp (imp ?p bot) bot) ?p top`, `--term-depth 3` | 4.4 s | 2.1 s |
| `imp p1 p1`, `--term-depth 4 --exclude p2,p3,bot` | 0.17 s | 0.22 s |
| `top (imp p1 (imp (imp (imp p1 bot) bot) p1))`, `--term-depth 5 --exclude p2,p3` | 0.05 s | 1.6 s (saturation stopped at 5000 facts) |

**Examples.**

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --forward parent --trace
```
```
forward: parent/2, 7 facts (saturation complete: 7 facts, 2 passes)
call: grandparent allan charles
call: parent allan ?1
answer: parent allan brenda
answer: parent allan frank
call: parent brenda charles (forward: 1 answers)
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

The call `parent allan ?1` has a variable and the search stops at the first proof: it is evaluated
by backward chaining; the ground call `parent brenda charles` is looked up.

```
python3 backward_chaining.py ../scripts/safe_logic.prf "imp ?p ?p" --term-depth 4 --exclude p2,p3,bot --forward prop
python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --forward prop --shortest
```

### `--id` and `--depth N`

**Syntax.** `--id`, optionally with `--depth N` (N is a positive integer, default 20).

**When to use it.** This is the old method, kept for comparison: iterative deepening without
tabling. The program searches for a proof of depth 1, then 2, and so on up to N, without keeping the
answers of sub-goals. It is simple but it recomputes the same sub-goals many times, and a failure
is never definitive, even without function symbols (`no proof found up to depth N`). It is not compatible with goal variables, `--shortest`, `--share`, `--why`, `--term-depth` or
`--exclude` (error, exit code 2). Prefer the default method (tabling) in all other cases.

**Examples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --id
```
```
proof (depth 3): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --id --depth 2
```
```
no proof found up to depth 2
```

## 6. Choosing between backward and forward chaining

| Situation | Advice |
|---|---|
| Script without function symbol (Datalog) | Both programs end; a "no" is definitive. |
| Goal with closed arguments in a large search space (`top (imp p1 F)` in `safe_logic.prf`) | `backward_chaining.py` (or `forward_chaining.py --magic`). |
| Goal with many variables, all the answers wanted (`thm ?x`) | `forward_chaining.py` without `--magic`. |
| Shortest proof wanted | `--shortest` with either program; `forward_chaining.py --shortest` is often faster. |
| Explanation of a failure | `--why` with either program. |
| Left-recursive axioms (`anc3` of `axioms_famille.prf`) | Both programs handle them. |
| Guards that are cheap to saturate (`prop` with `--exclude`), complete fixed point | `backward_chaining.py --forward prop`. |
| Not sure, or let the program choose | `prove.py` chooses the program and the options (`--term-depth`, `--exclude`, ...) from the axioms and the goal, and tries several in turn ([prove.md](prove.md)). |

## 7. Calling the search from Python

The function `recherche_preuve(file, l, r, opts)` (`r` defaults to `[*]`) does what the command line does, prints the same
output, and returns a result that another program can use, for example to try another search when this one
fails:

```python
import backward_chaining as bc
res = bc.recherche_preuve('axioms_famille.prf', 'grandparent allan charles', '[*]', {'court': True})
print(res.code, res.etat, res.preuve)
```

`opts` gives the options by their internal names (those of `options_defaut()`; `'court': True` is `--shortest`), the
others keep their default value. The result (class `Resultat` of `backward_chaining.py`, the same for the
three programs) has:

| Field | Content |
|---|---|
| `code` | exit code of the command line: 0 proof(s) found and checked, 1 no proof, 2 goal or options not handled, 3 a check failed |
| `etat` | `'proof'`, `'no'` (definitive no), `'not_found'` (not definitive), `'not_handled'` or `'check_failed'` |
| `info` | message of the search (limit reached, complete tabling or saturation, ...) |
| `preuves` | list of `(comment, l, r, proof)`, one per answer for a goal with variables; `preuve`: the first proof |
| `lemmes` | definitions the proofs use (`--share`, completion lemmas) |
| `ignores` | axioms the method does not use: a definitive no only holds for the other axioms |

To hide the output, redirect it (`contextlib.redirect_stdout`). Example of all three programs:
`tests/scripts/recherche_preuve.py`.
