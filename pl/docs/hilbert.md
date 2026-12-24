# hilbert.py — user guide (prototype)

*French version: [hilbert_fr.md](hilbert_fr.md). See also [backward_chaining.md](backward_chaining.md),
[forward_chaining.md](forward_chaining.md) and [prove.md](prove.md).*

`python/hilbert.py` searches for a proof **in the style of a Hilbert system**. The facts are formulas
`A`, meaning `A = [*]`. Modus ponens is a primitive rule. The axioms of the script are the schemas.

It is made for scripts written for the kernel, such as `ltn.prf` and `prop-v10.prf`, where modus
ponens is the axiom `MP (imp [*] = [*])`. The chaining programs cannot use this axiom: for them it is
the useless fact `imp [*]`, so they ignore it (see [prove.md](prove.md)).

The proofs use only the axioms of the script, in the patterns of these scripts: `L1` to `L4` of
`ltn.prf`. Every proof is checked again by `faith.py` and, with `--pl`, by the C implementation.

This is a prototype. `prove.py` tries it first when the goal is `l = [*]` and the script has a modus
ponens written for the kernel, with `--max 1000` ([prove.md](prove.md)).

## 1. How the axioms are read

| Axiom | Read as | Proof of a use |
|---|---|---|
| `^x… (F = [*])`, `F` a formula without a lambda term (`Lob`, `T`, `AK`, `AS`) | schema | `$(Name t…)` |
| `S [*] = [*]` where `S` is the implication (`MP (imp [*] = [*])`) | modus ponens: from `A` and `S A B`, conclude `B` | `$(MP B ; (S HA B ; HAB))` |
| `S [*] = [*]` where `S` is not the implication (`A1 (nec [*] = [*])` of `lob.prf`) | unary rule: from `A`, conclude `S A` | `$(S HA ; A1)` |
| `^x… (p1 (… (pk C)) = [*])`, `p1 … pk` bound variables (`Nec ^A (A (nec A) = [*])` of `ltn.prf`) | rule: from `p1 … pk`, conclude `C` | `$(Hk Rk ; … $(H1 R1 ; Nec t…))` |

Here `HA`, `HAB`, `H1`, … are the proofs of the premises.

The implication `S` is a symbol used with two arguments in another axiom. Use `--imp S` to choose it
yourself.

Any other axiom is listed as `axiom ignored (reason): name` and is not used. This covers equations
`l = r` with `r` other than `[*]` (the Löb sentence `LS` of `lob.prf`), guarded clauses, value clauses
and lambda terms.

A Horn clause `P (C) = [*]` is read as a schema: the formula `P (C)`, not the rule "from `P`, conclude
`C`". For such scripts, use `backward_chaining.py` or `forward_chaining.py`.

## 2. Command syntax

```
python3 hilbert.py FILE.prf "goal" [--term-depth N] [--max N] [--imp S] [--pl PATH] [--write OUT.prf] [--trace]
```

Run it from `python/`. Example:

```
python3 hilbert.py ../scripts/axioms_ltn.prf "f" --pl ../src/pl-v15
```

The goal is a formula `A`, for `A = [*]`. A variable `?x` in the goal asks for a value: the first one
found is printed as `answer: x = …`.

| Option | Effect |
|---|---|
| `--term-depth N` | discards the facts deeper than `N`. Default: the greatest depth of the goal and of the axioms. Depth of a symbol or a variable: 1; of `f a1 … an`: 1 + the greatest depth of the `ai`. |
| `--max N` | stops after `N` facts (default 5000). |
| `--imp S` | the symbol `S` is the implication of modus ponens. |
| `--pl PATH` | also checks the proof with the C implementation. |
| `--write OUT.prf` | writes the input script followed by the goal and its proof (read again by pl with `--pl`). |
| `--library LIB.prf`, `--lemma NAME`, `--generalize C1,…` | Read a lemma library after the script; record the proof found as a lemma ([library.md](library.md)). |
| `--trace` | prints the facts as they are found. |

Exit code: 0 proof found and checked, 1 no proof found, 2 wrong option, file or goal, 3 a check
failed.

## 3. The search

The search is a **forward saturation**, done in passes. It starts from the schemas. In each pass,
modus ponens and the rules are applied, by unification, with at least one premise found in the
previous pass (semi-naive evaluation).

A fact is kept up to renaming of its variables. It may be a variable formula `x`: then every formula
is a theorem (Löb and `T` in `ltn.prf`), and this fact unifies with every goal.

The search stops:

- at the first fact that unifies with the goal;
- at `--max N` facts;
- or when a pass gives no new fact.

"no proof found" is never definitive: an axiom may have been ignored, or a fact discarded by
`--term-depth`. The message gives these numbers.

The proof is built at the end only, top down, from the premises recorded with each fact.

Each pass tries every pair of facts (indexed by the head symbol). The cost grows with the square of
the number of facts: about 1.5 s for 500 facts, 20 s for 2000.

## 4. Examples

Löb and `T` together prove anything (`scripts/axioms_ltn.prf`):

```
$ python3 hilbert.py ../scripts/axioms_ltn.prf "f" --pl ../src/pl-v15
schema Lob: imp (nec (imp (nec x0) x0)) (nec x0)
schema T: imp (nec x0) x0
modus ponens MP: from A and imp A B, conclude B (proof $(MP B ; (imp HA B ; HAB)))
rule Nec: from x0, conclude nec x0
proof (6 steps, 3 passes, 6 facts): $(MP f ; (imp $(MP (nec f) ; (imp $($(T f) (nec (imp (nec f) f)) ; Nec (imp (nec f) f)) (nec f) ; $(Lob f))) f ; $(T f)))
faith check: ok
pl-v15 check: ok
```

This is the proof of `ltn.prf`: `Nec` applied to `T`, then modus ponens with `Lob` (`nec f`), then
modus ponens with `T` (`f`). It takes 0.04 s. The other programs find no proof of this goal; `prove.py` tries `hilbert.py` first.

Other examples:

| Script and goal | Result |
|---|---|
| `axioms_ltn.prf` `"nec ?x"` | `x = imp (nec [*]) [*]`, 2 steps |
| `axioms_prop-v10.prf` `"imp p p"` | `AK`, `AS`, modus ponens twice, 5 steps |
| `axioms_mpn.prf` `"Q"` | `$(MP Q ; (imp A2 Q ; A1))` |
| `axioms_lob.prf` `"C" --max 300` | no proof: the Löb sentence `LS` is an equation and is ignored |

## 5. Limits

- Equations are not used (Löb's theorem in `lob.prf` needs `LS`).
- Horn clauses are read as formulas, not as rules.
- Guarded clauses (D⁺ᵀ, `safe_logic.prf`) are ignored.
- The cost is quadratic in the number of facts.

## 6. Tests

11 cases in `tests/run_tests.sh` (lines `ok   hilbert …`), expected outputs in `tests/expected/hilbert/`.
