# forward_chaining.py — user guide

*French version: [forward_chaining_fr.md](forward_chaining_fr.md). See also
[backward_chaining.md](backward_chaining.md) and [equational_search.md](equational_search.md).*

`python/forward_chaining.py` searches automatically for a proof of a goal `l = r` from the axioms of
a Proof Logic script, by **forward chaining**. It starts from the facts (axioms without premise),
applies the axioms to the facts already known, pass after pass, and stops when the goal is found or
when no new fact appears (saturation). The search is outside the kernel. Every proof it finds is a
Proof Logic expression, checked again by `faith.py` and, with `--pl`, by the C implementation.

The program reads the same axioms, accepts the same goals and writes the same proofs as
`backward_chaining.py`. The two programs differ in search strategy and in some options.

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

## 2. Command syntax

Run the program from the `python/` directory:

```
python3 forward_chaining.py FILE.prf "l" ["r"] [options]
```

| Argument | Meaning |
|---|---|
| `FILE.prf` | The script that contains the axioms. |
| `"l"` | The left-hand side of the goal, in Proof Logic syntax and between quotes. Variables are written `?x`, `?y`, … (for example `"ancestor allan ?x"`). |
| `"r"` | The right-hand side of the goal (optional). The default is `[*]`. Otherwise it must be the right-hand side `V` of a value clause (for example `top`). |

Options can appear anywhere on the command line. An option with a value (`--max N`) takes the next
argument.

| Option | Short description |
|---|---|
| `--pl PATH` | Also check each proof with the C implementation. |
| `--trace` | Print each fact found (and, with `--magic`, each demand; with `--shortest`, each replaced proof). |
| `--max N` | Stop after N facts (+ demands with `--magic`); default 100000. |
| `--share` | Define each repeated sub-proof once, as a lemma. |
| `--term-depth N` | Discard facts whose terms are deeper than N. |
| `--exclude S1,S2,…` | Discard facts that contain one of these symbols. |
| `--write OUT.prf` | Write the script followed by the goal and its proof. |
| `--library LIB.prf`, `--lemma NAME`, `--generalize C1,…` | Read a lemma library after the script; record the proof found as a lemma ([library.md](library.md)). |
| `--magic` | Goal-directed saturation (magic sets). |
| `--shortest` | Give a shortest proof (fewest axiom uses, then least depth). |
| `--why` | When there is no proof, explain why. |
| `--dump FACTS.prf` | Write the script followed by all the facts computed, as lemmas. |

`--id` (and `--depth`) belong to `backward_chaining.py` only; here they cause the error
`unknown option` (exit code 2).

## 3. Output and exit codes

**Goal without variable.** The program prints the proof, then the checks:

```
proof (depth 2, 2 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

The depth is that of the proof tree. The number of passes is the number of saturation passes
needed: each fact keeps its first proof, so the proof found has the least number of passes (it is
not always the shortest one: see `--shortest`).

**Goal with variables.** The program prints every answer, each with its proof and its checks, then
the number of answers:

```
answer 1: ancestor allan brenda   (x = brenda)
proof (depth 2): $(f1 (ancestor allan brenda) ; anc1 allan brenda)
faith check: ok
...
7 answer(s), full list (saturation complete: 23 facts, 5 passes)
```

**Messages when the search ends.**

| Message | Meaning |
|---|---|
| `saturation complete` | Every fact that can be derived has been found. `no proof (...)` is then a definitive no, and `full list` means that all answers are listed. |
| `limit of N facts reached` | The search stopped on `--max`. |
| `facts with terms deeper than N … discarded` | Facts were discarded by `--term-depth` or `--exclude`. |

In the last two cases, the result is not definitive: `no proof found` or `list possibly incomplete`.

| Exit code | Meaning |
|---|---|
| 0 | Proof found (or at least one answer). |
| 1 | No proof (or no answer). |
| 2 | Error in the command (missing argument, unknown option, right-hand side not handled, and so on). |
| 3 | A proof failed its check. |

## 4. Examples

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles"
python3 forward_chaining.py axioms_famille.prf "grandparent brenda eve"
python3 forward_chaining.py axioms_famille.prf "ancestor allan ?x"
python3 forward_chaining.py axioms_famille.prf "ancestor ?x ?y"
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))"
```

