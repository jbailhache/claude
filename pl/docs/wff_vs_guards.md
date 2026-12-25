# Schemas: Metamath's `wff` typing and Proof Logic's guards

French version: [wff_vs_guards_fr.md](wff_vs_guards_fr.md). See also [comparison.md](comparison.md).

## 1. Schemas and hypotheses in Metamath

In Metamath, `ph`, `ps`, `ch` are **metavariables**: they stand for any formula, and the only mechanism is
substitution. So every statement is a schema:
- `ax-1` is an axiom schema;
- `ax-mp` is an admitted rule schema (an `$a` with `$e`);
- `a1i` and `syl` (`scripts/hyp.mm`) are proved rule schemas (a `$p` with `$e`);
- `id` (`scripts/id.mm`) is a theorem schema.

`$f` ("floating" hypothesis: `wph $f wff ph $.`, `ph` is a formula) and `$e` ("essential" hypothesis:
`a1i.1 $e |- ph $.`) are both hypotheses. The mandatory hypotheses of a statement are the `$f` of its
variables, then its `$e`, in the order of the file. The same substitution is applied to the hypotheses and
to the conclusion.

In Proof Logic, a schema is an abstraction (`& AK ^a ^b (thm (imp a (imp b a)) = [*])`), instantiated by
application and β (`$(AK p q)`); `^a ^b (|| S P)` is a proved schema.

## 2. What is at stake

In both systems, **instantiating a schema is always correct**. The difference is in what the axiom states:
- `ax-1` states "for all **formulas** A and B";
- `AK` without guards states "for all **λ-terms** a and b", fixed points such as `c ≡ imp c bot` included.

With K, S and MP without guards, this stronger statement is enough for Curry's paradox (`c → c`,
contraction, modus ponens: `bot`). The risk is not that a schema is applied wrongly, but that an axiom about
all terms makes the theory inconsistent. `scripts/id.prf` (K, S and MP without guards, to match Metamath and
Dedukti) is such a case.

The guards of D⁺ᵀ are the counterpart of the `wff` typing:

| | Metamath | Proof Logic (D⁺ᵀ) |
|---|---|---|
| Domain of a variable | `wph $f wff ph $.` | premise `prop a` |
| Formation of a formula | `wi $a wff ( ph -> ps ) $.` | `PIMP`: `prop a`, `prop b` ⇒ `prop (imp a b)` |
| Cost in proofs | syntax proofs `wph wph wi` | guard proofs (`P1`, `PIMP` in `deriv32.prf`) |

**Metamath enforces the typing; Proof Logic leaves it to the script.** Metamath's typing only guarantees that
instances are well-formed formulas: the axioms may be inconsistent, and the grammar must be unambiguous and
the `$d` right.

## 3. Advantages of the `wff` typing

1. **It is enforced.** The verifier requires a proof of `wff X` for each variable, at each use of each
   statement. A guard must be written in each clause, and a missing one goes unnoticed.
2. **It is decidable, hence automatic.** Whether a string is a `wff` is a matter of parsing. With an
   unambiguous grammar, the syntax proof is determined by the formula: tools (mmj2, the compressed notation)
   produce it. In Proof Logic, `prop t = [*]` is a question of provability in the untyped λ-calculus (`t` may
   be a redex, or have no normal form), not decidable in general.
3. **Syntax is separated from logic.** `wff X` and `|- X` are two separate judgments; syntax axioms do not mix
   with logical axioms, and tools can check the grammar separately. In Proof Logic, `prop` is a predicate like
   `thm`: a single clause concluding `prop` of a fixed point would ruin the protection.
4. **Safety is visible directly.** An instance is a finite string built by the grammar: no `wff` satisfies
   `c ≡ ( c -> bot )`. In Proof Logic, that `prop c` is not provable needs an outside argument (the D∞ model),
   because the kernel computes.
5. **It also applies to theorems.** Every `$p` inherits the typing of its variables; in Proof Logic, a
   derived theorem must repeat the guards in its statement.

## 4. What guards allow in addition

1. **Semantic well-formedness**, not only grammatical: `pset` in `axioms_sets_quant.prf` only admits some sets
   by comprehension and excludes Russell's set. In Metamath this would be a logical hypothesis, not a type.
2. **Several guards, combined freely** (`prop`, `term`, `pset`…). Metamath also has several typecodes (`wff`,
   `class`, `setvar` in `set.mm`), fixed by the grammar.
3. **No cost where they are not needed**: the cut-free sequent calculi do without them.
4. **Higher order**: a guard can apply to a term containing lambdas; the `wff` typing excludes functions as
   values.

## 5. Summary

| | `wff` typing (Metamath) | Guards (Proof Logic) |
|---|---|---|
| Can be forgotten | no, enforced | yes |
| Well-formedness decidable | yes (parsing) | not in general (provability) |
| Syntax proofs | produced by tools | to be searched or written |
| Syntax and logic separated | yes (`wff` and `|-`) | no (`prop` is a predicate like `thm`) |
| Safety | obvious (finite strings) | outside argument (model) |
| Expressiveness | context-free grammar | any predicate (`pset`, higher order) |

Metamath's schemas are secured by the `wff` typing from the start; Proof Logic's are secured only if the
script guards them, and nothing checks that it does.

## 6. What Proof Logic could take over

Restricting guards to a controlled form would bring back most of advantages 1 to 3:
- every clause variable is guarded (checkable syntactically);
- guards are defined only by clauses on constructors, like `PIMP`.

With these constraints, `prop t` would be provable exactly when the normal form of `t` is built by these
clauses. This is a **conjecture**: the conservativity meta-theorem remains to be proved. It would then be as
decidable as parsing, and guard proofs could be produced automatically. Semantic guards such as `pset` could
still be written, knowing they fall outside the certified class.
