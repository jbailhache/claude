# Proof Logic, Metamath and Dedukti: strengths and weaknesses

French version: [comparison_fr.md](comparison_fr.md).

The three systems have a small kernel and leave the object logic to the user. They differ in what the kernel can
do: **Metamath** substitutes, **Dedukti** types and rewrites, **Proof Logic** computes equalities.

The same theorem, `p → p` in the Hilbert system (axioms K and S, modus ponens), is written in the three languages:
- `scripts/id.prf` (Proof Logic, checked by pl-v15 and faith);
- `scripts/id.mm` (Metamath, checked by hand);
- `scripts/id.dk` (Dedukti, not checked by dkcheck);
- `scripts/id_shallow.dk` (Dedukti, implication by rewriting, not checked).

`scripts/hyp.mm` shows Metamath hypotheses (`$e` in a `${ $}` block): the rules `a1i` and `syl` are
proved, then `syl` is used twice (checked by hand). It has two counterparts in Proof Logic, both checked by
pl-v15 and faith:
- `scripts/hyp.prf` writes a rule as a clause, like modus ponens (`thm H (thm C) = [*]`). `a1i` is proved as a
  sealed clause schema `A1I`, because K discharges its hypothesis. `syl` cannot be proved as a clause: chaining
  rules under open hypotheses needs a case analysis on `thm x`, which equational logic does not derive. So `syl`
  is proved for hypotheses given as axioms on constants, and written again for `chain`.
- `scripts/hyp_schema.prf` (by the author) writes `syl` as a **schema of proof**, a lambda over the proofs of its
  hypotheses and over its formulas, `& schemaSYL ^H1 ^H2 ^p ^q ^r (…)`, and instantiates it with `@`:
  `@(schemaSYL Hyp1 Hyp2 P Q R)`. `@` reduces the proof before its conclusion is computed, so each instance is
  checked with the actual hypotheses. The proof of `syl` is written once and reused: `chain` is
  `@(schemaSYL ImpPR Hyp3 P R S)`, with `ImpPR` the first instance. Wrong hypotheses give a blocked term, not a
  false theorem. With `$` instead of `@`, the instance is blocked too, because the conclusion of the abstraction
  was computed once, on De Bruijn indices.
Schemas, `wff` typing and guards are compared in [wff_vs_guards.md](wff_vs_guards.md).

## Metamath

**Strengths**
- **The simplest kernel**: syntactic substitution, a stack and the comparison of symbol strings. There are dozens
  of independent verifiers, in many languages, and a few hundred lines are enough. Trust is very high.
- **No built-in logic**: ZFC, intuitionistic logic, modal logics, NF… are all plain files of axioms.
- **Declared statements, `$e` hypotheses, full opacity**: each theorem is checked once, then used as a schema.
  Checking is very fast (`set.mm` is checked in a few seconds).
- **A very large library** (`set.mm`, tens of thousands of theorems), readable step by step.

**Weaknesses**
- **No computation**: every step is written, even `2 + 2 = 4`. Proofs are long, and the syntax proofs
  (`wph wph wi`) make them longer.
- **No native binders**: bound variables are handled by `$d` conditions, which the author must place correctly.
- **Soundness depends on the file**: the grammar must be unambiguous, and the `$d` of the axioms right.
- The language is not meant for writing proofs by hand: it needs tools such as mmj2.

## Dedukti

**Strengths**
- **A logical framework (λΠ modulo rewriting)**: binders are those of the metalanguage (HOAS), and instantiation
  is application. HOL, the calculus of constructions, Matita… can be encoded in it.
- **Computation in checking**: rewrite rules make computation part of conversion. Implication can even become the
  type of functions (`p => x => x` in `id_shallow.dk`).
- **Interoperability**: it is a common target language for several proof assistants (the Logipedia project).
- **Typing** rules out ill-formed terms without syntax proofs, and the choice between `def` and `thm` gives
  transparency or opacity.

**Weaknesses**
- **Soundness depends on the rewrite rules**: confluence, termination and subject reduction are not guaranteed by
  the checker. They need external tools or a proof on paper.
- **A bigger kernel** (dependent types, matching, conversion) than Metamath's or Proof Logic's.
- **A target language rather than an input language**: one writes in Lambdapi instead, or exports from another
  assistant. Dedukti's own library is thin; the large libraries are translations.

## Proof Logic

**Strengths**
- **A tiny kernel and a single judgment**, the equality `left = right`. The core is 203 lines of C, and faith 72
  lines of Python. There are two independent implementations (pl and faith), which have always agreed in the tests.