The second example gives a definitive no, because the script has no function symbol:

```
no proof (saturation complete: 12 facts, 3 passes)
```

With function symbols (for example `s` in `axioms_nat.prf` or `imp` in `axioms_clauses.prf`), the number of facts
can be infinite. Use `--term-depth`, `--exclude` or `--max` in that case (see below).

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
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
```
```
proof (depth 2, 2 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --pl ../src/pl-v15
```

### `--trace`

**Syntax.** `--trace` (no value).

**When to use it.** Use it to understand how the search progresses, or why it does not end: each new
fact is printed as `fact: ...`, with `--magic` each new demand as `demand: ...`, and with `--shortest`
each replaced proof as `shorter proof: ...`. On a large
search the output is very long; use it with small scripts, or together with `--max`.

**Examples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --trace
```
```
fact: nat zero
fact: nat (s zero)
fact: nat (s (s zero))
proof (depth 3, 3 passes): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --magic --trace
```
```
demand: grandparent allan charles
demand: parent allan ?0
fact: parent allan brenda
fact: parent allan frank
demand: parent brenda charles
demand: parent frank charles
fact: parent brenda charles
fact: grandparent allan charles
proof (depth 2, 5 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

### `--max N`

**Syntax.** `--max N`, where N is a positive integer. The default is 100000. With `--magic`, N
counts facts and demands together.

**When to use it.** Use it to bound the time and memory of a search that may not end. This is
useful with function symbols and no `--term-depth`, or with `--magic` and no `--term-depth` (demands
can then grow without end). A small value is also useful to see the first facts or answers. When the
limit is reached, the result is not definitive.

**Examples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat ?n" --max 3
```
```
...
3 answer(s), list possibly incomplete (limit of 3 facts reached; 3 facts, 4 passes)
```

```
python3 forward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero" --magic --max 50
```
```
no proof found (limit of 50 facts + demands reached; 0 facts, 50 demands, 50 passes)
```

### `--simp`

Simplifies the goal and the clauses first with the equations of the script oriented by the LPO
([simp.md](simp.md)): a clause `^x... (C = V)` whose body can be rewritten becomes a lemma `simpN`, given to pl
with the proof; the proof of the simplified goal is glued to the steps of the goal. Closed goals only. Useful
when the clauses are written on terms in normal form and the goal is not (`tests/scripts/axioms_simp_mixte.prf`:
`"pair (plus (succ zero) (succ zero))" --simp`).

### `--share`

**Syntax.** `--share` (no value).

**When to use it.** Use it when the proof is long and repeats sub-proofs, which is frequent in
logic (the same `prop` or `thm` lemma used several times). Each repeated sub-proof is defined once,
as `& lemma1 (...).`, before the proof. The proof becomes shorter and easier to read, and it is
still checked.

**Examples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
```
```
& lemma1 ($(p3 ($(p4 (ancestor dave eve) ; anc1 dave eve) (ancestor charles eve)) ; anc2 charles dave eve)).
sharing: 1 lemma(s), 223 characters instead of 307
proof (depth 5, 4 passes): $($(p2 (lemma1 (ancestor brenda eve)) ; anc2 brenda charles eve) (lemma1 (common brenda charles eve)) ; com brenda charles eve)
faith check: ok
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share
```

This finds again the proof of `scripts/deriv32.prf` (AS, AK, MP) in 5 lemmas: 607 characters
instead of 2202.

### `--term-depth N`

**Syntax.** `--term-depth N`, where N is a positive integer. The depth of a fact is that of its
deepest argument; a symbol or a variable has depth 1, and `s (s zero)` has depth 3.

**When to use it.** Use it whenever the script has function symbols (`s`, `imp`, …). Without it,
the number of facts is infinite and the search ends only on `--max`. Choose N at least as large as
the depth of the terms needed by the proof. If N is too small, the proof is not found. If N is too
large, the search is slow. Facts deeper than N are discarded, so the result is then not definitive.
With `--magic`, a demand deeper than N is generalized; no answer is lost because of that.

As in backward chaining, the goal and its answers are never cut: if the goal is deeper than N, N is
raised to the depth of the goal (the messages give the value used). Discarding a general fact (with
variables) loses nothing more: its instances are at least as deep as it is. Without `--magic`, an
answer can even be deeper than N when it is an instance of a general fact that is not (with
`--magic` and with `backward_chaining.py`, such an answer is discarded).

**Examples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_peano.prf "plus ?a ?b (s (s zero))" --term-depth 3
```
```
answer 1: plus zero (s (s zero)) (s (s zero))   (a = zero, b = s (s zero))
...
answer 3: plus (s (s zero)) zero (s (s zero))   (a = s (s zero), b = zero)
...
3 answer(s), list possibly incomplete (facts with terms deeper than 3 discarded; 3 facts, 4 passes)
```

With `--term-depth 2` or `--term-depth 1`, the same goal gives the same 3 answers: the goal has depth 3
(`s (s zero)`), so N is raised to 3.

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm ?x" --term-depth 4
```

### `--exclude S1,S2,…`

**Syntax.** `--exclude S1,S2,...`: a list of symbols separated by commas, without spaces.

**When to use it.** Use it when the script has several atoms or constants and the proof does not
need some of them. In `safe_logic.prf`, for example, the proof of `imp p1 p1` does not use `p2`,
`p3` or `bot`, but the saturation would build every formula with these atoms. Excluding them reduces
the number of facts a lot. Do not exclude a symbol that the proof needs. Discarded facts make the
result not definitive.

**Examples.**

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot
```

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3
```
```
answer 1: imp (imp (imp p1 bot) bot) p1   (p = p1)
proof (depth 2): $(prop1 (imp (imp (imp p1 bot) bot) p1) ; RPA p1)
faith check: ok
answer 2: imp (imp (imp bot bot) bot) bot   (p = bot)
proof (depth 2): $(propbot (imp (imp (imp bot bot) bot) bot) ; RPA bot)
faith check: ok
2 answer(s), list possibly incomplete (facts with terms deeper than 3 or with an excluded symbol (p2, p3) discarded; 88 facts, 5 passes)
```

The second example also shows a goal whose right-hand side is `top` (value clause RPA).

### `--write OUT.prf`

**Syntax.** `--write OUT.prf`, where `OUT.prf` must be different from the input script.

**When to use it.** Use it to keep the proof found as a Proof Logic script that the C
implementation can read. The output file contains the input script, then the goal
(`$((l) = (r)).`) and its proof (or, for a goal with variables, each answer with its proof). With
`--pl`, the written script is checked again by the C implementation. The script is not written if a
proof failed its check.

**Examples.**

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --write gp.prf --pl ../src/pl-v15
```
```
proof (depth 2, 2 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
script written: gp.prf (1 proof(s))
pl-v15 check of gp.prf: ok
```

End of `gp.prf`:

```
# ---- Proofs found by forward_chaining.py, goal: grandparent allan charles ----
$((grandparent allan charles) = ([*])).
$(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles).
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share --write thm.prf
```

With `--share`, the lemmas are written before the proof.

### `--magic`

**Syntax.** `--magic` (no value).

**When to use it.** Use it when the goal has closed (constant) arguments and the saturation without
it builds many facts that are useless for this goal. Without `--magic`, the saturation is not
directed by the goal: it builds every fact (within `--term-depth` and `--exclude`). With `--magic`,
the program saturates "demands" together with the facts. The first demand is the goal, and an axiom
is applied only to answer a demand. The answers are the same as without `--magic`.

Measured times:

| Goal | Without `--magic` | With `--magic` |
|---|---|---|
| `top (imp p1 (imp (imp (imp p1 bot) bot) p1))`, `--term-depth 5` | stops on the limit of 100000 facts | 0.09 s |
| `imp (imp (imp ?p bot) bot) ?p top`, `--term-depth 3` | 1.3 s | 0.08 s |
| `thm ?x`, `--term-depth 5` (`axioms_clauses.prf`) | 0.3 s | 75 s |

**Do not use it** when all the arguments of the goal are variables (`thm ?x`): the demands then
direct nothing and are very numerous. Without `--term-depth`, demands can grow without end, as calls
in backward chaining (`axioms_fonction_infinie.prf`); use `--term-depth` or `--max`.

**Examples.**

```
python3 forward_chaining.py ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --magic
```
```
proof (depth 6, 15 passes): $($($($(prop1 (propbot (prop (imp p1 bot))) ; propimp p1 bot) ...
faith check: ok
```

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --magic
python3 forward_chaining.py axioms_famille.prf "ancestor allan ?x" --magic
```

### `--shortest`

**Syntax.** `--shortest` (no value). It can be combined with every other option, `--magic` included.

**What it does.** Without this option, each fact keeps its first proof, the one with the least number
of passes. That proof is not always the shortest: a fact found in pass 2 by an axiom with five
premises has a proof of 6 axiom uses, while a proof found in pass 3 can have only 3. With `--shortest`,
each proof given has the fewest axiom uses, then the least depth, as with `backward_chaining.py
--shortest`. When a known fact is found again with a shorter proof, its proof is replaced, and the
facts deduced from it are rebuilt in the next pass. The search does not stop at the goal: it goes on
until the saturation is complete.

The proof line gives the size (number of axiom uses) instead of the number of passes, and a second
line says whether the proof is surely the shortest:

| Message | Meaning |
|---|---|
| `shortest proof (saturation complete …)` | No fact was discarded: no shorter proof exists. |
| `proof possibly not the shortest (…)` | Facts were discarded by `--term-depth` or `--exclude`, or the limit was reached: a shorter proof might use them. |

With a goal with variables, the last line says `full list, shortest proofs` or `list possibly
incomplete, proofs possibly not the shortest`. With `--trace`, each replaced proof is printed as
`shorter proof: ...`.

**When to use it.** When the length of the proof matters (to read it, or to write it with `--write`).
It is often much faster than `backward_chaining.py --shortest`:

| Goal | `backward_chaining.py --shortest` | `forward_chaining.py --shortest` |
|---|---|---|
| `thm (imp p1 p1)`, `--term-depth 5` (`axioms_clauses.prf`) | several minutes | 0.17 s |
| chain of 60 facts, transitive `ancestor` (`anc4`: `ancestor x y`, `ancestor y z`), `ancestor n0 n60` | 1.5 s | 0.3 s |

**Examples.** `tests/scripts/axioms_court_avant.prf` has the facts `a`, `b`, `c`, `d` and the axioms
`big (a (b (c (d q))))`, `s1 (q s)`, `r1 (a r)`, `q1 (r q)`:

```
python3 forward_chaining.py ../tests/scripts/axioms_court_avant.prf s
```
```
proof (depth 3, 3 passes): $($(fa (fb (fc (fd q))) ; big) s ; s1)
faith check: ok
```

```
python3 forward_chaining.py ../tests/scripts/axioms_court_avant.prf s --shortest --trace
```
```
fact: a
...
fact: s
shorter proof: q
shorter proof: s
proof (depth 4, size 4): $($($(fa r ; r1) q ; q1) s ; s1)
shortest proof (saturation complete: 7 facts, 5 passes)
faith check: ok
```

```
python3 forward_chaining.py ../tests/scripts/axioms_court.prf "ch ?x d" --shortest
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --shortest --share
```

### `--why`

**Syntax.** `--why` (no value). It can be combined with every other option.

**What it does.** When there is no proof (or no answer), the program explains the failure from the
facts it has computed, in the same form as `backward_chaining.py --why`. For each axiom whose
conclusion unifies with the goal, it gives the premises that have no fact (the failed sub-goals), and
explains them in turn. Each sub-goal is explained once; later it is marked `(see above)`. The
explanation can also say:

| Line | Meaning |
|---|---|
| `has facts` | The sub-goal has facts: it did not fail. |
| `no axiom concludes it` | No axiom can give this sub-goal (an axiom or a fact may be missing). |
| `deeper than N, no such fact is kept (--term-depth)` | The sub-goal is deeper than `--term-depth`: it can have no fact. |
| `contains an excluded symbol, no such fact is kept (--exclude)` | The sub-goal contains a symbol of `--exclude`. |
| `premises proved, fact deeper than N discarded: …` | All the premises have facts, but the conclusion was discarded (also: excluded symbol, limit reached). |
| `(and maybe others: too many combinations of facts)` | The search for failed premises was cut (more than 20000 unifications for this axiom). |

Two summary lines end the explanation: the failed sub-goals that no axiom concludes, and the
relevant signatures (head symbol and number of arguments) that have no fact at all. With `--magic`,
only the facts that answer a demand are computed, so this last line is less meaningful. The
explanation is cut after 200 lines. When a proof is found, `--why` changes nothing.

**When to use it.** When a goal you expected to be provable fails, to find the missing axiom or
fact, or to see whether `--term-depth` or `--exclude` is the cause.

**Examples.**

```
python3 forward_chaining.py axioms_famille.prf "ancestor eve allan" --why
```
```
no proof (saturation complete: 23 facts, 5 passes)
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
relevant signatures without any fact (0): none
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p2)" --term-depth 5 --why
```
```
no proof found (facts with terms deeper than 5 discarded; 723 facts, 6 passes)
why:
  thm (imp p1 p2):
    by MP: needs thm (imp _1 (imp p1 p2))
      thm (imp _1 (imp p1 p2)):
        by AK: needs prop p2
          prop p2: no axiom concludes it
