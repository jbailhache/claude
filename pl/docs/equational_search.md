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
equation `L = R`, with the variables `x1 … xn`. Examples (`tests/scripts/groupe.prf`, a group):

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

Goal variables (`?x`) are not handled: `l` and `r` must be closed terms (they can contain lambdas).

Options can appear anywhere on the command line. An option with a value (`--max N`) takes the next
argument. An unknown option is rejected (`unknown option: …`, exit code 2).

| Option | Short description |
|---|---|
| `--pl PATH` | Also check the proof with the C implementation. |
| `--trace` | Print each new term reached, from `l` or from `r`. |
| `--max N` | Stop after N terms explored; default 20000. |
| `--max-size N` | Do not explore terms larger than N nodes; default 60. |
| `--write OUT.prf` | Write the script followed by the goal and its proof. |
| `--no-expand` | Do not use the expansive directions. |
| `--breadth` | Breadth-first search: a chain with the fewest steps. |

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

A "no" is **never definitive**. Even when the search space is exhausted, a rewriting chain through
larger terms, or a proof that is not a rewriting chain, may exist.

| Exit code | Meaning |
|---|---|
| 0 | Proof found. |
| 1 | No proof found. |
| 2 | Error in the command (wrong number of arguments, goal variables, and so on). |
| 3 | The proof failed its check (or the script could not be written). |

## 4. Examples

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b"
python3 equational_search.py ../tests/scripts/groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e"
python3 equational_search.py ../tests/scripts/groupe.prf "b" "mul (inv a) (mul a b)"
python3 equational_search.py ../tests/scripts/groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w"
python3 equational_search.py ../tests/scripts/combinateurs.prf "s k k a" "a"
python3 equational_search.py ../tests/scripts/combinateurs.prf "add (suc (suc zero)) (suc zero)" "suc (suc (suc zero))"
python3 equational_search.py ../tests/scripts/combinateurs.prf "f a" "[*]"
python3 equational_search.py famille.prf "grandparent allan charles" "[*]"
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
python3 equational_search.py ../tests/scripts/groupe.prf "inv (inv a)" "a"
python3 equational_search.py ../tests/scripts/groupe.prf "inv e" "e"
python3 equational_search.py ../tests/scripts/groupe.prf "inv (mul a b)" "mul (inv b) (inv a)"
```

The last one takes 9 steps (747 terms explored, 0.13 s):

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
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a"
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
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --pl ../src/pl-v15
```
```
...
faith check: ok
pl-v15 check: ok
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w" --pl ../src/pl-v15
```

### `--trace`

**Syntax.** `--trace` (no value).

**When to use it.** Use it to see which terms the search reaches, for example to understand why a
proof is not found. Each new term is printed with the side it comes from: `l:` for the search from
`l`, `r:` for the search from `r`. On a large search the output is very long; use it together with
`--max`.

**Examples.**

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --trace
```
```
l: mul (mul (inv a) a) b
l: mul e b
l: b
proof (3 rewriting steps, 5 terms explored): ...
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a" --trace --max 6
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
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --max 3
```
```
no proof found (limit of 3 terms reached)
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max 8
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
python3 equational_search.py ../tests/scripts/groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max-size 15
```
```
no proof found (search space exhausted: 649 terms of at most 15 nodes reachable from l and r)
```

Here `l` has 17 nodes and is not explored (the 649 terms come from `r` = `e`, by expansions); with
`--max-size 17` the proof is found.

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a" --max-size 9
```

### `--write OUT.prf`

**Syntax.** `--write OUT.prf`, where `OUT.prf` must be different from the input script.

**When to use it.** Use it to keep the proof found as a Proof Logic script that the C
implementation can read. The output file contains the input script, then the goal
(`$((l) = (r)).`) and its proof. With `--pl`, the written script is checked again by the C
implementation. The script is written only if the proof passed its check.

**Examples.**

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --write eq.prf --pl ../src/pl-v15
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
python3 equational_search.py ../tests/scripts/combinateurs.prf "s k k a" "a" --write skk.prf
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
python3 equational_search.py ../tests/scripts/groupe.prf "inv (inv a)" "a" --no-expand
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a" --no-expand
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
python3 equational_search.py ../tests/scripts/groupe.prf "inv (inv a)" "a" --breadth
```
```
proof (5 rewriting steps, 316 terms explored): ...
```

## 6. Choosing a search program

| Goal | Program |
|---|---|
| `l = [*]` (or `l = V`) from Horn, guarded or value clauses | `backward_chaining.py` or `forward_chaining.py` (also tried first by `equational_search.py`). |
| `l = r` between two terms, from equations `L = R` | `equational_search.py`. |
| Goal with variables (`?x`) | `backward_chaining.py` or `forward_chaining.py`. |
