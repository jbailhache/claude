# Résumé TYPES 2027 — logique démonstrative

2 décembre 2026 · Jacques Bailhache

## Plan (une page)

**Thèse.** Dans la logique démonstrative, vérifier une démonstration, c'est la réduire : une seule opération (la réduction βη) calcule la conclusion, sans vérificateur de types séparé. Cela fusionne terme et démonstration, abstraction et quantification universelle, application de termes et d'égalités, transitivité et symétrie.

**Contributions annoncées**

1. Le mécanisme de base : 8 formes syntaxiques, `left`/`right` définies par 7 équations plus `red`.
2. Une instance : la logique propositionnelle classique comme jeu de clauses, avec la dérivation de p→p (32 définitions).
3. Un lemme de normalisation avec borne sur le nombre de pas de réduction, pour un fragment explicite, vérifié mécaniquement (472 définitions, 0 violation).
4. Une mesure de la simplicité : noyau de 203 lignes en C (implémentation de l'auteur) et de 72 lignes pour une réimplémentation en Python, comparé aux ordres de grandeur de la littérature, et surcoût des preuves (facteur 6 sur p→p).
5. Une comparaison avec la logique combinatoire illative de Curry, et un test du paradoxe de Curry.

**Structure du résumé (2 pages, en anglais)**

1. Idée : vérifier, c'est réduire.
2. Le système.
3. Un exemple : p→p.
4. Résultats : lemme et borne.
5. Simplicité et coût.
6. Travaux apparentés et limites.

**À faire avant le 19 février 2027**

- [ ] Vérifier sur l'appel à contributions de TYPES 2027 le format et la limite de pages.
- [ ] Noyau C mesuré (203 lignes) ; mesurer éventuellement le fichier entier (`tokei` ou `cloc`).
- [ ] Décider comment présenter la correction et la complétude (aujourd'hui : conjecture).
- [ ] Relire l'anglais.
- [ ] Reporté à l'article d'atelier : exemple du premier ordre, preuves mécanisées.

## Résumé (anglais, brouillon)

**Proof Logic: checking a proof is reducing it**

**1. Idea.** In most proof systems, checking a proof means running a separate machine: a type checker, a derivation checker, a side-condition engine. We present a small formalism, *Proof Logic*, where this separate machine does not exist. The terms are those of the untyped λ-calculus with De Bruijn indices, and every term is a proof whose conclusion is an equality (a pair of terms). The conclusion is computed by βη-reduction and by two projections, `left` and `right`. To check a proof is to compute its conclusion and compare it with the statement one expected.

**2. The system.** The syntax has eight forms: symbols, the index `*` and its successor `'`, abstraction `[x]`, application, a reduction operator `$x`, the axiom constructor `a = b` (an expression whose conclusion is the pair (a, b)), and the composition `x ; y`. Seven equations define `left` and `right`; the only other ingredient is βη-reduction. Composition `;` is a generalised transitivity: it tries four ways of matching the conclusions of `x` and `y` (in a fixed priority), and if none applies, it returns the trivial expression `x ; y`, so a failed step never produces a false conclusion. Composing with a term that is its own reflexivity gives symmetry. Applying an expression to a term acts on both sides of its conclusion, which merges congruence and instantiation in one operation. Abstraction `^x` is both the λ of terms and the “for all” of statements. A logic is not built into the system: it is a set of axioms and clauses written in the system itself. Classical propositional logic (implication, absurdity, a predicate `prop` guarding well-formedness, modus ponens, the Hilbert axioms K and S, and the classical axiom) is our running example. It is only an instance, and other logics, including quantified ones, are meant to be added the same way.

**3. Example.** The derivation of p → p takes 32 definitions in our notation, against 5 steps in Hilbert style: 27 lines carry the logic (one line per instance of a clause plus two per guard) and 5 lines establish that the formulas are well formed through `prop`. Every definition is an expression whose conclusion is computed and printed; the user reads the last one.

**4. Results.** For a fragment of expressions defined relative to a given axiom set, we prove that (i) the conclusion is defined and its two components are in a class of terms closed under the reduction used, (ii) each `$` reduces its argument in at most as many β-steps as the argument has arguments, along a single reduction path without repetition, and (iii) on these terms, convertibility is syntactic equality. The proof is a direct normalisation argument on the head spine, with no typing relation. We checked it mechanically on 472 definitions, 926 `$` nodes and 370 `;` nodes (no violation; negative controls are rejected). In particular, reduction needs no fuel and never loops on this fragment. We have no proof yet for the whole language; soundness and completeness with respect to equational and Horn theories are conjectures, and consistency rests on a model construction (D∞) that we have not formalised.

**5. Simplicity and cost.** The basic mechanism takes 203 lines in the author's C implementation (without comments or blank lines, extensions removed; the reduced version gives the same output as the original on the p → p derivation). In a Python reimplementation, the kernel (reduction, conclusion, `;`, `$`) has 72 lines; the whole file with parser and printer has 125. For orientation, the literature reports a Metamath verifier in Python with 308 lines, an LF checker in C with 803 lines (278 for the kernel), the Kontroli kernel with 663 lines and the Dedukti kernel with 3470 (counting rules differ, so these are orders of magnitude only). The price is on the proof side: proofs are several times longer than in a Hilbert system (factor 6 on p → p), because each formula is repeated and well-formedness is established by guards. The complexity of the logic moves from the kernel to the guards and to the metatheory, and the system never rejects an ill-formed proof: one must inspect the final conclusion.

**6. Related work and limits.** The closest relatives are Curry's illative combinatory logics, where a constant Ξ plays the role of implication and the first systems are inconsistent (Curry's paradox); consistent versions add conditions of the form “X is a proposition” (Bunder–Dekkers, Barendregt–Bunder–Dekkers; Czajka). Our `prop` guards play this role. We tested the usual paradoxical term, `Υ = Υ → p1`, and found no derivation of a conclusion asserting `prop Υ`, but this is a failed attack, not a proof of impossibility. Other relatives are the logical frameworks LF and the λΠ-calculus modulo (Dedukti), which are typed and rely on a type checker, and Metamath, which uses substitution only. Our claim is not that the system proves more, but that it needs fewer notions: term and proof, abstraction and quantifier, application of terms and of equalities, transitivity and symmetry are single notions. Despite its name, Proof Logic is unrelated to Artemov's logic of proofs, which internalises proof terms as explicit modalities inside a logic; here the proofs are the terms themselves and their conclusion is computed by reduction. A first-order instance, a proof of soundness and completeness, and a mechanised version are future work.
