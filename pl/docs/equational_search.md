# equational_search.py — user guide

*French version: [equational_search_fr.md](equational_search_fr.md). See also
[backward_chaining.md](backward_chaining.md) and [forward_chaining.md](forward_chaining.md).*

`python/equational_search.py` searches automatically for a proof of a goal `l = r` by **rewriting**.
The two sides `l` and `r` can be any terms, while `backward_chaining.py` and `forward_chaining.py`
prove goals `l = [*]` (or `l = V`) from clauses.

The axioms of the script are read as equations, usable in both directions. The program rewrites `l`
and `r`, one subterm at a time, until the two searches meet. The search is outside the kernel. Every
proof it finds is a Proof Logic expression, checked again by `faith.py` and, with `--pl`, by the C
implementation.

## 1. Principle

**Equations.** Each axiom of the script whose conclusion has the form `^x1 … ^xn (L = R)` gives an
equation `L = R`, with the variables `x1 … xn`. Examples (`tests/scripts/axioms_groupe.prf`, a group):

```
& assoc ^x ^y ^z (mul (mul x y) z = mul x (mul y z)).
& neutre_g ^x (mul e x = x).
& inv_g ^x (mul (inv x) x = e).
```

**Rewriting steps.** An equation can be used from left to right (`->`) or from right to left (`<-`).
A step replaces one subterm of the current term by the other side of an instance of the equation.
The subterm can be anywhere in the term, also under a lambda. Terms are kept in β normal form and
compared modulo βη.

**Expansive directions.** Some directions make terms grow from nothing:
- a direction whose source side is a bare variable, such as `neutre_d <-` (`x` becomes `mul x e`),
  is applied to every subterm in argument position (not to the function of an application, such as
  `mul` or `mul a` in `mul a b`);
- a direction whose target side has variables that do not occur in the source side, such as
  `inv_g <-` (`e` becomes `mul (inv ?x) ?x`), takes as value of each such variable every subterm in
  argument position of `l` and `r` (closed, that is, not depending on the lambdas around it).

These directions are needed for classic proofs, such as `inv (inv a) = a`:

```
  inv (inv a)
  = mul (inv (inv a)) e   [neutre_d <-]
  = mul (inv (inv a)) (mul (inv a) a)   [inv_g <-]
  = mul (mul (inv (inv a)) (inv a)) a   [assoc <-]
  = mul e a   [inv_g ->]
  = a   [neutre_g ->]
```

With `--no-expand`, they are not used (only the ordinary directions: source not a bare variable,
every variable of the target in the source).

**Search.** The search is bidirectional: from `l` and from `r` at the same time, until a term is
reached from both sides. By default it is **best-first**: each side keeps its terms ordered by a
priority, the size of the term plus the number of steps from `l` (or `r`), an expansive step counting
20; the side whose best term has the smaller priority expands it. A term is first expanded with the
ordinary directions only; its expansions are produced only when it comes out a second time, with its
priority increased by 19. So the expansive directions are tried only when no cheaper term remains, and
goals that need none are found as fast as without them. With `--breadth`, the search is breadth-first,
level by level, and gives a chain with the fewest steps.

**Proof.** The proof has the form `$(l ; p1 ; … ; pk)`, where each `pi` is an instance `A t1 … tn` of
an axiom placed in its context (congruence). The generalized transitivity `;` chains the steps in
either orientation.

**Goals `l = [*]`.** When `r` is `[*]`, backward chaining (as in `backward_chaining.py`) is tried
first; rewriting is used only if it fails.

**Completion (`--complete`).** Instead of searching, the program can first complete the equations
into a convergent rewriting system (Knuth-Bendix completion, see the option `--complete` in section 5):
each goal is then decided by computing the normal forms of `l` and `r`.

**Speed.** The directions are indexed by the head symbol and the number of arguments of their source:
at each position, only the directions that can match are tried. A term without lambda is already in
normal form and is not reduced again. In narrowing, the unification follows the bindings only where it
needs them, and after a step only the parts of the values that the step changed are checked again. The
results (proofs, numbers of terms, answers) are the same as without these improvements, 2 to 3.5 times
faster: `mul a b = mul b a` reaches its limit of 20000 terms in 1.1 s (3.2 s before), a sum of 7 terms
is proved in 0.5 s (1.7 s), 2000 narrowing states of `inv ?x = a` take 3.8 s (8.7 s).

**Display.** Terms with lambdas are displayed in the notation of the kernel, with De Bruijn indices:
`[ … ]` is a lambda, `*` is the variable of the nearest lambda, `'*` the variable of the next one, and
so on. For example `^y ^w (mul (inv y) (mul y w))` is displayed `[[mul (inv '*) (mul '* *)]]`.

## 2. Command syntax

Run the program from the `python/` directory:

```
python3 equational_search.py FILE.prf "l" "r" [options]
```

