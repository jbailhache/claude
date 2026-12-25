# Clauses d'ordre supérieur : `backward_chaining.py --higher-order`

Avec `--higher-order`, le chaînage arrière unifie les motifs d'ordre supérieur (motifs de Miller) et
bêta-réduit après unification. Les clauses et les buts peuvent alors contenir des lambdas, et les
quantificateurs s'écrivent en syntaxe abstraite d'ordre supérieur : `all (^x (p x))`, l'instanciation se
faisant par application (`f t`). Le noyau ne change pas : les preuves sont vérifiées par faith et pl comme
avant (ils calculent les conclusions à βη près).

Version anglaise : [higher_order.md](higher_order.md).

## 1. Ce qui change

Sans l'option, l'unification est du premier ordre : une application `?f ?t` est un terme comme un autre, et
une variable qui reçoit une lambda n'est jamais appliquée. Dans `tests/scripts/axioms_ordre_sup.prf`, la
compréhension s'écrit

```
& Comp ^t ^f (f t (in t (set f)) = [*]).
& R (set (^x (not (in x x)))).
& Hnaa (not (in a a) = [*]).
```

Le but `in a R` s'unifie avec la conclusion (`f := ^x (not (in x x))`, `t := a`), mais la prémisse `f t` reste
`(^x (not (in x x))) a`, qui ne filtre rien. Sans l'option, la réponse est « no proof (tabling complete …) »,
donnée pour définitive, et elle est fausse. Avec `--higher-order`, la prémisse devient `not (in a a)` et la
preuve est `$(Hnaa (in a (set [not (in * *)])) ; Comp a [not (in * *)])`.

**Bêta-réduction après substitution.** Les termes résolus (appels, réponses, preuves) sont mis en forme
normale βη, comme les buts et les axiomes. Une variable qui reçoit une lambda et qui est appliquée (`f t`,
`f (par n)`) est donc remplacée par le corps de la lambda, avec `t` à la place de la variable liée.

**Motifs de Miller.** Sous k lieurs du terme, un motif est `?F x1 … xn`, où les xi sont des variables
distinctes liées par ces lieurs. `?F x1 … xn =?= t` a une solution la plus générale `?F := ^x1 … ^xn t`, si `t`
ne contient pas d'autre variable liée par ces lieurs (sinon il n'y a pas de solution : une variable ne peut
pas capturer une variable liée). Exemples (`tests/scripts/ordre_sup.py`) :

| Paire | Unificateur |
|---|---|
| `all (^x (and (?P x) (?Q x)))` et `all (^x (and (p x) (q x)))` | `P = p, Q = q` |
| `all (^x (all (^y (?F y x))))` et `all (^x (all (^y (r x y))))` | `F = ^a ^b (r b a)` |
| `all (^x ?Y)` et `all (^x (p x))` | aucun (`?Y` capturerait `x`) |
| `all (^x (all (^y (?F x y))))` et la même avec `?F y x` | `F = ^a ^b ?H` (élagage) |
| `pair ?F (?F a)` et `pair (^x (g x x)) ?Z` | `F = ^x (g x x), Z = g a a` |

L'êta est pris en compte : `^x (?F x)` et `all p` donnent `F = p` (lambda contre non-lambda : êta-dilatation).

