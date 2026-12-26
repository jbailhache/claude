# The operator `@` (RED) and abstraction `^v b` — user guide

French version: [red_fr.md](red_fr.md). See also [assertions.md](assertions.md) and [comparison.md](comparison.md).

`@` is one of the extensions of pl-v12 that the technical report does not describe. It is present, unchanged,
in pl-v12 to pl-v15, and faith.py reads it too.

## 1. Syntax and meaning

`@P` (or `@(P)`) is a proof. Its conclusion is the conclusion of the proof `P` **once `P` itself is reduced**
(βη, everywhere in the proof term, also inside `=`, `;` and `$`):

```
left(@P) = left(reduce(P))      right(@P) = right(reduce(P))
```

In pl: `case RED : return side(s, reduce(x->sp1));`. In faith: `concl(nf(P))`.

Compare with `$P`, which takes the conclusion of `P` as it is and reduces its two **sides**:

| Operator | What is reduced | Conclusion |
|---|---|---|
| `$P` | the two sides of the conclusion of `P` | `reduce(left(P)) = reduce(right(P))` |
| `@P` | the proof `P` | `left(reduce(P)) = right(reduce(P))` |

They differ when `P` is the application of an abstraction whose body uses `;`. The conclusion of an abstraction
`^x B` is computed once, with `x` as a De Bruijn index, and the `;` of `B` is decided at that moment. `$` only
reduces the result; `@` builds the instance first, so its `;` is decided with the actual arguments:

```
& T ^h ^k (h ; k).
& A1 (f a = g a).
& A2 (g a = h a).
$(T A1 A2).        # f a ; g a = g a ; h a    (the ; of T was blocked on the indices)
@(T A1 A2).        # f a = h a                (the instance A1 ; A2 is checked)
```

`@` is sound for the same reason as any proof: `reduce(P)` is itself a proof term, and its conclusion is computed
by the kernel in the ordinary way. `@P` proves nothing that one could not prove by writing `reduce(P)` by hand.

## 2. Abstraction `^v b`

pl reads `^v b` as `lambda(v, b)`, with `v` and `b` read first. In particular:
- **`v` is any expression**: a symbol (`^x`), a defined name (`^H1`, which abstracts the node of `H1`), or a term
  (`^(f a) (g (f a) = h (f a))`).
- **Every occurrence of `v` in `b` is replaced by the new index**, also inside the names defined before and used
  in `b`. The symbol `x` of `^x` is captured inside a definition that contains `x`. With `& A (f x = g x).`,
  `& G ^x A.` makes `G` the schema of axiom `^x (f x = g x)`: `$(G y)` proves `f y = g y`.
- **`^v (f v)` with `v` not in `f` is `f`** (η, at reading).

faith.py reads `^v b` in the same way. Before this change, it bound only the occurrences written in the text of
`b`, as in ordinary lexical scope, so pl and faith gave different conclusions in these cases. The test
`tests/scripts/abstraction.prf` checks the three points above.

Because of the capture, abstracting over a symbol that occurs in an axiom turns the axiom into a schema of axiom.
This is the usual condition of generalization: generalize only over a constant that occurs in no axiom used.
For schemas, use symbols for the variables (`p`, `q`) that differ from those for the values (`P`, `Q`).

## 3. Schemas of proof with hypotheses

`@` makes it possible to write a rule with hypotheses once and use it with different hypotheses. Example
(`scripts/hyp_schema.prf`, by the author): the rule `syl` of `scripts/hyp.mm`, "from `p → q` and `q → r`,
infer `p → r`", in the Hilbert system of `hyp.prf` (AK, AS, MP, and the sealed derived rule A1I):

```
& schemaS1 ^H1 ^H2 ^p ^q ^r ($(H2 (thm (imp p (imp q r)))) ; $(A1I (imp q r) p)).
& schemaS2 ^H1 ^H2 ^p ^q ^r ($(AS p q r)).
& schemaS3 ^H1 ^H2 ^p ^q ^r
     ($(MP (imp p (imp q r)) (imp (imp p q) (imp p r)))
      ; $(@(schemaS2 H1 H2 p q r) (thm (imp p (imp q r)) (thm (imp (imp p q) (imp p r)))))
      ; $(@(schemaS1 H1 H2 p q r) (thm (imp (imp p q) (imp p r))))).
& schemaSYL ^H1 ^H2 ^p ^q ^r
      ($(MP (imp p q) (imp p r))
       ; $(@(schemaS3 H1 H2 p q r) (thm (imp p q) (thm (imp p r))))
       ; $(H1 (thm (imp p r)))).

& Hyp1 (thm (imp P Q) = [*]).
& Hyp2 (thm (imp Q R) = [*]).
& Hyp3 (thm (imp R S) = [*]).
& ImpPR @(schemaSYL Hyp1 Hyp2 P Q R).       # [*] = thm (imp P R)
@(schemaSYL ImpPR Hyp3 P R S).              # [*] = thm (imp P S): syl used twice (chain)
```

What it guarantees: whatever the arguments, an instance `@(schemaSYL X Y a b c)` either proves a theorem of the
axioms passed, or gives a blocked term (a `;` with no matching case: `x ; y = x ; y`). With wrong hypotheses
(`junk1 junk2`, `Hyp2 Hyp1`, `Hyp1 Hyp3`, or a formula `bot` for which there is no axiom), the transitivity
does not apply, and no false theorem appears. With `$` instead of `@`, every instance is blocked.

What it does not give, compared with the `$e` hypotheses of Metamath:
- **No statement**: what the schema proves is known only for an instance; the conclusion of `schemaSYL` itself,
  computed on the indices, says nothing.
- **Checked at each use**: each `@` develops the whole proof, nested schemas included, and the kernel checks it
  again. Metamath checks `syl` once.
- **A silent misuse**: a blocked term, not an error. An assertion at each use makes it visible, and a sealed
  assertion turns the checked instance into an axiom node that is reused without being checked again:

```
& ImpPR (|| ([*] = thm (imp P R)) @(schemaSYL Hyp1 Hyp2 P Q R)).
```

## 4. Differences between pl and faith

- pl reduces with `reduce`, which stops on loop detection (`-f`, `-p`, at most 10000 steps); faith reduces with
  `nf`, which stops after 200000 steps without a normal form (the conclusion cannot be computed: an assertion on
  it is "not verified"). For a proof that has a normal form, both give the same result.
- faith prints the developed expressions where pl prints the names.

## 5. Tests

- `tests/scripts/assert_red.prf`: a variant of `hyp_schema.prf` with assertions, the sealed instance and a wrong
  use (pl-v15 and faith, same verdicts, exit code 2).
- `tests/scripts/abstraction.prf`: capture in a defined name, abstraction over a defined name and over a term,
  η at reading (pl-v15 and faith, all true, exit code 0).