| Argument | Meaning |
|---|---|
| `FILE.prf` | The script that contains the axioms. |
| `"l"` | The left-hand side of the goal, in Proof Logic syntax and between quotes. |
| `"r"` | The right-hand side of the goal (required). It can be any term, or `[*]`. |

Goal variables (`?x`, `?y`, …) are handled by narrowing (section 5b): the program then gives values of
the variables with their proofs. Without variables, `l` and `r` are closed terms (they can contain
lambdas).

Options can appear anywhere on the command line. An option with a value (`--max N`) takes the next
argument. An unknown option is rejected (`unknown option: …`, exit code 2).

| Option | Short description |
|---|---|
| `--pl PATH` | Also check the proof with the C implementation. |
| `--trace` | Print each new term reached, from `l` or from `r`. |
| `--max N` | Stop after N terms explored; default 20000. |
| `--max-size N` | Do not explore terms larger than N nodes; default 60. |
| `--write OUT.prf` | Write the script followed by the goal and its proof. |
| `--library LIB.prf`, `--lemma NAME`, `--generalize C1,…` | Read a lemma library after the script; record the proof found as a lemma ([library.md](library.md)). |
| `--no-expand` | Do not use the expansive directions. |
| `--breadth` | Breadth-first search: a chain with the fewest steps. |
| `--complete` | Knuth-Bendix completion first: goal decided by normal forms. |
| `--precedence S1,S2,…` | Precedence of the symbols for `--complete` (greatest first). |
| `--max-rules N` | Stop the completion after N rules made; default 200 (25 with `--ordered`). |
| `--ordered` | Ordered completion: equations that cannot be oriented (commutativity) are kept. |
| `--answers N` | Goal with variables: stop after N answers; default 10. |
| `--share` | Repeated parts of the proof defined once as lemmas. |
| `--why` | On failure, explain why the search found no proof. |

## 3. Output and exit codes

The program prints the proof, then the chain of terms, with the axiom and the direction used at each
step, then the checks:

```
proof (3 rewriting steps, 5 terms explored): $((((mul (inv a) (mul a b) ; assoc (inv a) a b) ; mul (inv_g a) b) ; neutre_g b))
  mul (inv a) (mul a b)
  = mul (mul (inv a) a) b   [assoc <-]
  = mul e b   [inv_g ->]
  = b   [neutre_g ->]
faith check: ok
```

When the proof comes from backward chaining (goal `l = [*]`), the first line is
`proof (backward chaining, depth D): …` and there is no chain. When backward chaining fails, its
message is printed (`backward chaining: no proof (...)`) before the rewriting search.

**Messages when the search fails.**

| Message | Meaning |
|---|---|
| `no proof found (limit of N terms reached)` | The search stopped on `--max`. |
| `no proof found (search space exhausted: …)` | Every term of at most `--max-size` nodes reachable from `l` and `r` was explored, without meeting. |
| `no proof found (terms nested too deeply)` | The terms became too deep for Python. |

A "no" of the search is **never definitive**. Even when the search space is exhausted, a rewriting
chain through larger terms, or a proof that is not a rewriting chain, may exist. With `--complete`,
when the completion succeeds and every equation was used, the message
`no proof: different normal forms in a complete system, l = r does not follow from the equations`
is definitive: `l = r` is not a consequence of the equations (a proof that uses other axioms than
equations may still exist).

| Exit code | Meaning |
|---|---|
| 0 | Proof found. |
| 1 | No proof found. |
| 2 | Error in the command (wrong number of arguments, goal variables with `r` = `[*]`, and so on). |
| 3 | The proof failed its check (or the script could not be written). |

## 4. Examples

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "b" "mul (inv a) (mul a b)"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w"
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "s k k a" "a"
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add (suc (suc zero)) (suc zero)" "suc (suc (suc zero))"
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "f a" "[*]"
python3 equational_search.py axioms_famille.prf "grandparent allan charles" "[*]"
```

The second example proves `(ab)(b⁻¹a⁻¹) = e` in 5 steps:

```
  mul (mul a b) (mul (inv b) (inv a))
  = mul a (mul b (mul (inv b) (inv a)))   [assoc ->]
  = mul a (mul (mul b (inv b)) (inv a))   [assoc <-]
  = mul a (mul e (inv a))   [inv_d ->]
  = mul a (inv a)   [neutre_g ->]
  = e   [inv_d ->]
```

The third example is the first one with the sides swapped: the chain uses `neutre_g <-` (`b` becomes
`mul e b`), found by the search from `r`.

The fourth example rewrites under two lambdas.

The fifth example computes with combinators (`s k k a = a`).

In the seventh example, backward chaining fails, then rewriting finds `f a = g b = [*]`:

```
backward chaining: no proof (tabling complete: 1 calls, 0 answers, 2 passes)
proof (2 rewriting steps, 4 terms explored): $(((f a ; eq1) ; eq2))
```

In the last example, backward chaining finds the proof directly:

```
proof (backward chaining, depth 2): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
```

With the expansive directions, the classic consequences of the group axioms are also proved:

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv e" "e"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)"
```

