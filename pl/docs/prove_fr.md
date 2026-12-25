# `prove.py` : choix de la méthode de recherche et de ses options

`python/prove.py` examine les axiomes d'un script et le but, et choisit lequel des trois programmes de
recherche utiliser — `backward_chaining.py`, `forward_chaining.py`, `equational_search.py` — et avec quelles
options. Il est écrit par étapes :

1. les trois programmes (et `hilbert.py`, ajouté ensuite) peuvent être appelés depuis Python (`recherche_preuve`, voir la section « Appeler la
   recherche depuis Python » de leurs guides) — fait ;
2. analyse des axiomes et du but, et plan, affiché par `--plan` — fait ;
3. exécution du plan : un essai après l'autre jusqu'à une preuve ou un « non » définitif — fait ;
4. tests et documentation de l'ensemble, et évaluation sur tous les buts des tests (section 6) — fait.

Comme pour les trois programmes, la recherche est extérieure au noyau : chaque preuve trouvée est revérifiée
par `faith` et, avec `--pl`, par `pl`.

## Utilisation

Depuis `python/` :

```
python3 prove.py FICHIER.prf "l" ["r"] [--plan] [--verbose] [--times] [--time-limit S]
                 [--pl CHEMIN_DE_PL] [--share] [--write SORTIE.prf]
```

`r` vaut `[*]` par défaut. Sans option, le plan est exécuté (section 4).

| Option | Effet |
|---|---|
| `--plan` | affiche l'analyse et le plan, ne cherche rien |
| `--verbose` | affiche l'analyse et le plan, puis l'exécute, avec toute la sortie de chaque essai (lignes marquées par une barre verticale) |
| `--times` | affiche la durée de chaque essai |
| `--time-limit S` | au plus `S` secondes par essai (10 par défaut) |
| `--pl CHEMIN` | chaque preuve trouvée est aussi vérifiée par l'implémentation en C `CHEMIN` |
| `--share` | les sous-preuves écrites plusieurs fois sont définies une fois comme lemmes |
| `--write SORTIE.prf` | la preuve trouvée est écrite, avec le script d'entrée, dans `SORTIE.prf` |
| `--library LIB.prf`, `--lemma NOM`, `--generalize C1,…` | transmises à chaque essai : bibliothèque de lemmes lue après le script, preuve trouvée gardée comme lemme ([library_fr.md](library_fr.md)) |

Code de sortie : 0 preuve (ou réponses) trouvée et vérifiée, 1 pas de preuve (définitif ou non), 2 but non
traité, options erronées, ou définition ou but illisible (parenthèses non équilibrées : le message nomme la
définition), 3 une vérification a échoué.

Une définition dont les côtés n'ont pas de forme normale en 500 étapes de réduction (un point fixe comme
`Y [imp * false]` dans `axioms_contrad-v12.prf`) est rangée sous « without a normal form (not used) » et
ignorée par tous les programmes (avant, sa lecture ne finissait jamais, même avec `--plan`). Les axiomes
des scripts demandent au plus 3 étapes.

**Axiomes écrits pour le noyau.** Un axiome comme `MP (imp [*] = [*])` (`axioms_prop-v10.prf`,
`axioms_lob.prf`) sert au noyau par substitution en contexte : de `imp p q = [*]` et `p = [*]`, il tire
`imp [*] q = [*]`, c'est-à-dire `q = [*]`. Les chaînages le liraient comme le fait inutile `imp [*]` : ils
l'ignorent (`axiom ignored (a lambda term such as [*] in the clause, ...)`) et, comme c'est une équation pour
`prove.py`, leur « non » ne termine plus le plan. La réécriture peut alors s'en servir :
`prove.py ../scripts/axioms_prop-v10.prf "imp p p"` trouve une preuve à l'essai 7 (`imp p p = imp [*] (imp p p)`
par `MP` à l'envers, puis `AK`, `AS`). Avant, la réponse était un « non » définitif faux. Mieux vaut récrire
ces axiomes en clauses pour la recherche, comme dans `scripts/axioms_lob_search.prf`
(`MP ^p ^q (imp p q (p q) = [*])`).

