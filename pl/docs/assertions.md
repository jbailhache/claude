# Assertions `| S P` (pl-v15, faith.py) — user guide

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
display: faith expands the definitions (expressions instead of names), and under a lambda prints the De
Bruijn index (`k *`) where pl prints the symbol (`k x`). A reduction that does not end within the fuel of
`nf` gives "not verified". Read by the search programs (a library, for example), the assertions are
checked and recorded without being printed.

## 6. Not done (on purpose)

**Sealing**: `| S P` returning `S` when the assertion is true would make lemmas opaque, but `L` would then
look like an axiom (an `=` in the proofs), and the operators that look at the proof itself (`1`, `2`, `` ` ``,
`@`, `~`, a blocked `;`) would see `S`. To be added later as a separate operator, with a mark on the node.
