# Exporting Proof Logic proofs to Dedukti

`python/dedukti_export.py` translates a Proof Logic script into a Dedukti file. Dedukti then checks
every proof of the script with its own kernel. pl and faith are no longer the only checkers.

```
cd python
python3 dedukti_export.py FILE.prf [-o OUT.dk] [--check DK] [--fuel N]
```

- Without `-o`, the Dedukti file goes to the standard output.
- With `-o OUT.dk`, the program writes the file and lists the axioms used.
- `--check DK` also runs `DK check OUT.dk`, where `DK` is the `dk` program of Dedukti. It needs `-o`.
- `--fuel N` sets the most reduction steps allowed for one conclusion (default 20000).

Exit codes:
- 0: the file was written (and Dedukti accepted it, with `--check`);
- 1: the file was not found, or Dedukti refused the file;
- 2: a statement cannot be exported, or an option is wrong.

## 1. What is checked

The script is read as faith reads it, and its conclusions are computed by faith. The Dedukti file has
four parts.

1. **A theory of the kernel**, the same for every script.
   - `tm` is the type of terms. `app` and `lam` are application and abstraction; `lam` takes a Dedukti
     function, so binders and substitution are those of Dedukti (HOAS).
   - `equ`, `semi`, `dol` and `red` are the proof operators `=`, `;`, `$` and `@`, seen as terms. They
     occur in a conclusion when a `;` is blocked (`x;y = x;y`).
   - `eq L R` is the type of the proofs of `L = R`.
   - The rules are equational logic with βη:
     - `refl`, `sym`, `trans`;
     - one congruence per constructor (`capp`, `clam`, `cequ`, `csemi`, `cdol`, `cred`);
     - `beta : eq (app (lam f) a) (f a)`;
     - `eta : eq (lam (x => app a x)) a`.
2. **One constant per symbol** of the script.
3. **One axiom per axiom node** `a = b` used.
   - An axiom node with free De Bruijn indices is a schema over the terms they stand for.
   - `& AK ^p ^q (thm (imp p (imp q p)) = [*])` gives
     `ax1 : y1 : tm -> y2 : tm -> eq (app thm …) (lam (x => x))`.
4. **One theorem per definition and per expression.**
   - Its type is the conclusion computed by faith.
   - Its proof is the derivation of that conclusion in the theory:
     - a `$` becomes the sequence of its β and η steps, in the order faith uses;
     - a `;` becomes the matching case it uses (`sym` and `trans`, plus the reductions that make the
       two matched sides equal);
     - an abstraction becomes `clam`, an application `capp`.

The program checks that each derivation gives exactly the conclusion computed by faith. Dedukti then
checks the derivation itself. It is a second opinion on the kernel, independent of pl and faith.

What Dedukti does **not** check is the consistency of the axioms of the script. That question belongs
to the model (D∞ for the classical logic of the report). Every axiom used is listed, both in the output
and in the comments of the `.dk` file, so the trusted base can be read at a glance:

```
$ python3 dedukti_export.py ../scripts/id.prf -o id.dk --check dk
id.dk: 3 symbols, 3 axioms, 8 theorems
  axiom ax1: thm (imp '* (imp * '*)) = [*] (schema over 2 terms)
  axiom ax2: thm (imp (imp ''* (imp '* *)) (imp (imp ''* '*) (imp ''* *))) = [*] (schema over 3 terms)
  axiom ax3: thm (imp '* *) (thm '* (thm *)) = [*] (schema over 2 terms)
[SUCCESS] id.dk was successfully checked.
```

Names that Dedukti reserves, or that the theory uses, are renamed: `thm` becomes `pl_thm`, and a
symbol `x0` becomes `pl_x0`.

## 2. `@` and sealed assertions

**`@P`.**
- `@P` reduces the proof term P itself, and the reduction instantiates the axioms inside P. A plain
  export would turn each instance into a new axiom.
- Instead, each axiom node with free indices is first replaced by a marker applied to those indices.
  After the reduction, the marker carries the terms substituted for them, and the instance is exported
  as the axiom schema applied to these terms.
- So the axioms of `hyp_schema.prf` are only those written in the script (the 4 schemas and the 3
  hypotheses), and Dedukti checks each instance made by `@`.
- An extra closed argument on the marker stops an η step that the axiom node would not allow.

**Sealed assertions.**
- A true sealed assertion `|| S P` reads as the axiom `l = r`, but it is not exported as an axiom: it
  is proved by P.
  - When it is closed, it becomes a named theorem `lemmaN`, written once.
  - Under a lambda, P is used in place of the sealed node.
- An abstraction that rewrites the node also rewrites P. An instance made by `@` uses the instance of P.
- `tests/scripts/export_scelle.prf` covers these cases: its only axioms are `f x = g x` and `g x = h x`.

## 3. What is refused

The program refuses, with code 2:
- **Statements with operators that faith does not read.** The program names them, for instance
  `error: not read by faith (~): ~(MP A1 A2 a b c d)`. These include:
  - the pl-v12 extensions `/`, `\`, `?`, `~` and `` ` ``;
  - the pl-v15 evaluations at reading `!`, `%` and `+`;
  - the unknown `_`.

  Faith would read these statements differently from pl, so exporting them would check something else.
- **Conclusions without a normal form within the fuel.** The Curry paradox
  (`contrad_sans_barres.prf`) needs the loop detection of pl, which is not a derivation.
- **Statements that faith cannot read** (unbalanced parentheses).

Over the 102 scripts of `scripts/` and `tests/scripts/`:
- 80 are exported and accepted by Dedukti, among them `deriv32.prf`, `hyp.prf`, `hyp_schema.prf` and
  `paradoxes.prf`;
- 21 are refused for one of the reasons above;
- one (`contrad_sans_barres.prf`) runs into the fuel.

## 4. Installing Dedukti

Dedukti is written in OCaml. On Ubuntu 24.04, the packaged tools are enough:

```bash
sudo apt-get install -y ocaml ocaml-dune menhir libmenhir-ocaml-dev libcmdliner-ocaml-dev ocaml-findlib
```

```bash
git clone --depth 1 https://github.com/Deducteam/Dedukti.git
```

The current sources ask for dune 3.18, but the packaged dune 3.14 builds them once the request is
lowered:

```bash
cd Dedukti && sed -i 's/(lang dune 3.18)/(lang dune 3.14)/; /maintenance_intent/d' dune-project && rm -rf universo tests && dune build -p dedukti
```

The checker is then `_build/install/default/bin/dk`, used as `dk check FILE.dk`. With opam, `opam
install dedukti` gives the same program.

## 5. Tests

`tests/run_tests.sh` runs 15 cases (lines `ok   dedukti_export …`).
- Each case compares the output of the program with `tests/expected/dedukti_export/NAME.txt`.
- For `id`, `abstraction`, `assert_scelle` and `export_scelle`, it also compares the `.dk` file.
- If the variable `DK` gives the `dk` program, every file written is also checked by Dedukti:

```bash
DK=/path/to/dk sh tests/run_tests.sh pl-v15
```

## 6. Limits

- **The kernel described is faith's.** Faith follows pl-v15 on the operators it reads, but loop
  detection (`-f`, `-p`) and the unknowns of pl are not part of it.
- **Long proofs.** Each β step is written out with the terms on both sides. `deriv32.prf` gives a
  124 KB file and `hyp_schema.prf` 131 KB, checked by Dedukti in a fraction of a second.
- **No translation to other systems.** The `.dk` file uses its own theory, so tools that translate
  known Dedukti theories (Logipedia) do not apply to it.