The last one takes 9 steps (747 terms explored, 0.09 s):

```
  inv (mul a b)
  = mul (inv (mul a b)) e   [neutre_d <-]
  = mul (inv (mul a b)) (mul a (inv a))   [inv_d <-]
  = mul (mul (inv (mul a b)) a) (inv a)   [assoc <-]
  = mul (mul (inv (mul a b)) (mul a e)) (inv a)   [neutre_d <-]
  = mul (mul (inv (mul a b)) (mul a (mul b (inv b)))) (inv a)   [inv_d <-]
  = mul (mul (inv (mul a b)) (mul (mul a b) (inv b))) (inv a)   [assoc <-]
  = mul (mul (mul (inv (mul a b)) (mul a b)) (inv b)) (inv a)   [assoc <-]
  = mul (mul e (inv b)) (inv a)   [inv_g ->]
  = mul (inv b) (inv a)   [neutre_g ->]
```

A goal that is not true in every group is not proved:

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a"
```
```
no proof found (limit of 20000 terms reached)
```

## 5. Options

### `--pl PATH`

**Syntax.** `--pl PATH_TO_PL`, where `PATH_TO_PL` is a compiled C implementation (`../src/pl-v15`,
`../src/pl-v14`, …).

**When to use it.** Use it when you need the proof to be accepted by the reference implementation
and not only by `faith.py`. This is the case before you publish a proof or write it in a script. The
C implementation must have been compiled first (`cd ../src && make`, or
`cc -O2 -DGLOBAL -o pl-v15 pl-v15.c`). Proofs that rewrite under two lambdas are not accepted by
`pl-v12`, which does not compute the conclusion of an axiom instance placed under two lambdas; use
`pl-v13` or later.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --pl ../src/pl-v15
```
```
...
faith check: ok
pl-v15 check: ok
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w" --pl ../src/pl-v15
```

### `--trace`

**Syntax.** `--trace` (no value).

**When to use it.** Use it to see which terms the search reaches, for example to understand why a
proof is not found. Each new term is printed with the side it comes from: `l:` for the search from
`l`, `r:` for the search from `r`. On a large search the output is very long; use it together with
`--max`.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --trace
```
```
l: mul (mul (inv a) a) b
l: mul e b
l: b
proof (3 rewriting steps, 5 terms explored): ...
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --trace --max 6
```
```
l: mul e (mul a b)
l: mul (mul a b) e
l: mul (mul e a) b
l: mul (mul a e) b
no proof found (limit of 6 terms reached)
```

No ordinary direction applies to `mul a b` or to `mul b a`: only the expansive directions
(section 1) make terms here.

### `--max N`

**Syntax.** `--max N`, where N is a positive integer: the maximum number of terms explored (from
both sides together). The default is 20000.

**When to use it.** Use it to bound the time and memory of the search when the equations generate
many terms, for example associativity with long products. Increase it when the message is
`limit of N terms reached` and you think that a longer chain exists.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --max 3
```
```
no proof found (limit of 3 terms reached)
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max 8
```
```
no proof found (limit of 8 terms reached)
```

With the default value, this goal is proved after exploring 10 terms.

### `--max-size N`

**Syntax.** `--max-size N`, where N is a positive integer: the maximum size of an explored term, in
nodes (each symbol, each variable, each application and each lambda counts 1; `mul a b` has 5
nodes). The default is 60.

**When to use it.** Use it to keep the search finite when the equations can make terms grow without
end (for example associativity, or an equation used in the direction that enlarges terms). Decrease
it to make the search faster. Increase it when the proof goes through terms larger than both `l` and
`r`. It must be at least the size of `l` and of `r`, otherwise the search does not even start.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max-size 15
```
```
no proof found (search space exhausted: 649 terms of at most 15 nodes reachable from l and r)
```

Here `l` has 17 nodes and is not explored (the 649 terms come from `r` = `e`, by expansions); with
`--max-size 17` the proof is found.

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --max-size 9
```

### `--write OUT.prf`

**Syntax.** `--write OUT.prf`, where `OUT.prf` must be different from the input script.

**When to use it.** Use it to keep the proof found as a Proof Logic script that the C
implementation can read. The output file contains the input script, then the goal
(`$((l) = (r)).`) and its proof. With `--pl`, the written script is checked again by the C
implementation. The script is written only if the proof passed its check.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --write eq.prf --pl ../src/pl-v15
```
```
...
pl-v15 check: ok
script written: eq.prf (1 proof(s))
pl-v15 check of eq.prf: ok
```

End of `eq.prf`:

```
# ---- Proofs found by equational_search.py, goal: mul (inv a) (mul a b) = b ----
$((mul (inv a) (mul a b)) = (b)).
$((((mul (inv a) (mul a b) ; assoc (inv a) a b) ; mul (inv_g a) b) ; neutre_g b)).
```

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "s k k a" "a" --write skk.prf
```

