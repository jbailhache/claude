# Assertions `| S P` and `|| S P` (pl-v15, faith.py) — user guide

*French version: [assertions_fr.md](assertions_fr.md).*

An assertion `| S P` checks that two proofs have the **same conclusion**. In general `S` is the statement,
written as an axiom `a = b` whose conclusion is `a = b`, and `P` is its proof. The kernel is not changed: the
assertion is evaluated while reading, like `!`, `%` and `+`, and it **always reads as `P`**. So `& L | S P.`
gives the name `L` to the proof `P`, and an assertion can be put anywhere in a proof.

## 1. Syntax

```
| S P
```

- The statement comes first, then the proof.
- `S` and `P` are read as operands: parentheses are needed unless they are names, `[...]`, `(...)` or
  prefixed expressions (`$ x`, `^x y`, another `| x y`).
- `|` ends a name (since pl-v14 it was an ordinary character of names; no script used it).

```
& ax (f a = g a).
& bx (g a = h a).
| (f a = h a) (ax ; bx).          # anonymous
& L | (f a = h a) (ax ; bx).      # named: L is the proof ax ; bx
^x | (k x = k x) (k x).           # inside a lambda: x is an arbitrary symbol while reading
```

## 2. Comparison and results

The conclusions are compared **exactly**: same left side and same right side. With the hash-consed nodes of
pl, this is a pointer comparison, and α-equivalence comes free with De Bruijn indices. To compare after
reduction, write `$` on both sides: `| $(f a = h a) $(([*] f) a = h a)`.

| Result | Condition | Meaning |
|---|---|---|
| **true** | identical conclusions | `P` proves the statement; definitive, even if a reduction was stopped (the conclusion of a proof is what the kernel computes) |
| **false** | different conclusions, the four sides in normal form | different even after reduction (assuming confluence of the reduction of pl) |
| **not verified** | different conclusions, a side not in normal form | more reduction could make them equal |

