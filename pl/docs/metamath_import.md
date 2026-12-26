# Importing the propositional calculus of set.mm

`python/metamath_import.py` reads a Metamath database and writes its propositional calculus as a Proof
Logic script, which pl and faith then check. With `set.mm`, this gives a library of about 1500 theorems,
none of them written by hand.

```
cd python
python3 metamath_import.py FILE.mm [-o OUT.prf] [--max N] [--upto LABEL] [--no-seal]
python3 metamath_import.py FILE.mm --split DIR [--part-size N] [--max N] [--upto LABEL] [--no-seal]
```

- **Where the reading stops.** The database is read up to its first variable that is not a `wff`. In
  `set.mm`, that is the first `setvar`, where the predicate calculus begins.
- **Output.** Without `-o` or `--split`, the script goes to the standard output.
- **`--max N` and `--upto LABEL`** stop after the N-th theorem, or after the theorem LABEL.
- **`--no-seal`** writes each theorem as `| S P` instead of `|| S P`, so its proof is checked again at
  each use.
- **`--split DIR`** writes the script in parts `DIR/part01.prf`, … of at most N theorems each (50 by
  default; see section 4).

Exit codes:
- 0: the script was written;
- 1: the file was not found;
- 2: a statement cannot be read, a proof is wrong, or an option is wrong.

`set.mm` is not in the repository, because it is 52 MB. It can be fetched from
<https://github.com/metamath/set.mm> (public domain):

```bash
curl -O https://raw.githubusercontent.com/metamath/set.mm/develop/set.mm
```

```bash
python3 metamath_import.py set.mm --split setmm_prop
```

## 1. Checking as Metamath does

Before translating, the program checks each proof as a Metamath verifier does:
- the database is read with its scopes `${ $}`;
- the mandatory hypotheses of each assertion are its active `$e`, plus the `$f` of the variables that
  occur in the statement or in those `$e`, in database order;
- compressed proofs are decompressed, and each step is applied to the stack;
- each substitution is checked, and each essential hypothesis must match.

A wrong proof is refused (code 2), for instance:

```
error: mp3: hypothesis of ax-mp does not match
```

The formulas are parsed with the syntax axioms of the database (`wi $a wff ( ph -> ps ) $.`). They become
terms: a syntax axiom applied to its arguments, in the order of its variables, so `( ph -> ps )` is
`wi ph ps`, and `-. ph` is `wn ph`.

## 2. The translation

- **`|- F` is `thm F = [*]`**, as in `hyp.prf`.
- **An axiom over the variables ph, ps, …** is a schema:
  ```
  & ax_1 ^ph ^ps (thm (wi ph (wi ps ph)) = [*]).
  ```
  The definitions `df-bi`, `df-an`, … are axioms of the same form.
- **`ax-mp`**, the only axiom with hypotheses, is the clause of `hyp.prf`:
  ```
  & ax_mp ^ph ^ps (thm (wi ph ps) (thm ph (thm ps)) = [*]).
  ```
  One step of modus ponens from proofs `P_A` of `thm A` and `P_AB` of `thm (wi A B)` is
  ```
  ($(ax_mp A B) ; $(P_AB (thm A (thm B))) ; $(P_A (thm B)))
  ```
  which proves `[*] = thm B`.
- **A theorem with hypotheses e1 … en and conclusion C** is written in deduction form:
  `thm (wi e1 (… (wi en C))) = [*]`.
  - A use of it is an instance followed by n steps of modus ponens, one per hypothesis.
  - Its own proof is the proof of Metamath, in which the hypotheses are discharged by the deduction
    theorem, with ax-1 and ax-2.
  - So a theorem with hypotheses (`syl`) is proved once and reused, which `hyp.prf`, written by hand,
    could not do. In the import of `scripts/hyp.mm`, `chain` uses `syl`.
- **Each theorem is a sealed assertion**, checked once and used afterwards as an axiom schema:
  ```
  & syl ^ph ^ps ^ch (|| (thm (wi (wi ph ps) (wi (wi ps ch) (wi ph ch))) = [*]) ((thm …) ; P)).
  ```
  The prefix `(thm F) ; P` sets the orientation, so that the conclusion is exactly `thm F = [*]`.
- **Subproofs used more than once** in a proof (the `Z` of compressed proofs) are defined once, before the
  theorem, as `& syl__3 (…).`. The abstraction `^ph` of the theorem captures their symbols `ph` (see
  `docs/red.md`).
- **Labels.** `-` and `.` become `_`, and a label that starts with a digit gets the prefix `mm_` (`3syl`
  becomes `mm_3syl`). The constructors keep the labels of their syntax axioms (`wi`, `wn`, `wb`, `wa`, …),
  because set.mm also has a theorem called `imp`.