- **Built-in computation** (β, η, `$`) **and generalized transitivity**: a reasoning step is an instance of an axiom
  glued to the others. Proofs are compact (5 definitions for `p → p`, against 25 labels in Metamath).
- **Untyped, with lambdas**: as in Dedukti, quantifiers are written in HOAS (`all (^x (p x))`), and comprehension
  `set f` is direct. The search can now use it too (`--higher-order`).
- **A free choice of logic**: propositional, sequents, Peano, sets, simple types, all written as clauses.
- **Derived rules as functions**, in the style of LCF: a schema of proof with hypotheses, instantiated with `@`,
  produces a proof that the kernel checks. Whatever the arguments, the result is a theorem of the axioms passed,
  or a blocked term (`hyp_schema.prf`).
- **A proof search toolset outside the kernel**: backward and forward chaining, rewriting, completion, congruence
  closure, simp, higher order, `prove.py`. Every proof found is checked again by faith and pl. Metamath and Dedukti
  have external tools, but no comparable integrated set.

**Weaknesses**
- **Consistency is not guaranteed by the syntax.** The untyped λ-calculus allows `Y` and Curry's paradox
  (`contrad*.prf`). Safety rests on the discipline of the D⁺ᵀ guards and on a Scott D∞ model checked by hand, not
  mechanized. In Metamath, safety rests on the axioms; in Dedukti, on typing and the rules.
- **Checking may not terminate**, and its result depends on stopping heuristics (`-f`, `-p`, loop detection).
  `contrad_sans_barres.prf` concludes by default but does not terminate with `-f`. Neither Metamath nor Dedukti has
  this defect (for Dedukti, provided the rules terminate).
- **Hypotheses without statements.** Rules with hypotheses can be written as schemas of proof used with `@`,
  but they differ from Metamath's `$e` in three ways:
  - The schema has no statement of its own: what it proves is known only for an instance. Its conclusion is
    computed on De Bruijn indices, and the names of bound variables exist only for the reader, so
    `^h ^k (h ; k)` is read as `[['* ; *]]`, the `;` is blocked, and it concludes `[['* ; *]] = [['* ; *]]`.
  - Each instance checks the whole expanded proof again, nested schemas included, whereas Metamath checks `syl`
    once.
  - A misuse is silent: it gives a blocked term, not an error, unless an assertion states the expected result.

  Opacity exists for a proof without hypotheses: `|| S P` checks P and then reads as the axiom S. A checked
  instance can be sealed (`& ImpPR (|| ([*] = thm (imp P R)) @(schemaSYL Hyp1 Hyp2 P Q R)).`), but a schema with
  hypotheses cannot. Also, `^x N`, where N is an already defined name that contains the symbol x, abstracts x
  inside N, axioms included, which turns an axiom about x into a schema (pl and faith, see [red.md](red.md)):
  `hyp_schema.prf` avoids it by using distinct symbols for the variables and for the values.
- **The implicit orientation of `;`**: the four matching cases are convenient, but the direction of an equality is
  not visible when reading (the assertion of `id.prf` is `[*] = thm (imp p p)`).
- **No library**, a single family of implementations, and extensions of pl-v12 not described in the report
  (unknowns `_`, coroutines…).

## Summary

| Criterion | Metamath | Dedukti | Proof Logic |
|---|---|---|---|
| Size and simplicity of the kernel | ★★★ | ★ | ★★★ |
| Consistency guarantee | rests on the axioms | rests on typing and the rules (to check separately) | rests on the guards and a model checked by hand |
| Termination of checking | always | if the rules terminate | not guaranteed, heuristics |
| Computation | none | rewriting | β/η and transitivity |
| Binders | `$d` | typed HOAS | untyped HOAS |
| Statements, hypotheses, opacity | yes, yes, yes | yes, yes (λ), `thm` | by assertion (`\| S P`), schemas of proof with `@` (no statement, checked at each use), sealing `\|\| S P` (without hypotheses) |
| Conciseness of proofs | low | good | good |
| Library | very large | translations | none |
| Integrated proof search | external tools | external tools | integrated prototypes, rechecked |

**What Proof Logic could borrow**:
- From Metamath, declared statements for rules with hypotheses: a statement made of hypotheses and a conclusion,
  checked once for the schema, then used at each instance without checking the proof again. Sealing already
  exists for proofs without hypotheses (`|| S P`), and schemas of proof with `@` already allow rules to be
  reused. What is missing is a statement for a schema, and checking it only once.
- From Dedukti, the idea that the allowed computation must be justified separately. For Proof Logic, this would
  mean mechanizing the consistency argument, or giving a sufficient syntactic condition on scripts. It is its
  weakest point.