...
                  thm (imp _1 (imp _2 (imp _3 (imp _4 (imp p1 p2))))): deeper than 5, no such fact is kept (--term-depth)
failed sub-goals that no axiom concludes (1): prop p2
relevant signatures without any fact (0): none
```

```
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s (s zero)))" --max 3 --why
python3 forward_chaining.py ../tests/scripts/axioms_court.prf "ch d ?y" --why
```

### `--dump FACTS.prf`

**Syntax.** `--dump FACTS.prf`, where `FACTS.prf` must be different from the input script. It can be
combined with every other option.

**What it does.** The program saturates completely (it does not stop at the first proof of the goal;
the proof it prints is still the one found with the fewest passes, or the shortest one with
`--shortest`), then writes the input script followed by every fact it has computed, in the order of
discovery, each one defined with its proof as a lemma `& factN (...)`, preceded by a comment that gives
the fact:

- a closed fact `C` (or `C = V` for a value clause) is a proof of `C = [*]` (or `C = V`); its proof
  names the facts already written that it uses;
- a fact with variables is abstracted over its variables, like an axiom:
  `& factN (^v0 ^v1 (...))` proves `^v0 ^v1 C = ^v0 ^v1 [*]`, and `factN t0 t1` is a proof of the
  instance (`$(factN t0 t1)` shows it reduced). Inside another fact with variables, it is used as
  `(factN v0 …)`. The names `v0`, `v1`, … (`vv0`, … if the script already uses them) and `factN` never
  clash with the names of the script.

The facts are written even when the goal has no proof (they are what is provable within the limits).
Each definition is checked by faith; with `--pl`, the written file is read again by pl, with, after it
(in a copy only), a check of each fact: its statement and its name must have the same conclusion
(for a fact with variables, its instance on the new symbols `v0`, … and `$(factN v0 …)`).
Two lines are added to the output:

```
facts written: FACTS.prf (N facts)
faith check of the facts: ok
```

and, with `--pl`, `pl-v15 check of FACTS.prf: ok`. If a check fails, the exit code is 3 (instead
of 0).

**When to use it.** To build a library of proved facts: the written file can be read by pl, and its
facts used as lemmas in other scripts (by copying the definitions, or by appending a script to it).
Take care with the size: without `--term-depth`, `--exclude` or `--magic`, the saturation can be large,
and with `--magic` only the facts relevant to the goal are written.

**Examples.**

```
python3 forward_chaining.py axioms_famille.prf "ancestor ?x ?y" --dump ancestors.prf --pl ../src/pl-v15
```
```
...
16 answer(s), full list (saturation complete: 23 facts, 5 passes)
facts written: ancestors.prf (23 facts)
faith check of the facts: ok
pl-v15 check of ancestors.prf: ok
```
The file ends with:
```
# ---- Facts saturated by forward_chaining.py, goal: ancestor ?x ?y (23 facts) ----
# parent allan brenda
& fact1 (f1).
...
# ancestor allan brenda
& fact8 ($(fact1 (ancestor allan brenda) ; anc1 allan brenda)).
...
# ancestor allan eve
& fact23 ($(fact1 (fact21 (ancestor allan eve)) ; anc2 allan brenda eve)).
```

Facts with variables (Peano addition):

```
python3 forward_chaining.py ../tests/scripts/axioms_peano.prf "plus ?a ?b (s (s zero))" --term-depth 3 --dump plus.prf
```
```
# plus zero ?0 ?0
& fact1 (^v0 ($(pz v0))).
# plus (s zero) ?0 (s ?0)
& fact2 (^v0 ($((fact1 v0) (plus (s zero) v0 (s v0)) ; ps zero v0 v0))).
# plus (s (s zero)) ?0 (s (s ?0))
& fact3 (^v0 ($((fact2 v0) (plus (s (s zero)) v0 (s (s v0))) ; ps (s zero) v0 (s v0)))).
```
A script appended to `plus.prf` can then prove `plus (s (s zero)) (s zero) (s (s (s zero)))` with
`$(fact3 (s zero))`.

Value facts (`safe_logic.prf`, with RPA):

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3 --magic --dump rpa.prf
```
writes 40 facts, among them
```
# imp (imp (imp p1 bot) bot) p1 = top
& fact9 ($(fact1 (imp (imp (imp p1 bot) bot) p1) ; RPA p1)).
```

