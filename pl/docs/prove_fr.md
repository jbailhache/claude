# `prove.py` : choix de la méthode de recherche et de ses options

`python/prove.py` examine les axiomes d'un script et le but, et choisit lequel des trois programmes de
recherche utiliser — `backward_chaining.py`, `forward_chaining.py`, `equational_search.py` — et avec quelles
options. Il est écrit par étapes :

1. les trois programmes peuvent être appelés depuis Python (`recherche_preuve`, voir la section « Appeler la
   recherche depuis Python » de leurs guides) — fait ;
2. analyse des axiomes et du but, et plan, affiché par `--plan` — ce guide ;
3. exécution du plan : un essai après l'autre jusqu'à une preuve ou un « non » définitif (pas encore) ;
4. tests et documentation de l'ensemble.

Comme pour les trois programmes, la recherche est extérieure au noyau : chaque preuve trouvée est revérifiée
par `faith` et, avec `--pl`, par `pl`.

## Utilisation

Depuis `python/` :

```
python3 prove.py FICHIER.prf "l" ["r"] --plan
```

`r` vaut `[*]` par défaut. Avec `--plan`, l'analyse et le plan sont affichés et rien n'est cherché. Sans
`--plan`, la même chose est affichée, suivie d'un message disant que l'exécution du plan n'est pas encore
écrite (code de sortie 2).

## 1. Analyse des axiomes

Chaque définition `& nom expr.` du script est classée :

| Sorte | Exemple | Utilisée par |
|---|---|---|
| clause de Horn `... = [*]` | `& gp ^x ^y ^z (parent x y (parent y z (grandparent x z)) = [*]).` | les chaînages, et la réécriture (comme équation `L = [*]`) |
| clause gardée `^x... (P1 (... (C = [*])))` | `AK` de `scripts/clauses.prf` | les chaînages |
| clause de valeur `... = V`, `V` une marque close | `RPA ... = top` de `scripts/safe_logic.prf` | les chaînages |
| clause à prémisse variable | `MP` de `safe_logic.prf` | les chaînages (ordre supérieur) |
| équation `L = R`, `R` autre que `[*]` | `mul (inv x) x = e` | `equational_search.py` |
| autre définition | `& I [*].` | aucun |

Une clause de valeur `... = V` n'en est une que si `V` est une marque qui n'apparaît nulle part ailleurs,
comme `top` : dans `tests/scripts/groupe.prf`, `mul (inv x) x = e` est une équation, car `e` apparaît aussi
dans `mul e x = x`. Les équations sont aussi décrites comme :

- **pas du premier ordre** : un côté contient une lambda, ou une variable appliquée à des arguments
  (`s x y z = x z (y z)`) ; la complétion ne les utilise pas ;
- **permutatives** : les deux côtés sont égaux à une permutation des variables près, comme la commutativité
  `plus x y = plus y x` ; aucun ordre ne peut les orienter, seule la complétion ordonnée (`--ordered`) les
  traite ;
- **expansives** : un côté est une variable seule (`mul e x = x`), ou un côté a des variables que l'autre
  n'a pas (`mul (inv x) x = e`) ; la recherche par réécriture utilise aussi ces sens de gauche à droite ;
- **aussi lues comme des clauses par les chaînages** : `^x (mul e x = x)` est acceptée par
  `backward_chaining.py` comme une clause, car `^x x` est `[*]` ; `f a = g b` est acceptée comme une clause de
  valeur. Dans les deux cas, c'est une équation pour `prove.py`.

## 2. Analyse du but

Le but `l = r` est **relationnel** quand `r` est `[*]` ou la valeur `V` d'une clause de valeur (`top`), et
**équationnel** sinon. Il est **clos** ou a des **variables** `?x`.

Pour un but relationnel, on ne regarde que les clauses pertinentes pour le but : celles dont la conclusion a
la signature (symbole de tête, nombre d'arguments) du but, puis de leurs prémisses, et ainsi de suite (comme
dans `forward_chaining.py`). Elles disent :

- s'il y a des **symboles de fonction** — un argument qui n'est ni un symbole ni une variable, comme
  `imp p q` dans `thm (imp p q)` — ou des **prémisses variables**. Sans l'un ni l'autre (**Datalog**), les
  chaînages terminent toujours et leur « non » est définitif. Sinon, il faut borner les termes avec
  `--term-depth N` ;