A side is in normal form if one step of reduction (`reduce1step`) leaves it unchanged: no β-redex, no
η-redex, no `<`, `>`, `1`, `2`. No global flag is needed, and the caches of the reduction do not matter: the
test looks at the terms compared. A term without a normal form (Curry's paradox) always gives
"not verified".

## 3. Messages

The expressions differing are marked `<===`.

```
Assertion true : same conclusion for
    f a = h a
and ax ; bx
Both prove :
       f a
equals h a
```

```
Assertion false :
f a = h a proves :
       f a
equals h a <===
ax proves :
       f a
equals g a <===
```

```
Assertion not verified (conclusions differ, not in normal form; use $ to compare after reduction) :
f a = h a proves :
       f a <===
equals h a
[*] f a = h a proves :
       [*] f a <===
equals h a
```

pl prints a named proof by its name. As two identical expressions share the same node, a statement can
be printed with the name of a definition that has the same expression (`ax` for `(f a = g a)`).

## 4. Options and exit codes of pl-v15

- `-a`: the assertions that are true are not displayed (the others always are). `pl-v15 -qa FILE.prf`
  displays only the assertions that fail.
- Exit code: **0** all assertions true (or none), **1** file not found (unchanged), **2** an assertion is
  false, **3** an assertion is not verified and none is false.
- In interactive mode (also with a redirected input, `pl-v15 < FILE.prf`), the message appears as soon as
  `P` is read, before the usual display of the statement; the exit code is the same as in file mode.

```
../src/pl-v15 -Q ../tests/scripts/assert.prf          # exit code 2
../src/pl-v15 -Qa ../tests/scripts/assert_vraies.prf  # nothing displayed for the assertions, exit code 0
```

## 5. faith.py

`faith.py` checks the assertions in the same way, while parsing (`faith.assertions`: verdict, `S`, `P`
and their conclusions). From the command line:

```
python3 faith.py [-a] FILE.prf
```

reads the definitions and expressions of the script (no `"file.prf"` loading), prints the assertions in the
same format and returns the same exit codes (1 also for a statement that cannot be read). Differences in the
display: faith expands the definitions (expressions instead of names). Under a lambda, both print the symbol
(`k x`): the assertion is checked while the body is read, before the abstraction. A reduction that does not end within the fuel of
`nf` gives "not verified". Read by the search programs (a library, for example), the assertions are
checked and recorded without being printed.

faith also reads `@P` (RED of pl-v12 to pl-v15): its conclusion is that of the proof `P` reduced (βη, as
`reduce` in pl). This is what makes a schema of proof with hypotheses usable, `& S ^h1 ^h2 ^p … (…)` then
`@(S H1 H2 P …)`: the instance is checked on the reduced proof, with the actual hypotheses; wrong hypotheses
give a blocked term, not a false theorem (`$(S …)` is blocked: the conclusion of `S` was computed on the
indices). Examples: `scripts/hyp_schema.prf`, test `tests/scripts/assert_red.prf` (pl-v15 and faith). Full description:
[red.md](red.md).

## 6. Sealed assertions `|| S P`

```
|| S P
```

Same check as `| S P`, with the same verdicts, messages (prefixed by "Sealed") and exit codes. Only the
result differs:

| Verdict | `\| S P` reads as | `\|\| S P` reads as |
|---|---|---|
| true | `P` | the axiom `l = r`, where `l = r` is the common conclusion (opacity) |
| false, not verified | `P` | `P` (line "Not sealed : reads as the proof"): an unproved statement is never read |

Use `|` to check without changing anything (intermediate steps, tests, debugging, a conclusion computed
for each argument); use `||` for lemmas that are used many times, library lemmas and schemas.

```
& A1 (f a = g a).
& A2 (g a = h a).
& L1 (|| (f a = h a) (A1 ; A2)).        # L1 is the axiom f a = h a; A1 ; A2 is not used any more
& K ^x ^y (|| (thm (imp x (imp y x)) = [*]) P).
$(K p q).                               # thm (imp p (imp q p)) = [*]
```

- `||` is two bars with nothing between them; `| | S P X` is an assertion on `| S P`.
- Under a lambda, the check is made once, with the bound names as symbols; `^x (|| S P)` is a schema.
  The conclusion of an abstraction is computed once in any case (with `x` as a variable), so an instance by
  application `$(T t)` concludes `S` with `x` replaced, sealed or not; only an instance written directly can
  conclude something else (first matching case of `;`, `tests/scripts/assert_scelle.prf`).
- The result is the plain axiom node `l = r` (no mark): it is shared with an axiom that has the same sides,
  and the operators that look at the proof itself (`1`, `2`, `` ` ``, `@`, `~`) see this axiom.
- As for every definition, `& X (N)` where `N` is the node of an existing name renames that node, and the old
  name is no longer known (in every version of pl). So `& X (|| (f a = g a) A1)` when `A1` is the axiom
  `f a = g a` makes `A1` unknown (and so does a false sealed assertion whose proof is `A1`).
- faith.py: same verdicts; a true sealed assertion gives `('eq', l, r)`. The search programs read their
  definitions with faith: a sealed lemma is used as the axiom it proves (`equational_search.py`: `L1` in one
  step; `backward_chaining.py`: `K` as a clause), and its proof is not checked again.

Tests: `tests/scripts/assert_scelle.prf` (expected `tests/expected/pl-v15/assert_scelle.default.txt`,
`tests/expected/faith/assert_scelle.txt`).

## 7. Not done

- **Mark on the sealed node**: the result is the axiom `l = r` itself; a mark (a new kind of node) would tell
  a sealed lemma from an axiom in the outputs and avoid the sharing above, but needs a change of the kernel
  functions (`side1`).
- **Hypotheses** (`H1, …, Hn ⊢ A = B`), to be added later.