**Hors motif.** Une variable appliquée à autre chose que des variables liées distinctes (`?F a`, `?f ?t` avec
`?t` variable logique, `?F x x`) est unifiée comme sans l'option, sur la structure de l'application
(`?F a =?= p a` donne `F = p`). Cela garde la lecture de `MP` dans `safe_logic.prf` (`p q` : prémisse `p`,
conclusion `q`). D'autres solutions (`F = ^x (p a)`, projections) sont perdues : la recherche le note, et son
« non » est alors donné pour non définitif (« higher-order unification incomplete (non-pattern case) »). De
même pour un élagage non traité (variable liée hors des arguments d'un motif, sous une autre variable). Avec
l'option, une conclusion de clause `f t` (`Inst ^f ^t (all f (f t) = [*])`) est permise ; elle est hors motif.

**Clauses avec lambdas.** Sans l'option, une clause qui contient une lambda sous une application est ignorée
(`imp [*] = [*]`). Avec, seul `[*]` sous une application fait ignorer une clause.

**`--term-depth`.** Un appel trop profond est généralisé, comme sans l'option. Sous un lieur, un sous-terme qui
contient des variables liées devient un motif `?G x …`, et non une variable seule, qui ne pourrait pas les
recevoir.

## 2. Variables propres : un compteur

L'unification donne l'instanciation (à gauche de `all`, à droite de `ex`), pas les variables fraîches (à
droite de `all`, à gauche de `ex`). `scripts/axioms_seq_ho.prf` (le calcul de `axioms_seq_quant.prf`) les
numérote par un compteur, comme `axioms_seq_peano.prf` : `sq n G D`, où `n` est le numéro de la prochaine
variable propre `par n`. Le but `seq G D` part de `z` :

```
& Start ^g ^d (sq z g d (seq g d) = [*]).
& AllR ^n ^f ^g ^d ^e (sel (all f) d e (sq (s n) g (cons (f (par n)) e) (sq n g d)) = [*]).
& AllL ^n ^f ^t ^g ^h ^d (sel (all f) g h (cand g d t (sq n (cons (f t) h) d (sq n g d))) = [*]).
```

`par n` n'est ni dans `G` ni dans `D`, car toute `par m` du séquent a `m < n`. Les candidates de `AllL`
(`cand`) sont les termes clos des atomes du séquent, ou l'élément `a`. Pour regarder sous un quantificateur, la
relation d'occurrence l'ouvre avec la constante `o` (`OcAll ^t ^f (oc t (f o) (oc t (all f)) = [*])`) : un
terme qui contient `o` n'est pas clos et n'est pas une candidate.

Toute la substitution explicite de `axioms_seq_quant.prf` disparaît (`sub`, les indices de De Bruijn du
langage objet `v z`, `cl n`), ainsi que les termes témoins `ce f`, qui contenaient leur formule. Mêmes verdicts
que `axioms_seq_quant.prf`, sans `--term-depth` (`axioms_seq_quant.prf` : 8 à 11) :

| But | `axioms_seq_ho.prf` |
|---|---|
| `imp (all (^x (p x))) (p a)` | preuve, 0,07 s |
| `imp (all (^x (imp (p x) (q x)))) (imp (all (^x (p x))) (all (^x (q x))))` | preuve, 0,3 s |
| `imp (ex (^x (all (^y (r x y))))) (all (^y (ex (^x (r x y)))))` | preuve, 0,2 s |
| la réciproque, `imp (all (^y (ex (^x (r x y))))) (ex (^x (all (^y (r x y)))))` | « non » définitif, 0,1 s |
| buveur avec `ex` / avec `exm (s z)` | « non » définitif / preuve |
| deux instances avec `all` / avec `allm (s z)` | « non » définitif / preuve, 1 s |

Les buts s'écrivent avec des lambdas, `seq nil (cons (imp (all (^x (p x))) (p a)) nil)`, depuis `python/` :

```
python3 backward_chaining.py ../scripts/axioms_seq_ho.prf "seq nil (cons (imp (ex (^x (all (^y (r x y))))) (all (^y (ex (^x (r x y)))))) nil)" --higher-order --pl ../src/pl-v15
```

Sans `--higher-order`, `distr` reçoit un « non » définitif faux (cas `seqho_sans_os`) : la prémisse `f t` n'est
pas réduite.

## 3. Dans `prove.py`

L'analyse liste les axiomes d'ordre supérieur : une variable appliquée à l'intérieur d'un argument
(`cons (f t) h` ; pas en tête d'une prémisse, comme `p q` dans `MP`), ou une lambda qui contient une variable
(`all (^x (and (P x) (Q x)))`). Une lambda close (`[*]`, une définition) est une constante pour la recherche du
premier ordre. S'il y en a, les essais du chaînage arrière reçoivent `--higher-order`, et ceux du chaînage
avant (qui ne bêta-réduit pas) sont retirés. Parmi les scripts du dépôt, seuls `axioms_seq_ho.prf` et
`axioms_ordre_sup.prf` sont détectés.

## 4. Limites

- Chaînage arrière seulement (`forward_chaining.py` n'a pas l'option).
- Pas d'élagage sous une autre variable, pas d'unification d'ordre supérieur hors motif : le « non » n'est
  alors pas définitif.
- `--higher-order` et `--simp` ne se combinent pas.
- Sans l'option, une clause qui applique une variable recevant une lambda (`Comp`, `AllL`) donne des « non »
  définitifs faux (mode du premier ordre, inchangé).
- Le compteur doit être écrit dans les clauses (`sq n …`) ; un but universel (« pour un `c` frais, démontrer
  … », le `pi` de λProlog) n'existe pas.

## 5. Tests

`tests/scripts/axioms_ordre_sup.prf` (10 cas `bc os_*`), `scripts/axioms_seq_ho.prf` (11 cas `bc seqho_*`), le
test de l'unification `tests/scripts/ordre_sup.py` (`ordre_sup_unification`) et `prove.py` (`pv ordre_sup`,
`pvr run_ordre_sup`, `pvr run_ordre_sup_os`). Les preuves sont vérifiées par pl-v12 à pl-v15.