**`hilbert.py` pour ces axiomes.** Quand le but est `l = [*]` et que le script a un tel modus ponens
(`S [*] = [*]`, `S` un symbole employé avec deux arguments ailleurs) et au moins un schéma, l'analyse
affiche `modus ponens written for the kernel: MP (imp [*] = [*]), used by hilbert.py`, et le plan commence
par `hilbert.py --max 1000` ([hilbert_fr.md](hilbert_fr.md)) : une recherche en avant à la Hilbert où le
modus ponens est une règle primitive, avec des preuves écrites comme dans le script
(`$(MP B ; (imp HA B ; HAB))`). `prove.py ../scripts/axioms_ltn.prf "f"` et
`prove.py ../scripts/axioms_prop-v10.prf "imp p p"` sont démontrés à l'essai 1 (0,01 s ; sans lui, `f`
n'était pas démontré, et `imp p p` l'était à l'essai 7 par réécriture). La limite de 1000 faits garde un
échec court : 4 s environ sur `axioms_lob.prf`. Son « no proof found » n'est jamais définitif. `--share`
ne lui est pas transmise.

**Ne lui donner que les axiomes.** La plupart des scripts de `scripts/` contiennent à la fois les axiomes
d'une théorie et des démonstrations de théorèmes (et des expressions à calculer). La recherche n'a besoin
que des axiomes : les démonstrations n'en sont pas, et certaines utilisent des opérateurs ou des inconnues
`_` que la recherche ne traite pas. `axioms.py` écrit, pour chaque script `FOO.prf` de ce genre, un script
`axioms_FOO.prf` à côté, avec les axiomes et les définitions de termes qu'ils peuvent utiliser (comme
`I [*]` ou les combinateurs), chacun avec les lignes de commentaire au-dessus :

```
python3 axioms.py ../scripts/*.prf             (écrit axioms_FOO.prf pour chaque script qui en a besoin)
python3 axioms.py --check ../scripts/lob.prf   (dit seulement ce qui est gardé et écarté)
python3 prove.py ../scripts/axioms_safe_logic.prf "imp p1 p1"
```