### `--no-expand`

**Syntax.** `--no-expand` (no value).

**What it does.** Only the ordinary directions are used: a direction whose source side is a bare
variable, or whose target side has a variable that does not occur in the source side, is not used
(see section 1). This was the behaviour of the first version of the program.

**When to use it.** When the goal is known to need no expansion (a computation, a normalisation):
the search space is then much smaller, and a failure is reached faster, often with "search space
exhausted". Without it, a goal that needs no expansion is found with the same proof and the same
number of terms, since the expansions come last.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a" --no-expand
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --no-expand
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
```

### `--breadth`

**Syntax.** `--breadth` (no value).

**What it does.** The search is breadth-first, level by level: the side whose frontier (the terms
reached at the last level) is the smaller expands a whole level; when the two searches meet, the
level is finished and the meeting with the fewest steps in all is kept. The chain found therefore has
the fewest rewriting steps (among the chains through terms of at most `--max-size` nodes).

**When to use it.** When the length of the chain matters. It is much costlier with expansions, which
are then all tried at every level: `inv (inv a) = a` explores 316 terms (97 by default),
`mul (mul a b) (mul (inv b) (inv a)) = e` 10041 terms (10 by default), and
`inv (mul a b) = mul (inv b) (inv a)` is not found within 200000 terms (747 by default). With
`--no-expand`, it gives the same results as the default search on the examples of section 4.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a" --breadth
```
```
proof (5 rewriting steps, 316 terms explored): ...
```

### `--complete`

**Syntax.** `--complete` (no value). `--precedence` and `--max-rules` imply it.

**What it does.** Before any search, the program runs a **Knuth-Bendix completion** of the equations:

- Only the *first-order* equations are used: symbols applied to arguments, variables never applied,
  no lambda and no `[*]` (for example `ss ^x ^y ^z (s x y z = x z (y z))` is not first-order: `x` is
  applied). The others are listed in `equations not used by completion (not first-order): …`.
- Each equation is oriented into a rule `L -> R` with `L > R` for the **lexicographic path order**
  (LPO) given by a precedence on the symbols (see `--precedence`), which guarantees that rewriting
  terminates.
- The *critical pairs* (overlaps of two rules) are computed; each one, reduced to normal form, that is
  not trivial becomes a new rule; a rule whose left-hand side can be rewritten by a newer rule becomes
  an equation again, and right-hand sides are kept in normal form.
- When no critical pair remains, the system is **complete** (terminating and confluent): two terms are
  equal by the equations if and only if they have the same normal form.

Each rule made is a **proved lemma** `& kbN (^v0 ^v1 (proof))`: its proof is a chain `$(s ; p1 ; …)`
of instances of axioms and of earlier lemmas in their contexts, checked by faith when the lemma is
made (an axiom that needs no proof keeps its name, for example `assoc`). The proof of the goal uses
these lemmas; their definitions are printed (`lemmas used (N):`), checked again with the proof, and
written before it by `--write`.

The output begins with the result of the completion, the precedence and the rules:

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --complete --pl ../src/pl-v15
```
```
completion: complete system of 10 rules, 93 critical pairs processed, 12 rules made
precedence: inv > mul > e > a > b
  neutre_g: mul e ?0 -> ?0
  neutre_d: mul ?0 e -> ?0
  inv_g: mul (inv ?0) ?0 -> e
  kb1: inv e -> e
  inv_d: mul ?0 (inv ?0) -> e
  assoc: mul (mul ?0 ?1) ?2 -> mul ?0 (mul ?1 ?2)
  kb2: mul (inv ?0) (mul ?0 ?1) -> ?1
  kb3: inv (inv ?0) -> ?0
  kb4: mul ?1 (mul (inv ?1) ?0) -> ?0
  kb7: inv (mul ?0 ?1) -> mul (inv ?1) (inv ?0)
lemmas used (4):
& kb2 (^v0 ^v1 ($((((mul (inv v0) (mul v0 v1) ; assoc (inv v0) v0 v1) ; mul (inv_g v0) v1) ; neutre_g v1)))).
& kb5 (^v0 ^v1 ($(((mul v0 (mul v1 (inv (mul v0 v1))) ; assoc v0 v1 (inv (mul v0 v1))) ; inv_d (mul v0 v1))))).
& kb6 (^v0 ^v1 ($((((mul v0 (inv (mul v1 v0)) ; kb2 v1 (mul v0 (inv (mul v1 v0)))) ; mul (inv v1) (kb5 v1 v0)) ; neutre_d (inv v1))))).
& kb7 (^v0 ^v1 ($(((inv (mul v0 v1) ; kb2 v1 (inv (mul v0 v1))) ; mul (inv v1) (kb6 v1 v0))))).
proof (completion, normal form mul (inv b) (inv a), 1 rewriting steps): $((inv (mul a b) ; kb7 a b))
  inv (mul a b)
  = mul (inv b) (inv a)   [kb7 ->]