- l'**argument le plus profond** du but et de ces clauses : la première valeur de `N` ;
- les **constantes** de ces clauses qui n'apparaissent pas dans le but. Pour `imp p1 p1` dans
  `safe_logic.prf`, ce sont `p2`, `p3`, `bot` : les premiers essais les excluent (`--exclude`), ce qui réduit
  beaucoup la recherche.

## 3. Le plan

Le plan est une liste d'essais, du moins coûteux au plus général. Chaque essai est affiché avec la ligne de
commande qui le lancerait seul, et avec sa raison.

**But relationnel, Datalog** : `backward_chaining.py`, puis `forward_chaining.py` au cas où le premier
atteindrait sa limite.

**But relationnel avec symboles de fonction ou prémisses variables** : `backward_chaining.py` avec
`--term-depth N` pour `N`, `N + 1`, `N + 2`, d'abord avec les constantes exclues s'il y en a, puis sans,
chacun avec `--max 20000` ; puis `forward_chaining.py --magic` avec le plus grand `N`.

**But relationnel et équations parmi les axiomes** : ensuite `equational_search.py`. Les chaînages
n'utilisent pas les équations, leur « non » ne termine donc pas le plan.

**But équationnel clos** : `equational_search.py --max 2000` (les petits buts sont démontrés tout de suite) ;
puis, s'il y a des équations du premier ordre et que le but est du premier ordre, `--complete` (`--ordered`
si une équation est permutative), qui continue par la recherche par réécriture avec les règles démontrées
s'il ne décide pas le but ; et `--ordered` au cas où la complétion échouerait. Sans équation du premier
ordre : `equational_search.py` avec sa limite par défaut.

**But équationnel avec variables** : surréduction, avec `--complete` (ou `--ordered`) quand les équations
le permettent, puis avec les sens des équations.

Le plan s'arrête à la première preuve (ou, pour un but à variables, au premier essai qui donne des
réponses), ou à un « non » définitif.

## 4. Exemples

```
$ python3 prove.py ../scripts/safe_logic.prf "imp p1 p1" --plan
axioms:
  Horn clauses (6): prop1, prop2, prop3, propbot, propimp, MP
  guarded clauses (2): AK, AS
  value clauses (1): RPA
  clauses with a variable premise (1): MP
  other definitions (not used) (1): I
goal: imp p1 p1 = [*]: relational (r = [*]), closed
relevant clauses: function symbols imp; variable premises; deepest argument 3
constants absent from the goal: bot, p2, p3
plan:
  1. python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 3 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  2. python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  ...
  7. python3 forward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 5 --magic
     (goal-directed saturation, larger limit)
the plan stops at the first proof or at a definitive "no"
```

C'est le deuxième essai qui trouve la preuve (0,16 s).

```
$ python3 prove.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --plan
axioms:
  equations (3): assoc, com, zero_g
    permutative (1): com
    expansive (1): zero_g
    also read as clauses by the chainings (1): zero_g
goal: plus a b = plus b a: equational, closed
plan:
  1. python3 equational_search.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --max 2000
     (small goal: best-first rewriting search)
  2. python3 equational_search.py ../tests/scripts/monoide_commutatif.prf "plus a b" "plus b a" --ordered
     (permutative equations (com): ordered completion, then search with the proved rules)
the plan stops at the first proof or at a definitive "no"
```

## 5. Limites

- `--max` compte les appels et les réponses, pas le temps : dans `safe_logic.prf`, `imp p1 p1` avec
  `--term-depth 3` et sans `--exclude` échoue au bout de 33 s avec moins de 20000 appels et réponses.
  L'exécution du plan (étape 3) demandera un budget de temps par essai.
- Dans `scripts/clauses.prf`, `thm (imp p1 p1)` échoue avec `--term-depth 4` en 3,6 s, puis est démontré
  tout de suite avec `--term-depth 5` : une borne plus profonde peut coûter moins, parce que la recherche
  s'arrête à la première preuve.
- Les constantes à exclure ne sont qu'une supposition : une preuve peut avoir besoin d'une constante absente
  du but. C'est pourquoi les mêmes profondeurs sont essayées ensuite sans exclusion.
