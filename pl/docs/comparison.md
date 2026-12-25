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
proved, then `syl` is used twice (checked by hand). Its counterpart `scripts/hyp.prf` (checked by pl-v15 and
faith) proves `a1i` as a sealed clause schema `A1I`, but not `syl`: chaining rules under open hypotheses is not
derivable equationally, so `syl` is proved for hypotheses given as axioms on constants, and written again for
`chain`.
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
- **No declared statements, no hypotheses, no opacity.** The conclusion is always computed again, and `|` only
  checks it. A "theorem with hypotheses" written as a lambda has no statement: the names of bound variables
  exist only for the reader, and the kernel sees De Bruijn indices, whose conclusion is the index itself
  (`'* = '*`). So `^h ^k (h ; k)` is read as `[['* ; *]]`, the `;` is blocked (`'*` and `*` differ), and it
  concludes `[['* ; *]] = [['* ; *]]`; with `A1 (f a = g a)`, `A2 (g a = h a)`, `$(T A1 A2)` concludes
  `f a ; g a = g a ; h a`, not `f a = h a`.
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
| Statements, hypotheses, opacity | yes, yes, yes | yes, yes (λ), `thm` | no, no, no |
| Conciseness of proofs | low | good | good |
| Library | very large | translations | none |
| Integrated proof search | external tools | external tools | integrated prototypes, rechecked |

**What Proof Logic could borrow**:
- From Metamath, declared statements, hypotheses and sealing. This would fix both the cost of checking again and
  the lack of a statement.
- From Dedukti, the idea that the allowed computation must be justified separately. For Proof Logic, this would
  mean mechanizing the consistency argument, or giving a sufficient syntactic condition on scripts. It is its
  weakest point.