faith check: ok
pl-v15 check: ok
```

These are the 10 rules of the classical complete system of groups (in 0.04 s). `kb5` and `kb6` are
intermediate lemmas, used by the proof of `kb7` and no longer rules.

**Results.**

| Result of the completion | Normal forms of `l` and `r` | Outcome |
|---|---|---|
| complete system | equal | proof `$(l ; … ; r)`: rewriting of `l` to the normal form, then back to `r` |
| complete system | different | `no proof: different normal forms in a complete system, …` (exit code 1): **definitive** if every equation was used; otherwise the search goes on |
| failed (`equation that cannot be oriented: …`, `limit of N rules reached`, `limit of N critical pairs reached`) | equal | proof (the rules found are proved and terminate) |
| failed | different | `incomplete system: rewriting search with the rules`: the search of section 1 goes on, with the proved rules as extra equations |

When the goal is not first-order, the search goes on with the rules as extra equations.

**When to use it.** For equational theories that have a complete system for the LPO (groups, monoids,
Peano addition with `add` defined by recursion on its first argument, …): goals are then decided at
once, with a definitive "no", and the lemmas found can be reused. It is less useful for theories with
commutativity (`plus x y = plus y x` cannot be oriented by any LPO: use `--ordered`), or whose completion
does not end.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --complete
```
```
...
normal forms: mul a b and mul b a
no proof: different normal forms in a complete system, l = r does not follow from the equations
```

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add (suc zero) (suc zero)" "add zero (suc (suc zero))" --complete
```
```
completion: complete system of 4 rules, 4 critical pairs processed, 4 rules made
precedence: f > g > k > add > suc > zero > a > b
equations not used by completion (not first-order): ss, eq2
...
```

```
python3 equational_search.py ../tests/scripts/axioms_commutatif.prf "plus a zero" "a" --complete
```
```
completion: failed (equation that cannot be oriented: plus ?0 ?1 = plus ?1 ?0)
precedence: plus > zero > a
  zg: plus zero ?0 -> ?0
normal forms: plus a zero and a
incomplete system: rewriting search with the rules
proof (2 rewriting steps, 4 terms explored): $(((plus a zero ; com a zero) ; zg a))
...
```

### `--precedence S1,S2,…`

**Syntax.** `--precedence S1,S2,…`: symbols separated by commas, without spaces, the greatest first.
It implies `--complete`.

**What it does.** It fixes the precedence of the LPO: the symbols given are greater than all the
others, in the order given. The other symbols follow in the default order: first each axiom `L = R` is
oriented as it is written (the head symbol of `L` is made greater than the other symbols of `R`, which
ensures `L > R`), then, between symbols without such a constraint, unary symbols first, then symbols
of higher arity, constants last (and, at equal rank, in the order of first appearance).

**When to use it.** When the default precedence makes the completion fail or not end. The precedence
decides which rules are made: with `mul` greater than `inv`, the equation
`inv (mul x y) = mul (inv y) (inv x)` cannot be oriented and the completion of the group axioms fails.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --precedence mul,inv,e
```
```
completion: failed (equation that cannot be oriented: inv (mul ?3 ?2) = mul (inv ?2) (inv ?3))
precedence: mul > inv > e > a > b
...
```

The search then finds a proof with the lemmas already proved.

### `--max-rules N`

**Syntax.** `--max-rules N`, where N is a positive integer; the default is 200, or 25 with `--ordered`. It implies
`--complete`.

**What it does.** The completion stops after N rules made (`limit of N rules reached`). The number of
critical pairs processed is bounded by `--max` (default 20000).

**When to use it.** When the completion does not end, to keep the time bounded: for example
`f (g (f x)) = g (f x)` makes the rules `f (g^n (f x)) -> g^n (f x)` for every n.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_divergent.prf "f (g (f a))" "g (f a)" --max-rules 5
```
```
completion: failed (limit of 5 rules reached)
precedence: f > g > a
  d: f (g (f ?0)) -> g (f ?0)
  kb1: f (g (g (f ?0))) -> g (g (f ?0))