### Discharging several hypotheses

With one hypothesis, the deduction theorem is applied as usual. Each step of modus ponens becomes three
steps and an instance of ax-2.

Applied one hypothesis after the other, this multiplies the size of the proof at each hypothesis.
`syl333anc` has 10 hypotheses, and its proof took 1 MB of text this way.

With n ≥ 2 hypotheses h1 … hn, all of them are discharged at once, with G(x) = h1 → (… → (hn → x)) and
three schemas:
- **K**: x → G(x), for a step that does not use the hypotheses;
- **S**: G(a → b) → (G(a) → G(b)), for a step of modus ponens;
- **P_i**: G(h_i), for a hypothesis.

Each step then costs a fixed number of steps.

The schemas are written as sealed theorems `dd_K3`, `dd_S3`, `dd_P3_1`, … when first needed. The schema of
rank n is proved from the one of rank n − 1, by a proof tree of constant size whose hypotheses (3 at
most) are discharged one after the other. The largest proof (`syl333anc`) now takes 49 KB.

### Statements that occur twice

`set.mm` has many theorems with the statement of an earlier one:
- the same statement, such as `idALT`, a second proof of `id`;
- the same statement once the hypotheses are discharged: `id` is `idi` (⊢ ph from the hypothesis ph),
  and `a1i` is `ax-1`.

In pl, two equal nodes are the same node. A second definition `& a1i ^ph ^ps (…)` would therefore rename
the node of `ax_1`, and `ax_1` would become unknown (the alias defect noted in CLAUDE.md).

So such a theorem defines nothing. Its proof is checked by an assertion `| (thm F = [*]) (…)` preceded by
`# a1i: same statement as ax_1`, and its later uses go to the first name. The order of the variables
counts: two statements are the same when they are equal with their variables numbered in the order of the
lambdas.

### Order

The axioms come first in the script. The deduction theorem needs ax-1 and ax-2, but set.mm proves `idi` and
`a1ii` before stating ax-mp.

## 3. Results on set.mm

The propositional part of set.mm (up to `vx.wal`, the first setvar) contains:
- 11 syntax axioms;
- 13 axioms: ax-mp, ax-1 to ax-3, and 9 definitions;
- 1545 theorems, 100 of them with the statement of an earlier one.

The import takes 3 s and gives 8.2 MB of Proof Logic in 31 parts of 50 theorems. Each part is checked by
faith and by pl-v15, and all assertions are true: code 0 for all 31 parts.
- faith takes at most 2 s per part, and 18 s for the whole import as a single file (6.3 MB).
- pl-v15 takes from 4 s to 218 s per part, 19 minutes in all (section 4).

The axioms are those of set.mm, so the consistency of the result rests on theirs: the classical
propositional calculus, which has a two-valued model.

## 4. Why the script is split

pl-v15 keeps every node it builds, in a table limited to 100000 nodes (`MAXPROOFS`), and finds a node by a
linear search (the patches `src/hash_*.patch`, not applied, would replace it with a hash table). Read as a
single file, the import stops after about 340 of the 1545 theorems with `Memory overflow` (after 150 s).

The parts get around this limit without touching `src/`. Each part holds:
1. the axioms;
2. the statements of the theorems of the parts before, as axioms;
3. its own theorems, with their proofs.

This is sound for the same reason as sealing: each statement used as an axiom is proved in its own part,
and every part is checked.

faith has no such limit: it checks the import as a single file (`-o`) in 18 s.

## 5. Tests

`tests/run_tests.sh` runs 11 cases (lines `ok   metamath_import …`):
- `scripts/id.mm` and `scripts/hyp.mm`, the latter also with `--no-seal`;
- `tests/scripts/setmm_syl.mm`, the beginning of set.mm up to `syl` with its comments removed, also with
  `--max`, `--upto` and `--split`;
- `tests/scripts/mm_hyp3.mm`: a theorem with three hypotheses, a proof in normal (uncompressed) format,
  and a stop at a setvar;
- `tests/scripts/mm_bad.mm`: a wrong proof;
- a missing file and an unknown option.

Each case compares the output and the scripts written with `tests/expected/metamath_import/`. Each script
is also checked by faith (code 0), and with pl-v15 also by pl.

## 6. Limits

- **Only the propositional calculus.** Variables of other types (`setvar`, `class`), the distinct variable
  conditions `$d` and file inclusion `$[ $]` are not handled.
- **Statements in deduction form.** A theorem with hypotheses is a closed implication, not a rule. In
  classical propositional logic this proves the same theorems, and it is how it is reused.
- **Definitions are axioms.** `df-bi` and the others are taken as axioms, as set.mm does. Their
  conservativity is checked by Metamath tools, not here.
- **Size of pl.** pl needs the split into parts; faith does not.