Une définition est un axiome si elle contient une égalité (`l = r`, au sommet ou sous des prémisses comme
dans `AK ^p ^q (prop p (... = I))`), aucun opérateur de preuve (`` ; $ / \ ` ? @ ~ | `` et l'inconnue `_`) et aucun
nom d'axiome ou de théorème ; une définition de terme si elle n'a ni l'un ni l'autre ; sinon c'est un
théorème (`Step3 $(A3 (nec L) C)`). Une ligne sans `&` est une expression à calculer. Les scripts sans
axiome (`fac.prf`, `rep.prf`, …) n'ont pas de copie `axioms_`. Les scripts qui ne contiennent déjà que des
axiomes s'appellent eux-mêmes `axioms_*.prf` (`scripts/axioms_clauses.prf`, `scripts/axioms_lob_search.prf`,
`python/axioms_famille.prf`, les scripts de `tests/scripts/`) : `axioms.py` n'y trouve rien à retirer.
`scripts/` a 22 scripts `axioms_` écrits.

Les trois dernières options sont celles des trois programmes de recherche, avec le même sens (voir leurs
guides). `prove.py` les transmet à chaque essai, mais seul l'essai qui trouve la preuve s'en sert : les
autres n'ont rien à vérifier, partager ou écrire. La ligne de commande affichée pour cet essai les contient,
pour qu'on puisse le relancer seul avec le même résultat.

### `--pl CHEMIN`

**Ce qu'elle fait.** Chaque preuve trouvée est toujours vérifiée par `faith.py`, l'implémentation en
Python du noyau (`faith check: ok`). Avec `--pl`, elle l'est aussi par une implémentation en C compilée,
celle de référence : le script d'entrée est exécuté par `CHEMIN`, suivi du but et de la preuve, et la
conclusion de la preuve doit être celle du but (`pl-v15 check: ok`). Avec `--write`, le script écrit est
de nouveau exécuté par `CHEMIN`.

**Quand l'utiliser.** Quand la preuve doit être acceptée par l'implémentation de référence et pas seulement
par `faith.py` : avant de publier une preuve ou de la garder dans un script. `CHEMIN` doit être un
exécutable (le compiler d'abord : `cd ../src && make`) ; sinon `prove.py` s'arrête tout de suite (code de
sortie 2), avant tout essai.

Si une vérification échoue, l'essai se termine avec le code de sortie 3, et le plan s'arrête là : une
preuve refusée par un noyau est un défaut du programme de recherche, pas une raison d'en essayer un autre.

```
$ python3 prove.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
attempt 1/2: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
  -> proof found
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
proof found by attempt 1: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
```

### `--share`

**Ce qu'elle fait.** Les sous-preuves qui seraient écrites plusieurs fois dans la preuve sont définies une
fois, comme lemmes `& lemma1 (...).` affichés avant la preuve, et remplacées par leur nom. Seul ce qui
raccourcit le texte est nommé, et le message `sharing: N lemma(s), X characters instead of Y` donne le
gain. La preuve avec les lemmes est vérifiée comme la preuve sans eux (par `faith.py`, et par `pl` avec
`--pl`).

**Quand l'utiliser.** Pour les preuves longues qui répètent des sous-preuves, ce qui est fréquent avec les
chaînages (le même lemme `prop` ou `thm` utilisé plusieurs fois) ; le gain est plus faible pour les preuves
par réécriture, dont les parties répétées sont surtout des contextes qui changent d'une étape à l'autre. Si
rien ne vaut la peine d'être nommé, la preuve est inchangée.

```
$ python3 prove.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
attempt 1/2: python3 backward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
  -> proof found
& lemma1 ($(p3 ($(p4 (ancestor dave eve) ; anc1 dave eve) (ancestor charles eve)) ; anc2 charles dave eve)).
sharing: 1 lemma(s), 223 characters instead of 307
proof (depth 5, 1 passes): $($(p2 (lemma1 (ancestor brenda eve)) ; anc2 brenda charles eve) (lemma1 (common brenda charles eve)) ; com brenda charles eve)
faith check: ok
proof found by attempt 1: python3 backward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
```

### `--write SORTIE.prf`

**Ce qu'elle fait.** Quand une preuve est trouvée, l'essai écrit dans `SORTIE.prf` le script d'entrée,
suivi d'un commentaire nommant le programme qui a trouvé la preuve et le but, des lemmes s'il y en a
(`--share`, règles de la complétion), puis du but `$((l) = (r)).` et de sa preuve — ou, pour un but à
variables, de chaque réponse avec sa preuve. Le script écrit peut être relu par l'implémentation en C
(vérifié tout de suite avec `--pl`) ou par les programmes de recherche, pour qui ses lemmes deviennent des
axiomes (une bibliothèque). Rien n'est écrit si aucune preuve n'est trouvée ou si une preuve échoue à sa
vérification. `SORTIE.prf` doit être différent du script d'entrée ; sinon `prove.py` s'arrête tout de suite
(code de sortie 2).

**Quand l'utiliser.** Pour garder une preuve trouvée, sous forme de script Proof Logic.

```
$ python3 prove.py axioms_famille.prf "grandparent allan charles" --write gp.prf --pl ../src/pl-v15
attempt 1/2: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15 --write gp.prf
  -> proof found
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
script written: gp.prf (1 proof(s))
pl-v15 check of gp.prf: ok
proof found by attempt 1: python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15 --write gp.prf
```

Fin de `gp.prf` :

```
# ---- Proofs found by backward_chaining.py, goal: grandparent allan charles ----
$((grandparent allan charles) = ([*])).
$(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles).
```

## 1. Analyse des axiomes

Chaque définition `& nom expr.` du script est classée :

| Sorte | Exemple | Utilisée par |
|---|---|---|
| clause de Horn `... = [*]` | `& gp ^x ^y ^z (parent x y (parent y z (grandparent x z)) = [*]).` | les chaînages, et la réécriture (comme équation `L = [*]`) |
| clause gardée `^x... (P1 (... (C = [*])))` | `AK` de `scripts/axioms_clauses.prf` | les chaînages |
| clause de valeur `... = V`, `V` une marque close | `RPA ... = top` de `scripts/safe_logic.prf` | les chaînages |
| clause à prémisse variable | `MP` de `safe_logic.prf` | les chaînages (ordre supérieur) |
| équation `L = R`, `R` autre que `[*]` | `mul (inv x) x = e` | `equational_search.py` |
| autre définition | `& I [*].` | aucun |

Une clause de valeur `... = V` n'en est une que si `V` est une marque qui n'apparaît nulle part ailleurs,
comme `top` : dans `tests/scripts/axioms_groupe.prf`, `mul (inv x) x = e` est une équation, car `e` apparaît aussi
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
  beaucoup la recherche. Quand le but ne contient aucune constante (`imp ?x ?x`), la première constante des
  clauses (`p1`) est gardée : les exclure toutes ne laisserait aucune réponse.

## 3. Le plan

Le plan est une liste d'essais, du moins coûteux au plus général. Chaque essai est affiché avec la ligne de
commande qui le lancerait seul, et avec sa raison.

**Modus ponens écrit pour le noyau** (but `l = [*]`) : d'abord `hilbert.py --max 1000` (section 1).

**Axiomes d'ordre supérieur** ([higher_order_fr.md](higher_order_fr.md)) : si une clause applique une variable à
l'intérieur d'un argument (`cons (f t) h`) ou contient une lambda qui contient une variable, les essais du
chaînage arrière reçoivent `--higher-order`, et ceux du chaînage avant sont retirés (il ne bêta-réduit pas).

**Simplification** ([simp_fr.md](simp_fr.md)) : les équations du premier ordre que la LPO oriente sont des
règles de simplification (ligne `simplification rules` de l'analyse). Un but équationnel clos qu'elles
réécrivent (`can be simplified`) est d'abord donné à `simp.py` (formes normales, 0,01 s en général), et les
essais de `equational_search.py` reçoivent `--simp` : ils travaillent sur le but simplifié, et la preuve du
but d'origine est recollée. Pour un but relationnel clos, si le but ou des clauses se simplifient, les essais
des chaînages reçoivent `--simp` (but et clauses simplifiés). `axioms_combinateurs.prf` `f a` : essai 1 au
lieu de 3.

**But relationnel, Datalog** : `backward_chaining.py`, puis `forward_chaining.py` au cas où le premier
atteindrait sa limite.

**But relationnel avec symboles de fonction ou prémisses variables** : `backward_chaining.py` avec
`--term-depth N` pour `N`, `N + 1`, `N + 2`, d'abord avec les constantes exclues s'il y en a, puis sans,
sans exclusion, à chaque profondeur `forward_chaining.py --term-depth N --magic` (saturation guidée par le
but), puis `backward_chaining.py`, chacun avec `--max 20000`. Essayer `--magic` à chaque profondeur, et non
seulement à `N + 2` après tous les essais en arrière, est ce qui démontre `scripts/axioms_lob_search.prf`
(section 7).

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

## 4. Exécution du plan

Les essais sont lancés l'un après l'autre. Chacun tourne dans un processus séparé (les programmes de
recherche gardent un état global, et un essai arrêté par la limite de temps ne doit rien laisser derrière
lui), avec sa sortie capturée. Pour chaque essai, une ligne donne sa ligne de commande, et une ligne son
résultat :

- `proof found` (ou `N answer(s)` pour un but à variables) : le plan s'arrête ; la sortie de l'essai
  (preuve, vérifications par `faith` et `pl`, script écrit) est affichée, puis l'essai qui l'a trouvée ;
- un « non » définitif (tabulation ou saturation complète sans symbole de fonction, ou système de règles
  complet) : le plan s'arrête, code de sortie 1 — sauf un « non » des chaînages quand il y a des équations,
  qu'ils n'utilisent pas ;
- `no proof found (...)`, avec la raison (limite atteinte, réponses écartées par `--term-depth` ou
  `--exclude`, …), `time limit of S s reached`, ou `goal not handled by this program` : l'essai suivant est
  lancé.

Si tous les essais échouent, `prove.py` le dit et renvoie 1.

```
$ python3 prove.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --times
attempt 1/9: python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 3 --max 20000 --exclude bot,p2,p3
  -> no proof found (answers with terms deeper than 3 or with an excluded symbol (bot, p2, p3) discarded; 33 calls, 33 answers, 3 passes) (0.03 s)
attempt 2/9: python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
  -> proof found (0.13 s)
proof (depth 6, 2 passes): $($(prop1 ...
faith check: ok
proof found by attempt 2: python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
```

La ligne de commande de l'essai qui a trouvé la preuve peut être lancée seule pour retrouver la même preuve.

Autres résultats, avec `tests/scripts/` :

| But | Résultat |
|---|---|
| `axioms_famille.prf` `parent charles allan` | « non » définitif du chaînage arrière (essai 1) |
| `axioms_clauses.prf` `thm (imp p1 p1)` | les essais 1 et 2 (`--term-depth 4`, `--magic` puis arrière) échouent (3,6 s), l'essai 3 (`--term-depth 5 --magic`) trouve la preuve (0,9 s) |
| `axioms_groupe.prf` `mul a b = mul b a` | l'essai 1 atteint sa limite, l'essai 2 (`--complete`) : « non » définitif |
| `axioms_monoide_commutatif.prf`, somme de 8 termes dans un autre ordre | l'essai 1 atteint sa limite, l'essai 2 (`--ordered`) trouve la preuve (1,1 s) |
| `axioms_combinateurs.prf` `f a` | les chaînages disent « non », pas définitif (l'axiome `f a = g b` est une équation) ; la réécriture le démontre (essai 3) |
| `axioms_groupe.prf` `mul ?x a = e` | surréduction avec `--complete` : `x = inv a` |

## 5. Exemples de plans

```
$ python3 prove.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --plan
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
  1. python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 3 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  2. python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 4 --max 20000 --exclude bot,p2,p3
     (terms bounded, constants absent from the goal excluded)
  ...
  9. python3 backward_chaining.py ../scripts/axioms_safe_logic.prf "imp p1 p1" --term-depth 5 --max 20000
     (terms bounded)
the plan stops at the first proof or at a definitive "no"
```

C'est le deuxième essai qui trouve la preuve (0,16 s).

```
$ python3 prove.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --plan
axioms:
  equations (3): assoc, com, zero_g
    permutative (1): com
    expansive (1): zero_g
    also read as clauses by the chainings (1): zero_g
goal: plus a b = plus b a: equational, closed
plan:
  1. python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --max 2000
     (small goal: best-first rewriting search)
  2. python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus b a" --ordered
     (permutative equations (com): ordered completion, then search with the proved rules)
the plan stops at the first proof or at a definitive "no"
```

## 6. Évaluation

`tests/prove_eval.py` prend chaque but des cas de test des trois programmes (`tests/run_tests.sh`,
`tests/rpa_tests.sh`, `tests/forward_chaining_tests.sh`), dont les options ont été choisies à la main, lance
`prove.py` dessus sans aucune option, et compare les codes de sortie (plusieurs minutes ; pas lancé par
`run_tests.sh`) :

```
python3 tests/prove_eval.py [--time-limit S] [--only]
```

Sur les 83 buts distincts (décembre 2026, 10 s par essai) :

| Tests (meilleur cas) | `prove.py` | Buts |
|---|---|---|
| preuve | preuve | 63 |
| pas de preuve | pas de preuve | 17 |
| but ou options non traités | preuve ou pas de preuve | 3 |

`prove.py` trouve toutes les preuves trouvées avec des options choisies à la main. Les 3 autres buts sont des
cas d'erreur des tests (`--id` avec `--term-depth`, un côté droit `bot` qui n'est pas une valeur, un but
`l = [*]` à variables donné à `equational_search.py`), que `prove.py` traite avec un autre programme ou
d'autres options. L'évaluation a trouvé un défaut, corrigé depuis : pour `imp ?x ?x` (`safe_logic.prf`),
toutes les constantes étaient exclues, `p1` compris, et il ne restait aucune réponse.

L'ensemble des buts prend 295 s, surtout dans les échecs : un but sans preuve passe par tous les essais,
jusqu'à 68 s (`imp p1 p2` dans `safe_logic.prf` : 9 essais, dont 5 arrêtés par la limite de temps). Avec
le plan précédent (`--magic` une seule fois, à la plus grande profondeur, après tous les essais en
arrière) : 212 s, jusqu'à 47 s, et pas de preuve pour `axioms_lob_search.prf` ; les autres résultats sont les mêmes.

## 7. Limites

- `--max` compte les appels et les réponses, pas le temps : dans `safe_logic.prf`, `imp p1 p1` avec
  `--term-depth 3` et sans `--exclude` échoue au bout de 33 s avec moins de 20000 appels et réponses.
  D'où la limite de temps par essai (`--time-limit`, 10 s par défaut).
- Avec la limite de temps, le résultat peut dépendre de la vitesse de la machine : un essai proche de la
  limite peut réussir sur une machine et être arrêté sur une autre, et les essais suivants sont alors
  essayés.
- Dans `scripts/axioms_clauses.prf`, `thm (imp p1 p1)` échoue avec `--term-depth 4` en 3,6 s, puis est démontré
  tout de suite avec `--term-depth 5` (`--magic`) : une borne plus profonde peut coûter moins, parce que la recherche
  s'arrête à la première preuve.
- Les constantes à exclure ne sont qu'une supposition : une preuve peut avoir besoin d'une constante absente
  du but. C'est pourquoi les mêmes profondeurs sont essayées ensuite sans exclusion.
- Les scripts écrits pour le noyau ne sont pas toujours utilisables par la recherche, même réduits à leurs
  axiomes. `scripts/axioms_lob.prf` (théorème de Löb) écrit le modus ponens `imp [*] = [*]`, la nécessitation
  `nec [*] = [*]` et la phrase de Löb comme une équation : `prove.py axioms_lob.prf C`
  ne trouve pas de preuve (`hilbert.py`, essai 1, utilise le modus ponens et la nécessitation, mais pas
  l'équation). `scripts/axioms_lob_search.prf` est le même théorème écrit pour la recherche (modus
  ponens et nécessitation comme clauses, B1 et B2 comme règles, phrase de Löb en deux implications).
  `forward_chaining.py` démontre `C` avec `--term-depth 4 --magic` en 5 s environ, `backward_chaining.py`
  avec `--term-depth 4` en 25 s environ. `prove.py` sans option la trouve à l'essai 6 (`--term-depth 4
  --magic`) au bout de 27 s : les premiers essais excluent `L` (absent du but, nécessaire à la preuve) ou
  épuisent leurs 10 s.