...
proof (completion, normal form g (f a), 1 rewriting steps): $((f (g (f a)) ; d a))
```

### `--ordered`

**Syntax.** `--ordered` (no value). It implies `--complete`.

**What it does.** **Ordered completion** (also called *unfailing* completion): an equation that cannot be
oriented, such as commutativity `plus x y = plus y x`, no longer makes the completion fail. It is kept
as an **equation** (printed `L = R   (ordered)`), proved like the rules (`& kbN (...)` or the name of the
axiom), and used in both directions, but only on instances that decrease for the LPO (*ordered
rewriting*: `plus a b -> plus b a` when `plus a b > plus b a`). The critical pairs are computed with the
equations too (in both directions, only for overlaps where both steps can decrease). A new rule or
equation that is **ground joinable** is not kept: for each order between the values of its variables
(equalities included, at most 4 variables), the variables are compared by this order in the LPO and both
sides are rewritten to the same term.

When no critical pair remains, the system is **ground complete**: two closed terms are equal by the
equations if and only if they have the same normal form (the LPO compares every pair of closed terms).
A goal `l = r` without variables is then decided as with `--complete`: same normal form, proof;
different normal forms, a definitive "no" (exit code 1). An equation whose two sides do not have the
same variables cannot be used on every closed instance: the system is then not decisive
(`not decisive: …`). For goals with variables (section 5b), the equations are narrowing steps in both
directions, and only the rules normalise the terms.

**When to use it.** For theories with commutativity (commutative monoids, for example): `--complete`
fails on them (`equation that cannot be oriented`). The ordered completion of
associativity and commutativity keeps `assoc` as a rule and two equations, commutativity and
left commutativity `x (y z) = y (x z)`: normal forms are then sums sorted by the precedence.

**Limits.** The ordered completion does not always end even when `--complete` would fail quickly: for
abelian groups it makes the rules `x (y (inv x)) -> y`, `x (y (z (inv x))) -> y z`, … without end
(equal normal forms still give a proof, otherwise the search goes on with the proved rules and
equations). This is why, with `--ordered`, `--max-rules` is 25 by default (instead of 200): the
abelian group stops after 0.1 s; with 200 rules, it would take far more than a minute. The ground
joinability test is costly (a commutative monoid takes about 1.2 s): for small goals, the search
without `--ordered` is faster (0.05 s); `--ordered` pays when the goal is large (sums of 7 terms or
more, which the search does not find within its limit) or when a definitive "no" is wanted.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus (plus a zero) (plus b a)" "plus a (plus a b)" --ordered --pl ../src/pl-v15
```
```
completion: ground complete system of 3 rules and 3 equations (ordered completion), 104 critical pairs processed, 6 rules and equations made
precedence: plus > zero > a > b
  zero_g: plus zero ?0 -> ?0
  kb1: plus ?0 zero -> ?0
  assoc: plus (plus ?0 ?1) ?2 -> plus ?0 (plus ?1 ?2)
  com: plus ?0 ?1 = plus ?1 ?0   (ordered)
  kb2: plus ?0 (plus ?1 ?2) = plus ?2 (plus ?0 ?1)   (ordered)
  kb3: plus ?0 (plus ?1 ?2) = plus ?1 (plus ?0 ?2)   (ordered)
lemmas used (1):
& kb2 (^v0 ^v1 ^v2 ($(((plus v0 (plus v1 v2) ; assoc v0 v1 v2) ; com (plus v0 v1) v2)))).
proof (completion, normal form plus b (plus a a), 4 rewriting steps): ...
faith check: ok
pl-v15 check: ok
```

```
python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus a c" --ordered
```
```
...
normal forms: plus b a and plus c a
no proof: different normal forms in a ground complete system, l = r does not follow from the equations
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe_abelien.prf "inv (mul a b)" "mul (inv a) (inv b)" --ordered --max-rules 20
```
```
completion: failed (limit of 20 rules reached)
...
proof (3 rewriting steps, 9 terms explored): $((((inv (mul a b) ; inv (kb16 b a)) ; kb6 (mul (inv b) (inv a))) ; com (inv a) (inv b)))
```

### `--simp`

Simplifies both sides first with the equations oriented by the LPO ([simp.md](simp.md)); equal
normal forms give the proof at once, otherwise the search (or `--complete`) works on the simplified goal and
the proof of the original goal is glued: `$(l ; steps ; (proof of l' = r') ; steps back to r)`. Closed
first-order goals only. `inv (inv (mul e a)) = mul a e --simp`: 97 terms explored instead of 116.

### `--share`

**Syntax.** `--share` (no value).

**What it does.** As with `backward_chaining.py --share`, the parts of the proof that would be written
several times are defined once as lemmas `& lemma1 (...).` and replaced by their name. In a rewriting
chain, the repeated parts are mostly terms of the context, written again at each step: a term is also a
proof (of itself), so it can be named like a sub-proof. Only what makes the text shorter is named
(counting the definition); the definitions are printed, then `sharing: N lemma(s), X characters instead
of Y` and the proof with the names (`proof with shared sub-proofs: …`), checked by faith and pl with
the definitions, and written by `--write` after the lemmas of the completion. Also for goals with
variables (the names are shared between the answers).