## 6. Choosing between forward and backward chaining

| Situation | Advice |
|---|---|
| Script without function symbol (Datalog) | Both programs end; a "no" is definitive. |
| Goal with many variables, all the answers wanted (`thm ?x`, `ancestor ?x ?y`) | `forward_chaining.py` without `--magic`. |
| Goal with closed arguments in a large search space | `backward_chaining.py`, or `forward_chaining.py --magic`. |
| Shortest proof wanted | `--shortest` with either program; `forward_chaining.py --shortest` is often faster. |
| Explanation of a failure | `--why` with either program. |
| Left-recursive axioms (`anc3` of `axioms_famille.prf`) | Both programs handle them. |
| Guards that are cheap to saturate (`prop` with `--exclude`), complete fixed point | `backward_chaining.py --forward prop`: guards saturated forward, the rest backward. |
| Not sure, or let the program choose | `prove.py` chooses the program and the options (`--term-depth`, `--exclude`, ...) from the axioms and the goal, and tries several in turn ([prove.md](prove.md)). |

## 7. Performance

Some measured times, without `--magic`:

| Script and goal | Facts | Time |
|---|---|---|
| Chain of 150 `parent` facts, `ancestor` (right recursion), goal without answer | 11475 | 0.25 s |
| Binary tree of 511 nodes, same generation `sg`, goal without answer | 87890 | 2.8 s |
| Chain of 60 `parent` facts, `"ancestor ?x ?y"` (1830 answers) | 1890 | 2.3 s |

When the goal has many answers, most of the time is spent checking each proof with `faith.py` (and
with the C implementation if `--pl` is given), not in the saturation itself.

## 8. Calling the search from Python

The function `recherche_preuve(file, l, r, opts)` (`r` defaults to `[*]`) does what the command line does, prints the same
output, and returns a result that another program can use, for example to try another search when this one
fails:

```python
import forward_chaining as fc
res = fc.recherche_preuve('axioms_famille.prf', 'grandparent allan charles', '[*]', {'magic': True})
print(res.code, res.etat, res.preuve)
```

`opts` gives the options by their internal names (those of `options_defaut()`; `'magic': True` is `--magic`), the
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