**When to use it.** For long proofs whose steps repeat large contexts (ordered completion, sums). The
gain is smaller than for backward chaining (about 10 %): most of the text is in the contexts that differ
from one step to the next. If nothing is worth naming, the message is `sharing: no repeated sub-proof
worth naming` and the proof is unchanged.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus (plus a (plus b c)) (plus (plus d e) (plus a b))" "plus (plus b a) (plus (plus e d) (plus (plus c b) a))" --ordered --share
```
```
...
& lemma1 (plus (plus c b) a).
& lemma2 (plus (plus d e) (plus a b)).
sharing: 2 lemma(s), 1215 characters instead of 1366
proof with shared sub-proofs: $(((((((((((((((((((((((((((plus (plus a (plus b c)) lemma2 ; assoc a (plus b c) lemma2) ; ...
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a ?x) ?y" "b" --complete --answers 3 --share
```

### `--why`

**Syntax.** `--why` (no value).

**What it does.** When the rewriting search finds no proof, it prints an explanation (`why:`, 200 lines
at most):

- the number of terms reached from `l` and from `r`, and the 8 smallest of each side;
- the two closest terms, one from each side (among the 200 smallest of each side), with the number of
  nodes that differ: often the step that is missing is between them;
- the number of rewritings not explored because the term was larger than `--max-size`;
- with `--no-expand`, the expansive directions that were not used; otherwise, the values tried for the
  variables that occur only in the target of a direction (taken in `l` and `r`: section 1);
- the definitions of the script that are not equations (no `=`, or trivial).

**When to use it.** To see why a goal is not proved: a missing direction (`--no-expand`), a too small
`--max-size`, a value of an extra variable that is not in `l` nor in `r`, or a missing axiom.

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a" --no-expand --why
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
why:
  terms reached from l: 1 (all listed)
    inv (inv a)
  terms reached from r: 1 (all listed)
    a
  closest terms (among the 200 smallest of each side, 6 nodes differ):
    from l: inv (inv a)
    from r: a
  expansive directions not used (--no-expand): neutre_g <-, neutre_d <-, inv_g <-, inv_d <-
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a (mul b (mul a b))" "e" --why --max-size 9 --max 3000
```
```
no proof found (search space exhausted: 23 terms of at most 9 nodes reachable from l and r)
why:
  terms reached from l: 1 (all listed)
    mul a (mul b (mul a b))
  terms reached from r: 22
    e
    ...
  rewritings not explored (terms larger than --max-size 9): 494
  values tried for the variables only in the target of a direction: a, b, e, mul a b, mul b (mul a b), mul a (mul b (mul a b))
```

### Written scripts as a library

A script written by `--write` (the input script, then the lemmas `kbN` of the completion or `lemmaN` of
`--share`, then the goals and their proofs) can be given back as input: every definition whose
conclusion is an equation is an equation for the search, lemmas included (their conclusion is
computed by faith), so the lemmas proved once are reused as axioms. New lemmas of the completion take
other names. The same holds for the facts written by `forward_chaining.py --dump` (as clauses, for goals
`l = [*]`).

```
python3 equational_search.py ../tests/expected/equational_search/kb_ecrit.prf "mul (inv (inv a)) (inv (inv b))" "mul a b"
```
```
proof (2 rewriting steps, 5 terms explored): $(((mul (inv (inv a)) (inv (inv b)) ; mul (kb3 a) (inv (inv b))) ; mul a (kb3 b)))
  mul (inv (inv a)) (inv (inv b))
  = mul a (inv (inv b))   [kb3 <-]
  = mul a b   [kb3 <-]
faith check: ok
```

The lemma `kb3` (`inv (inv x) = x`), proved by an earlier `--complete --write`, is used directly.

## 5b. Goals with variables

**Syntax.** Variables are written `?x`, `?y`, … in `l`, in `r` or in both (a name used on both sides
is the same variable), for example `"mul ?x a" "e"`. `l` and `r` must then be first-order terms
(symbols applied to arguments, no lambda); `r` cannot be `[*]` (for goals `l = [*]` with variables,
use `backward_chaining.py` or `forward_chaining.py`: the message is
`goal variables with r = [*]: use backward_chaining.py or forward_chaining.py`, exit code 2).

**What it does.** The program looks for values of the variables that make `l = r` provable, by
**narrowing**: a state is a pair of terms `s = t` (at first `l = r`); a step unifies a subterm of `s`
or `t` (in argument position, not a variable) with the left-hand side of a rule, replaces it by the
right-hand side and applies the unifier to the whole state, which can give values to the variables of
the goal; an answer is found when `s` and `t` unify. The states are explored best-first (smallest
terms and fewest steps first). The rules are:

- with `--complete`, the rules of the completion (section 5, `--complete`); when the completion
  succeeds, the narrowing is **normalising**: each term is put in normal form, and a state or an answer
  in which a value of a goal variable is not in normal form is discarded (values in normal form are
  enough: the others are equal to them); an answer that is an instance of another one (up to
  normalisation) is discarded too;
- otherwise, the ordinary directions of the equations (`->` and `<-`, section 1); the answers are then
  often redundant (`x = e`, `x = mul e e`, …).

Each answer is printed as in `backward_chaining.py`, with its proof (the narrowing steps, instantiated
by the answer), checked by faith and, with `--pl`, by pl. A variable that stays free is shown `_1`,
`_2`, …: any value is a solution, and the proof is given for `[*]`. The list ends with
`N answer(s), list possibly incomplete (…)`; the search stops after `--answers N` answers (10 by
default), after `--max` states (2000 by default for the narrowing) or when no state remains. The list is
never claimed complete. With `--write`, every answer and its proof are written (after the lemmas of
the completion).

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul ?x a" "e" --complete --pl ../src/pl-v15
```
```
completion: complete system of 10 rules, 93 critical pairs processed, 12 rules made
...
answer 1: mul (inv a) a = e   (x = inv a)
proof (narrowing, 1 rewriting steps): $((mul (inv a) a ; inv_g a))
faith check: ok
pl-v15 check: ok
1 answer(s), list possibly incomplete (search space exhausted: 29 states with terms of at most 60 nodes)
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul ?x ?y" "e" --complete
```
```
...
answer 1: mul (inv _1) _1 = e   (x = inv _1, y = _1)
(_1: any value; proof given for [*])
proof (narrowing, 1 rewriting steps): $((mul (inv [*]) [*] ; inv_g [*]))
...
1 answer(s), list possibly incomplete (limit of 2000 states reached)
```

The answers `x = e, y = e` and `x = _1, y = inv _1`, found first, are instances of this one (up to
normalisation: `inv (inv _1)` is `_1`) and are discarded.

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add ?x ?y" "suc (suc zero)" --complete
```
```
...
answer 1: add zero (suc (suc zero)) = suc (suc zero)   (x = zero, y = suc (suc zero))
...
answer 2: add (suc zero) (suc zero) = suc (suc zero)   (x = suc zero, y = suc zero)
...
answer 3: add (suc (suc zero)) zero = suc (suc zero)   (x = suc (suc zero), y = zero)
...
3 answer(s), list possibly incomplete (search space exhausted: 56 states with terms of at most 60 nodes)
```

Without `--complete`, `add ?x (suc zero) = suc (suc zero)` gives `x = suc zero`, then
`x = suc (add zero zero)`, `x = suc (add zero (add zero zero))`, …: equal values, not in normal form.

**Limits.** An answer that is an instance of another one only through equations (for example
`x = mul (inv a) (inv _1), y = mul _1 b` and `x = inv _1, y = mul _1 (mul (inv a) b)` for
`mul (mul a ?x) ?y = b`) is not recognised as such: only instances by matching, then normalisation,
are discarded. Narrowing can go on without end (`inv ?x = a`: values `mul _1 _2`, …, never answers):
then the limit `--max` stops it.

### `--answers N`

**Syntax.** `--answers N`, where N is a positive integer; the default is 10.

**What it does.** For a goal with variables, the search stops after N answers
(`limit of N answers reached`).

**Examples.**

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add ?x (suc zero)" "suc (suc zero)" --answers 3
```

## 6. Choosing a search program

| Goal | Program |
|---|---|
| `l = [*]` (or `l = V`) from Horn, guarded or value clauses | `backward_chaining.py` or `forward_chaining.py` (also tried first by `equational_search.py`). |
| `l = r` between two terms, from equations `L = R` | `equational_search.py`. |
| `l = r` between closed terms, from closed equations (decision, definitive "no") | `congruence_closure.py` ([congruence_closure.md](congruence_closure.md)). |
| Goal `l = [*]` with variables (`?x`) | `backward_chaining.py` or `forward_chaining.py`. |
| Goal `l = r` with variables, from equations | `equational_search.py` (narrowing, with `--complete` if possible). |
| Not sure, or let the program choose | `prove.py` chooses the program and the options (`--term-depth`, `--exclude`, ...) from the axioms and the goal, and tries several in turn ([prove.md](prove.md)). |

## 7. Calling the search from Python

The function `recherche_preuve(file, l, r, opts)` does what the command line does, prints the same
output, and returns a result that another program can use, for example to try another search when this one
fails:

```python
import equational_search as es
res = es.recherche_preuve('../tests/scripts/axioms_groupe.prf', 'mul a b', 'mul b a', {'complete': True})
print(res.code, res.etat, res.preuve)
```

`opts` gives the options by their internal names (those of `options_defaut()`; `'complete': True` is `--complete`), the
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
