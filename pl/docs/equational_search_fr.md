# equational_search.py — guide d'utilisation

*Version anglaise : [equational_search.md](equational_search.md). Voir aussi
[backward_chaining_fr.md](backward_chaining_fr.md) et [forward_chaining_fr.md](forward_chaining_fr.md).*

`python/equational_search.py` cherche automatiquement une preuve d'un but `l = r` par **réécriture**.
Les deux côtés `l` et `r` peuvent être des termes quelconques, alors que `backward_chaining.py` et
`forward_chaining.py` démontrent des buts `l = [*]` (ou `l = V`) à partir de clauses.

Les axiomes du script sont lus comme des équations, utilisables dans les deux sens. Le programme
réécrit `l` et `r`, un sous-terme à la fois, jusqu'à ce que les deux recherches se rejoignent. La
recherche est extérieure au noyau. Chaque preuve trouvée est une expression de logique
démonstrative, revérifiée par `faith.py` et, avec `--pl`, par l'implémentation en C.

## 1. Principe

**Équations.** Chaque axiome du script dont la conclusion a la forme `^x1 … ^xn (L = R)` donne une
équation `L = R`, de variables `x1 … xn`. Exemples (`tests/scripts/axioms_groupe.prf`, un groupe) :

```
& assoc ^x ^y ^z (mul (mul x y) z = mul x (mul y z)).
& neutre_g ^x (mul e x = x).
& inv_g ^x (mul (inv x) x = e).
```

**Étapes de réécriture.** Une équation peut être utilisée de gauche à droite (`->`) ou de droite à
gauche (`<-`). Une étape remplace un sous-terme du terme courant par l'autre côté d'une instance de
l'équation. Le sous-terme peut être n'importe où dans le terme, y compris sous une lambda. Les termes
sont gardés en forme normale β et comparés à βη près.

**Sens expansifs.** Certains sens font grandir les termes à partir de rien :
- un sens dont le côté source est une variable seule, comme `neutre_d <-` (`x` devient `mul x e`),
  est appliqué à tout sous-terme en position d'argument (pas à la fonction d'une application, comme
  `mul` ou `mul a` dans `mul a b`) ;
- un sens dont le côté cible a des variables absentes du côté source, comme `inv_g <-` (`e` devient
  `mul (inv ?x) ?x`), prend pour valeur de chacune de ces variables chaque sous-terme en position
  d'argument de `l` et de `r` (clos, c'est-à-dire indépendant des lambdas qui l'entourent).

Ces sens sont nécessaires aux preuves classiques, comme `inv (inv a) = a` :

```
  inv (inv a)
  = mul (inv (inv a)) e   [neutre_d <-]
  = mul (inv (inv a)) (mul (inv a) a)   [inv_g <-]
  = mul (mul (inv (inv a)) (inv a)) a   [assoc <-]
  = mul e a   [inv_g ->]
  = a   [neutre_g ->]
```

Avec `--no-expand`, ils ne sont pas utilisés (seulement les sens ordinaires : source qui n'est pas une
variable seule, toutes les variables de la cible dans la source).

**Recherche.** La recherche est bidirectionnelle : depuis `l` et depuis `r` en même temps, jusqu'à
atteindre un terme des deux côtés. Par défaut, elle est **meilleur d'abord** : chaque côté garde ses
termes rangés par priorité, la taille du terme plus le nombre d'étapes depuis `l` (ou `r`), une étape
expansive comptant 20 ; le côté dont le meilleur terme a la plus petite priorité le développe. Un terme
est d'abord développé par les sens ordinaires seulement ; ses expansions ne sont produites que lorsqu'il
ressort une seconde fois, avec sa priorité augmentée de 19. Les sens expansifs ne sont donc essayés que
s'il ne reste aucun terme moins coûteux, et les buts qui n'en ont pas besoin sont trouvés aussi vite
que sans eux. Avec `--breadth`, la recherche est en largeur, niveau par niveau, et donne une chaîne
du moins d'étapes possible.

**Preuve.** La preuve a la forme `$(l ; p1 ; … ; pk)`, où chaque `pi` est une instance `A t1 … tn`
d'un axiome placée dans son contexte (congruence). La transitivité généralisée `;` enchaîne les étapes
dans les deux sens.

**Buts `l = [*]`.** Quand `r` est `[*]`, le chaînage arrière (comme dans `backward_chaining.py`) est
essayé d'abord ; la réécriture n'est utilisée qu'en cas d'échec.

**Complétion (`--complete`).** Au lieu de chercher, le programme peut d'abord compléter les équations
en un système de réécriture convergent (complétion de Knuth-Bendix, voir l'option `--complete` à la
section 5) : chaque but est alors décidé en calculant les formes normales de `l` et de `r`.

**Vitesse.** Les sens sont indexés par le symbole de tête et le nombre d'arguments de leur source : à
chaque position, seuls les sens qui peuvent filtrer sont essayés. Un terme sans lambda est déjà en forme
normale et n'est pas réduit à nouveau. En surréduction, l'unification ne suit les liaisons que là où elle
en a besoin, et après une étape seules les parties des valeurs que l'étape a changées sont revérifiées.
Les résultats (preuves, nombres de termes, réponses) sont les mêmes que sans ces améliorations, 2 à 3,5
fois plus vite : `mul a b = mul b a` atteint sa limite de 20000 termes en 1,1 s (3,2 s avant), une somme
de 7 termes est démontrée en 0,5 s (1,7 s), 2000 états de surréduction de `inv ?x = a` prennent 3,8 s
(8,7 s).

**Affichage.** Les termes avec des lambdas sont affichés dans la notation du noyau, avec des indices
de De Bruijn : `[ … ]` est une lambda, `*` est la variable de la lambda la plus proche, `'*` celle de
la suivante, et ainsi de suite. Par exemple, `^y ^w (mul (inv y) (mul y w))` s'affiche
`[[mul (inv '*) (mul '* *)]]`.

## 2. Syntaxe de la commande

Lancer le programme depuis le répertoire `python/` :

```
python3 equational_search.py FICHIER.prf "l" "r" [options]
```

| Argument | Signification |
|---|---|
| `FICHIER.prf` | Le script qui contient les axiomes. |
| `"l"` | Le côté gauche du but, en syntaxe de logique démonstrative et entre guillemets. |
| `"r"` | Le côté droit du but (obligatoire). Ce peut être un terme quelconque, ou `[*]`. |

Les variables dans le but (`?x`, `?y`, …) sont traitées par surréduction (section 5b) : le programme
donne alors des valeurs des variables avec leurs preuves. Sans variable, `l` et `r` sont des termes clos
(ils peuvent contenir des lambdas).

Les options peuvent être placées n'importe où sur la ligne de commande. Une option qui prend une
valeur (`--max N`) prend l'argument suivant. Une option inconnue est refusée (`unknown option: …`,
code de sortie 2).

| Option | Description courte |
|---|---|
| `--pl CHEMIN` | Vérifie aussi la preuve avec l'implémentation en C. |
| `--trace` | Affiche chaque terme nouveau atteint, depuis `l` ou depuis `r`. |
| `--max N` | S'arrête après N termes explorés ; 20000 par défaut. |
| `--max-size N` | N'explore pas les termes de plus de N nœuds ; 60 par défaut. |
| `--write SORTIE.prf` | Écrit le script suivi du but et de sa preuve. |
| `--library LIB.prf`, `--lemma NOM`, `--generalize C1,…` | Lit une bibliothèque de lemmes après le script ; garde la preuve trouvée comme lemme ([library_fr.md](library_fr.md)). |
| `--no-expand` | N'utilise pas les sens expansifs. |
| `--breadth` | Recherche en largeur : une chaîne du moins d'étapes possible. |
| `--complete` | Complétion de Knuth-Bendix d'abord : but décidé par les formes normales. |
| `--precedence S1,S2,…` | Précédence des symboles pour `--complete` (le plus grand d'abord). |
| `--max-rules N` | Arrête la complétion après N règles créées ; 200 par défaut (25 avec `--ordered`). |
| `--ordered` | Complétion ordonnée : les équations non orientables (commutativité) sont gardées. |
| `--answers N` | But avec variables : s'arrête après N réponses ; 10 par défaut. |
| `--share` | Parties répétées de la preuve définies une fois comme lemmes. |
| `--why` | En cas d'échec, explique pourquoi la recherche n'a pas trouvé de preuve. |

## 3. Sortie et codes de sortie

Le programme affiche la preuve, puis la chaîne des termes, avec l'axiome et le sens utilisés à chaque
étape, puis les vérifications :

```
proof (3 rewriting steps, 5 terms explored): $((((mul (inv a) (mul a b) ; assoc (inv a) a b) ; mul (inv_g a) b) ; neutre_g b))
  mul (inv a) (mul a b)
  = mul (mul (inv a) a) b   [assoc <-]
  = mul e b   [inv_g ->]
  = b   [neutre_g ->]
faith check: ok
```

Quand la preuve vient du chaînage arrière (but `l = [*]`), la première ligne est
`proof (backward chaining, depth D): …` et il n'y a pas de chaîne. Quand le chaînage arrière échoue,
son message est affiché (`backward chaining: no proof (...)`) avant la recherche par réécriture.

**Messages en cas d'échec.**

| Message | Signification |
|---|---|
| `no proof found (limit of N terms reached)` | La recherche s'est arrêtée sur `--max`. |
| `no proof found (search space exhausted: …)` | Tous les termes d'au plus `--max-size` nœuds atteignables depuis `l` et `r` ont été explorés, sans rencontre. |
| `no proof found (terms nested too deeply)` | Les termes sont devenus trop profonds pour Python. |

Un « non » de la recherche n'est **jamais définitif**. Même quand l'espace de recherche est épuisé,
il peut exister une chaîne de réécriture qui passe par des termes plus grands, ou une preuve qui n'est
pas une chaîne de réécriture. Avec `--complete`, quand la complétion réussit et que toutes les
équations ont servi, le message
`no proof: different normal forms in a complete system, l = r does not follow from the equations`
est définitif : `l = r` n'est pas une conséquence des équations (une preuve qui utilise d'autres axiomes
que des équations peut encore exister).

| Code de sortie | Signification |
|---|---|
| 0 | Preuve trouvée. |
| 1 | Pas de preuve trouvée. |
| 2 | Erreur dans la commande (mauvais nombre d'arguments, variables dans le but avec `r` = `[*]`, etc.). |
| 3 | La preuve n'a pas passé la vérification (ou le script n'a pas pu être écrit). |

## 4. Exemples

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "b" "mul (inv a) (mul a b)"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w"
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "s k k a" "a"
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add (suc (suc zero)) (suc zero)" "suc (suc (suc zero))"
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "f a" "[*]"
python3 equational_search.py axioms_famille.prf "grandparent allan charles" "[*]"
```

Le deuxième exemple démontre `(ab)(b⁻¹a⁻¹) = e` en 5 étapes :

```
  mul (mul a b) (mul (inv b) (inv a))
  = mul a (mul b (mul (inv b) (inv a)))   [assoc ->]
  = mul a (mul (mul b (inv b)) (inv a))   [assoc <-]
  = mul a (mul e (inv a))   [inv_d ->]
  = mul a (inv a)   [neutre_g ->]
  = e   [inv_d ->]
```

Le troisième exemple est le premier avec les côtés inversés : la chaîne utilise `neutre_g <-` (`b`
devient `mul e b`), trouvé par la recherche depuis `r`.

Le quatrième exemple réécrit sous deux lambdas.

Le cinquième exemple calcule avec des combinateurs (`s k k a = a`).

Dans le septième exemple, le chaînage arrière échoue, puis la réécriture trouve `f a = g b = [*]` :

```
backward chaining: no proof (tabling complete: 1 calls, 0 answers, 2 passes)
proof (2 rewriting steps, 4 terms explored): $(((f a ; eq1) ; eq2))
```

Dans le dernier exemple, le chaînage arrière trouve directement la preuve :

```
proof (backward chaining, depth 2): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
```

Avec les sens expansifs, les conséquences classiques des axiomes de groupe sont aussi démontrées :

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv e" "e"
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)"
```

La dernière demande 9 étapes (747 termes explorés, 0,09 s) :

```
  inv (mul a b)
  = mul (inv (mul a b)) e   [neutre_d <-]
  = mul (inv (mul a b)) (mul a (inv a))   [inv_d <-]
  = mul (mul (inv (mul a b)) a) (inv a)   [assoc <-]
  = mul (mul (inv (mul a b)) (mul a e)) (inv a)   [neutre_d <-]
  = mul (mul (inv (mul a b)) (mul a (mul b (inv b)))) (inv a)   [inv_d <-]
  = mul (mul (inv (mul a b)) (mul (mul a b) (inv b))) (inv a)   [assoc <-]
  = mul (mul (mul (inv (mul a b)) (mul a b)) (inv b)) (inv a)   [assoc <-]
  = mul (mul e (inv b)) (inv a)   [inv_g ->]
  = mul (inv b) (inv a)   [neutre_g ->]
```

Un but qui n'est pas vrai dans tout groupe n'est pas démontré :

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a"
```
```
no proof found (limit of 20000 terms reached)
```

## 5. Options

### `--pl CHEMIN`

**Syntaxe.** `--pl CHEMIN_DE_PL`, où `CHEMIN_DE_PL` est une implémentation en C compilée
(`../src/pl-v15`, `../src/pl-v14`, …).

**Quand l'utiliser.** Quand la preuve doit être acceptée par l'implémentation de référence, et pas
seulement par `faith.py` : par exemple avant de publier une preuve ou de l'écrire dans un script.
L'implémentation en C doit d'abord être compilée (`cd ../src && make`, ou
`cc -O2 -DGLOBAL -o pl-v15 pl-v15.c`). Les preuves qui réécrivent sous deux lambdas ne sont pas
acceptées par `pl-v12`, qui ne calcule pas la conclusion d'une instance d'axiome placée sous deux
lambdas ; utiliser `pl-v13` ou une version plus récente.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --pl ../src/pl-v15
```
```
...
faith check: ok
pl-v15 check: ok
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w" --pl ../src/pl-v15
```

### `--trace`

**Syntaxe.** `--trace` (sans valeur).

**Quand l'utiliser.** Pour voir quels termes la recherche atteint, par exemple pour comprendre
pourquoi une preuve n'est pas trouvée. Chaque terme nouveau est affiché avec le côté dont il vient :
`l:` pour la recherche depuis `l`, `r:` pour la recherche depuis `r`. Sur une grande recherche, la
sortie est très longue ; à utiliser avec `--max`.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --trace
```
```
l: mul (mul (inv a) a) b
l: mul e b
l: b
proof (3 rewriting steps, 5 terms explored): ...
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --trace --max 6
```
```
l: mul e (mul a b)
l: mul (mul a b) e
l: mul (mul e a) b
l: mul (mul a e) b
no proof found (limit of 6 terms reached)
```

Aucun sens ordinaire ne s'applique à `mul a b` ni à `mul b a` : seuls les sens expansifs
(section 1) produisent ici des termes.

### `--max N`

**Syntaxe.** `--max N`, où N est un entier positif : le nombre maximal de termes explorés (des deux
côtés ensemble). La valeur par défaut est 20000.

**Quand l'utiliser.** Pour borner le temps et la mémoire de la recherche quand les équations
engendrent beaucoup de termes, par exemple l'associativité avec de longs produits. L'augmenter quand
le message est `limit of N terms reached` et qu'on pense qu'une chaîne plus longue existe.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --max 3
```
```
no proof found (limit of 3 terms reached)
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max 8
```
```
no proof found (limit of 8 terms reached)
```

Avec la valeur par défaut, ce but est démontré après l'exploration de 10 termes.

### `--max-size N`

**Syntaxe.** `--max-size N`, où N est un entier positif : la taille maximale d'un terme exploré, en
nœuds (chaque symbole, chaque variable, chaque application et chaque lambda compte 1 ; `mul a b` a 5
nœuds). La valeur par défaut est 60.

**Quand l'utiliser.** Pour que la recherche reste finie quand les équations peuvent faire grandir les
termes sans fin (par exemple l'associativité, ou une équation utilisée dans le sens qui agrandit les
termes). La diminuer rend la recherche plus rapide. L'augmenter quand la preuve passe par des termes
plus grands que `l` et que `r`. Elle doit être au moins égale à la taille de `l` et de `r`, sinon la
recherche ne commence même pas.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max-size 15
```
```
no proof found (search space exhausted: 649 terms of at most 15 nodes reachable from l and r)
```

Ici, `l` a 17 nœuds et n'est pas exploré (les 649 termes viennent de `r` = `e`, par expansions) ;
avec `--max-size 17`, la preuve est trouvée.

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --max-size 9
```

### `--write SORTIE.prf`

**Syntaxe.** `--write SORTIE.prf`, où `SORTIE.prf` doit être différent du script d'entrée.

**Quand l'utiliser.** Pour garder la preuve trouvée sous la forme d'un script de logique
démonstrative que l'implémentation en C peut lire. Le fichier de sortie contient le script d'entrée,
puis le but (`$((l) = (r)).`) et sa preuve. Avec `--pl`, le script écrit est revérifié par
l'implémentation en C. Le script n'est écrit que si la preuve a passé la vérification.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (inv a) (mul a b)" "b" --write eq.prf --pl ../src/pl-v15
```
```
...
pl-v15 check: ok
script written: eq.prf (1 proof(s))
pl-v15 check of eq.prf: ok
```

Fin de `eq.prf` :

```
# ---- Proofs found by equational_search.py, goal: mul (inv a) (mul a b) = b ----
$((mul (inv a) (mul a b)) = (b)).
$((((mul (inv a) (mul a b) ; assoc (inv a) a b) ; mul (inv_g a) b) ; neutre_g b)).
```

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "s k k a" "a" --write skk.prf
```

### `--no-expand`

**Syntaxe.** `--no-expand` (sans valeur).

**Ce qu'elle fait.** Seuls les sens ordinaires sont utilisés : un sens dont le côté source est une
variable seule, ou dont le côté cible a une variable absente du côté source, n'est pas utilisé (voir
la section 1). C'était le comportement de la première version du programme.

**Quand l'utiliser.** Quand on sait que le but n'a besoin d'aucune expansion (un calcul, une mise en
forme normale) : l'espace de recherche est alors beaucoup plus petit, et un échec est atteint plus
vite, souvent avec « search space exhausted ». Sans elle, un but qui n'a besoin d'aucune expansion est
trouvé avec la même preuve et le même nombre de termes, puisque les expansions viennent en dernier.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a" --no-expand
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --no-expand
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
```

### `--breadth`

**Syntaxe.** `--breadth` (sans valeur).

**Ce qu'elle fait.** La recherche est en largeur, niveau par niveau : le côté dont la frontière (les
termes atteints au dernier niveau) est la plus petite développe un niveau entier ; quand les deux
recherches se rejoignent, le niveau est terminé et la rencontre du moins d'étapes au total est gardée.
La chaîne trouvée a donc le moins d'étapes de réécriture possible (parmi les chaînes passant par des
termes d'au plus `--max-size` nœuds).

**Quand l'utiliser.** Quand la longueur de la chaîne compte. Elle est beaucoup plus coûteuse avec les
expansions, qui sont alors toutes essayées à chaque niveau : `inv (inv a) = a` explore 316 termes
(97 par défaut), `mul (mul a b) (mul (inv b) (inv a)) = e` 10041 termes (10 par défaut), et
`inv (mul a b) = mul (inv b) (inv a)` n'est pas trouvé en 200000 termes (747 par défaut). Avec
`--no-expand`, elle donne les mêmes résultats que la recherche par défaut sur les exemples de la
section 4.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a" --breadth
```
```
proof (5 rewriting steps, 316 terms explored): ...
```

### `--complete`

**Syntaxe.** `--complete` (sans valeur). `--precedence` et `--max-rules` l'impliquent.

**Ce qu'elle fait.** Avant toute recherche, le programme lance une **complétion de Knuth-Bendix** des
équations :

- Seules les équations *du premier ordre* sont utilisées : symboles appliqués à des arguments,
  variables jamais appliquées, ni lambda ni `[*]` (par exemple `ss ^x ^y ^z (s x y z = x z (y z))`
  n'est pas du premier ordre : `x` est appliqué). Les autres sont listées dans
  `equations not used by completion (not first-order): …`.
- Chaque équation est orientée en une règle `L -> R` avec `L > R` pour l'**ordre lexicographique sur
  les chemins** (LPO) défini par une précédence sur les symboles (voir `--precedence`), ce qui garantit
  que la réécriture termine.
- Les *paires critiques* (chevauchements de deux règles) sont calculées ; chacune, mise en forme
  normale, qui n'est pas triviale devient une nouvelle règle ; une règle dont le côté gauche se réécrit
  par une règle plus récente redevient une équation, et les côtés droits sont gardés en forme normale.
- Quand il ne reste aucune paire critique, le système est **complet** (terminant et confluent) : deux
  termes sont égaux par les équations si et seulement s'ils ont la même forme normale.

Chaque règle créée est un **lemme démontré** `& kbN (^v0 ^v1 (preuve))` : sa preuve est une chaîne
`$(s ; p1 ; …)` d'instances d'axiomes et de lemmes précédents placées dans leur contexte, vérifiée par
faith à la création du lemme (un axiome qui n'a pas besoin de preuve garde son nom, par exemple
`assoc`). La preuve du but utilise ces lemmes ; leurs définitions sont affichées (`lemmas used (N):`),
vérifiées de nouveau avec la preuve, et écrites avant elle par `--write`.

La sortie commence par le résultat de la complétion, la précédence et les règles :

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --complete --pl ../src/pl-v15
```
```
completion: complete system of 10 rules, 93 critical pairs processed, 12 rules made
precedence: inv > mul > e > a > b
  neutre_g: mul e ?0 -> ?0
  neutre_d: mul ?0 e -> ?0
  inv_g: mul (inv ?0) ?0 -> e
  kb1: inv e -> e
  inv_d: mul ?0 (inv ?0) -> e
  assoc: mul (mul ?0 ?1) ?2 -> mul ?0 (mul ?1 ?2)
  kb2: mul (inv ?0) (mul ?0 ?1) -> ?1
  kb3: inv (inv ?0) -> ?0
  kb4: mul ?1 (mul (inv ?1) ?0) -> ?0
  kb7: inv (mul ?0 ?1) -> mul (inv ?1) (inv ?0)
lemmas used (4):
& kb2 (^v0 ^v1 ($((((mul (inv v0) (mul v0 v1) ; assoc (inv v0) v0 v1) ; mul (inv_g v0) v1) ; neutre_g v1)))).
& kb5 (^v0 ^v1 ($(((mul v0 (mul v1 (inv (mul v0 v1))) ; assoc v0 v1 (inv (mul v0 v1))) ; inv_d (mul v0 v1))))).
& kb6 (^v0 ^v1 ($((((mul v0 (inv (mul v1 v0)) ; kb2 v1 (mul v0 (inv (mul v1 v0)))) ; mul (inv v1) (kb5 v1 v0)) ; neutre_d (inv v1))))).
& kb7 (^v0 ^v1 ($(((inv (mul v0 v1) ; kb2 v1 (inv (mul v0 v1))) ; mul (inv v1) (kb6 v1 v0))))).
proof (completion, normal form mul (inv b) (inv a), 1 rewriting steps): $((inv (mul a b) ; kb7 a b))
  inv (mul a b)
  = mul (inv b) (inv a)   [kb7 ->]
faith check: ok
pl-v15 check: ok
```

Ce sont les 10 règles du système complet classique des groupes (en 0,04 s). `kb5` et `kb6` sont des
lemmes intermédiaires, utilisés par la preuve de `kb7` et qui ne sont plus des règles.

**Résultats.**

| Résultat de la complétion | Formes normales de `l` et `r` | Issue |
|---|---|---|
| système complet | égales | preuve `$(l ; … ; r)` : réécriture de `l` jusqu'à la forme normale, puis retour à `r` |
| système complet | différentes | `no proof: different normal forms in a complete system, …` (code de sortie 1) : **définitif** si toutes les équations ont servi ; sinon la recherche continue |
| échec (`equation that cannot be oriented: …`, `limit of N rules reached`, `limit of N critical pairs reached`) | égales | preuve (les règles trouvées sont démontrées et terminent) |
| échec | différentes | `incomplete system: rewriting search with the rules` : la recherche de la section 1 continue, avec les règles démontrées comme équations en plus |

Quand le but n'est pas du premier ordre, la recherche continue avec les règles comme équations en plus.

**Quand l'utiliser.** Pour les théories équationnelles qui ont un système complet pour la LPO (groupes,
monoïdes, addition de Peano avec `add` définie par récurrence sur son premier argument, …) : les buts
sont alors décidés aussitôt, avec un « non » définitif, et les lemmes trouvés sont réutilisables. Elle
est moins utile pour les théories avec commutativité (`plus x y = plus y x` ne peut être orientée par
aucune LPO : utiliser `--ordered`), ou dont la complétion ne termine pas.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a b" "mul b a" --complete
```
```
...
normal forms: mul a b and mul b a
no proof: different normal forms in a complete system, l = r does not follow from the equations
```

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add (suc zero) (suc zero)" "add zero (suc (suc zero))" --complete
```
```
completion: complete system of 4 rules, 4 critical pairs processed, 4 rules made
precedence: f > g > k > add > suc > zero > a > b
equations not used by completion (not first-order): ss, eq2
...
```

```
python3 equational_search.py ../tests/scripts/axioms_commutatif.prf "plus a zero" "a" --complete
```
```
completion: failed (equation that cannot be oriented: plus ?0 ?1 = plus ?1 ?0)
precedence: plus > zero > a
  zg: plus zero ?0 -> ?0
normal forms: plus a zero and a
incomplete system: rewriting search with the rules
proof (2 rewriting steps, 4 terms explored): $(((plus a zero ; com a zero) ; zg a))
...
```

### `--precedence S1,S2,…`

**Syntaxe.** `--precedence S1,S2,…` : des symboles séparés par des virgules, sans espace, le plus grand
d'abord. Elle implique `--complete`.

**Ce qu'elle fait.** Elle fixe la précédence de la LPO : les symboles donnés sont plus grands que tous
les autres, dans l'ordre donné. Les autres symboles suivent dans l'ordre par défaut : d'abord chaque
axiome `L = R` est orienté comme il est écrit (le symbole de tête de `L` est rendu plus grand que les
autres symboles de `R`, ce qui assure `L > R`), puis, entre symboles sans une telle contrainte, les
symboles unaires d'abord, puis les symboles d'arité plus grande, les constantes en dernier (et, à rang
égal, dans l'ordre de première apparition).

**Quand l'utiliser.** Quand la précédence par défaut fait échouer la complétion ou l'empêche de
terminer. La précédence décide des règles créées : avec `mul` plus grand que `inv`, l'équation
`inv (mul x y) = mul (inv y) (inv x)` ne peut pas être orientée et la complétion des axiomes de groupe
échoue.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --precedence mul,inv,e
```
```
completion: failed (equation that cannot be oriented: inv (mul ?3 ?2) = mul (inv ?2) (inv ?3))
precedence: mul > inv > e > a > b
...
```

La recherche trouve alors une preuve avec les lemmes déjà démontrés.

### `--max-rules N`

**Syntaxe.** `--max-rules N`, où N est un entier positif ; 200 par défaut, 25 avec `--ordered`. Elle implique `--complete`.

**Ce qu'elle fait.** La complétion s'arrête après N règles créées (`limit of N rules reached`). Le
nombre de paires critiques traitées est borné par `--max` (20000 par défaut).

**Quand l'utiliser.** Quand la complétion ne termine pas, pour borner le temps : par exemple
`f (g (f x)) = g (f x)` crée les règles `f (g^n (f x)) -> g^n (f x)` pour tout n.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_divergent.prf "f (g (f a))" "g (f a)" --max-rules 5
```
```
completion: failed (limit of 5 rules reached)
precedence: f > g > a
  d: f (g (f ?0)) -> g (f ?0)
  kb1: f (g (g (f ?0))) -> g (g (f ?0))
...
proof (completion, normal form g (f a), 1 rewriting steps): $((f (g (f a)) ; d a))
```

### `--ordered`

**Syntaxe.** `--ordered` (sans valeur). Implique `--complete`.

**Ce qu'elle fait.** **Complétion ordonnée** (dite aussi *unfailing*) : une équation qui ne peut pas être
orientée, comme la commutativité `plus x y = plus y x`, ne fait plus échouer la complétion. Elle est
gardée comme **équation** (affichée `L = R   (ordered)`), démontrée comme les règles (`& kbN (...)` ou le
nom de l'axiome), et utilisée dans les deux sens, mais seulement sur les instances qui décroissent pour la
LPO (*réécriture ordonnée* : `plus a b -> plus b a` quand `plus a b > plus b a`). Les paires critiques sont
calculées aussi avec les équations (dans les deux sens, seulement pour les chevauchements où les deux
étapes peuvent décroître). Une nouvelle règle ou équation **joignable sur les termes clos** n'est pas
gardée : pour chaque ordre entre les valeurs de ses variables (égalités comprises, 4 variables au plus),
les variables sont comparées selon cet ordre dans la LPO et les deux côtés se réécrivent en un même terme.

Quand il ne reste aucune paire critique, le système est **complet sur les termes clos** : deux termes clos
sont égaux par les équations si et seulement s'ils ont la même forme normale (la LPO compare tous les
couples de termes clos). Un but `l = r` sans variable est alors décidé comme avec `--complete` : même
forme normale, preuve ; formes normales différentes, « non » définitif (code de sortie 1). Une équation
dont les deux côtés n'ont pas les mêmes variables ne peut pas servir sur toutes les instances closes : le
système n'est alors pas décisif (`not decisive: …`). Pour les buts avec variables (section 5b), les
équations sont des étapes de surréduction dans les deux sens, et seules les règles normalisent les termes.

**Quand l'utiliser.** Pour les théories avec commutativité (monoïdes commutatifs, par exemple) :
`--complete` y échoue (`equation that cannot be oriented`). La complétion ordonnée de
l'associativité et de la commutativité garde `assoc` comme règle et deux équations, la commutativité et
la commutativité à gauche `x (y z) = y (x z)` : les formes normales sont alors des sommes triées selon la
précédence.

**Limites.** La complétion ordonnée ne termine pas toujours, même quand `--complete` échouerait vite :
pour les groupes abéliens, elle crée sans fin les règles `x (y (inv x)) -> y`, `x (y (z (inv x))) -> y z`,
… (des formes normales égales donnent quand même une preuve, sinon la recherche continue avec les règles et
équations démontrées). C'est pourquoi, avec `--ordered`, `--max-rules` vaut 25 par défaut (au lieu de
200) : le groupe abélien s'arrête après 0,1 s ; avec 200 règles, il prendrait bien plus d'une minute. Le
test de joignabilité close est coûteux (environ 1,2 s pour un monoïde commutatif) : pour de petits buts,
la recherche sans `--ordered` est plus rapide (0,05 s) ; `--ordered` est rentable quand le but est gros
(sommes de 7 termes ou plus, que la recherche ne trouve pas dans sa limite) ou quand on veut un « non »
définitif.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus (plus a zero) (plus b a)" "plus a (plus a b)" --ordered --pl ../src/pl-v15
```
```
completion: ground complete system of 3 rules and 3 equations (ordered completion), 104 critical pairs processed, 6 rules and equations made
precedence: plus > zero > a > b
  zero_g: plus zero ?0 -> ?0
  kb1: plus ?0 zero -> ?0
  assoc: plus (plus ?0 ?1) ?2 -> plus ?0 (plus ?1 ?2)
  com: plus ?0 ?1 = plus ?1 ?0   (ordered)
  kb2: plus ?0 (plus ?1 ?2) = plus ?2 (plus ?0 ?1)   (ordered)
  kb3: plus ?0 (plus ?1 ?2) = plus ?1 (plus ?0 ?2)   (ordered)
lemmas used (1):
& kb2 (^v0 ^v1 ^v2 ($(((plus v0 (plus v1 v2) ; assoc v0 v1 v2) ; com (plus v0 v1) v2)))).
proof (completion, normal form plus b (plus a a), 4 rewriting steps): ...
faith check: ok
pl-v15 check: ok
```

```
python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus a b" "plus a c" --ordered
```
```
...
normal forms: plus b a and plus c a
no proof: different normal forms in a ground complete system, l = r does not follow from the equations
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe_abelien.prf "inv (mul a b)" "mul (inv a) (inv b)" --ordered --max-rules 20
```
```
completion: failed (limit of 20 rules reached)
...
proof (3 rewriting steps, 9 terms explored): $((((inv (mul a b) ; inv (kb16 b a)) ; kb6 (mul (inv b) (inv a))) ; com (inv a) (inv b)))
```

### `--simp`

Simplifie d'abord les deux côtés avec les équations orientées par la LPO ([simp_fr.md](simp_fr.md)) ;
formes normales égales : preuve aussitôt, sinon la recherche (ou `--complete`) travaille sur le but simplifié et
la preuve du but d'origine est recollée : `$(l ; étapes ; (preuve de l' = r') ; étapes à l'envers jusqu'à r)`.
Buts clos du premier ordre seulement. `inv (inv (mul e a)) = mul a e --simp` : 97 termes explorés au lieu de 116.

### `--share`

**Syntaxe.** `--share` (sans valeur).

**Ce qu'elle fait.** Comme avec `backward_chaining.py --share`, les parties de la preuve qui seraient écrites
plusieurs fois sont définies une fois comme lemmes `& lemma1 (...).` et remplacées par leur nom. Dans une
chaîne de réécriture, les parties répétées sont surtout des termes du contexte, réécrits à chaque étape :
un terme est aussi une preuve (de lui-même), on peut donc le nommer comme une sous-preuve. Seul ce qui
raccourcit le texte est nommé (en comptant la définition) ; les définitions sont affichées, puis
`sharing: N lemma(s), X characters instead of Y` et la preuve avec les noms (`proof with shared
sub-proofs: …`), vérifiée par faith et pl avec les définitions, et écrite par `--write` après les lemmes de
la complétion. Aussi pour les buts avec variables (les noms sont partagés entre les réponses).

**Quand l'utiliser.** Pour les longues preuves dont les étapes répètent de grands contextes (complétion
ordonnée, sommes). Le gain est plus faible que pour le chaînage arrière (environ 10 %) : l'essentiel du
texte est dans les contextes, qui diffèrent d'une étape à l'autre. Si rien ne vaut d'être nommé, le
message est `sharing: no repeated sub-proof worth naming` et la preuve est inchangée.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_monoide_commutatif.prf "plus (plus a (plus b c)) (plus (plus d e) (plus a b))" "plus (plus b a) (plus (plus e d) (plus (plus c b) a))" --ordered --share
```
```
...
& lemma1 (plus (plus c b) a).
& lemma2 (plus (plus d e) (plus a b)).
sharing: 2 lemma(s), 1215 characters instead of 1366
proof with shared sub-proofs: $(((((((((((((((((((((((((((plus (plus a (plus b c)) lemma2 ; assoc a (plus b c) lemma2) ; ...
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul (mul a ?x) ?y" "b" --complete --answers 3 --share
```

### `--why`

**Syntaxe.** `--why` (sans valeur).

**Ce qu'elle fait.** Quand la recherche par réécriture ne trouve pas de preuve, une explication est
affichée (`why:`, 200 lignes au plus) :

- le nombre de termes atteints depuis `l` et depuis `r`, et les 8 plus petits de chaque côté ;
- les deux termes les plus proches, un de chaque côté (parmi les 200 plus petits de chaque côté), avec le
  nombre de nœuds qui diffèrent : souvent, l'étape qui manque est entre eux ;
- le nombre de réécritures non explorées parce que le terme dépassait `--max-size` ;
- avec `--no-expand`, les sens expansifs non utilisés ; sinon, les valeurs essayées pour les variables qui
  n'apparaissent que dans la cible d'un sens (prises dans `l` et `r` : section 1) ;
- les définitions du script qui ne sont pas des équations (sans `=`, ou triviales).

**Quand l'utiliser.** Pour voir pourquoi un but n'est pas démontré : un sens manquant (`--no-expand`), un
`--max-size` trop petit, une valeur d'une variable en plus qui n'est ni dans `l` ni dans `r`, ou un axiome
qui manque.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv a)" "a" --no-expand --why
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
why:
  terms reached from l: 1 (all listed)
    inv (inv a)
  terms reached from r: 1 (all listed)
    a
  closest terms (among the 200 smallest of each side, 6 nodes differ):
    from l: inv (inv a)
    from r: a
  expansive directions not used (--no-expand): neutre_g <-, neutre_d <-, inv_g <-, inv_d <-
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul a (mul b (mul a b))" "e" --why --max-size 9 --max 3000
```
```
no proof found (search space exhausted: 23 terms of at most 9 nodes reachable from l and r)
why:
  terms reached from l: 1 (all listed)
    mul a (mul b (mul a b))
  terms reached from r: 22
    e
    ...
  rewritings not explored (terms larger than --max-size 9): 494
  values tried for the variables only in the target of a direction: a, b, e, mul a b, mul b (mul a b), mul a (mul b (mul a b))
```

### Scripts écrits comme bibliothèque

Un script écrit par `--write` (le script d'entrée, puis les lemmes `kbN` de la complétion ou `lemmaN` de
`--share`, puis les buts et leurs preuves) peut être redonné en entrée : chaque définition dont la
conclusion est une égalité est une équation pour la recherche, lemmes compris (leur conclusion est
calculée par faith) ; les lemmes démontrés une fois sont donc réutilisés comme des axiomes. Les nouveaux
lemmes de la complétion prennent d'autres noms. De même pour les faits écrits par
`forward_chaining.py --dump` (comme clauses, pour les buts `l = [*]`).

```
python3 equational_search.py ../tests/expected/equational_search/kb_ecrit.prf "mul (inv (inv a)) (inv (inv b))" "mul a b"
```
```
proof (2 rewriting steps, 5 terms explored): $(((mul (inv (inv a)) (inv (inv b)) ; mul (kb3 a) (inv (inv b))) ; mul a (kb3 b)))
  mul (inv (inv a)) (inv (inv b))
  = mul a (inv (inv b))   [kb3 <-]
  = mul a b   [kb3 <-]
faith check: ok
```

Le lemme `kb3` (`inv (inv x) = x`), démontré par un `--complete --write` précédent, est utilisé directement.

## 5b. Buts avec variables

**Syntaxe.** Les variables s'écrivent `?x`, `?y`, … dans `l`, dans `r` ou dans les deux (un nom utilisé
des deux côtés est la même variable), par exemple `"mul ?x a" "e"`. `l` et `r` doivent alors être des
termes du premier ordre (symboles appliqués à des arguments, sans lambda) ; `r` ne peut pas être `[*]`
(pour les buts `l = [*]` avec variables, utiliser `backward_chaining.py` ou `forward_chaining.py` : le
message est `goal variables with r = [*]: use backward_chaining.py or forward_chaining.py`, code de
sortie 2).

**Ce qu'elle fait.** Le programme cherche des valeurs des variables qui rendent `l = r` démontrable, par
**surréduction** (*narrowing*) : un état est une paire de termes `s = t` (au départ `l = r`) ; une étape
unifie un sous-terme de `s` ou de `t` (en position d'argument, pas une variable) avec le côté gauche
d'une règle, le remplace par le côté droit et applique l'unificateur à tout l'état, ce qui peut donner
des valeurs aux variables du but ; une réponse est trouvée quand `s` et `t` s'unifient. Les états sont
explorés meilleur d'abord (les plus petits termes et le moins d'étapes d'abord). Les règles sont :

- avec `--complete`, les règles de la complétion (section 5, `--complete`) ; quand la complétion
  réussit, la surréduction est **normalisante** : chaque terme est mis en forme normale, et un état ou
  une réponse dont une valeur d'une variable du but n'est pas en forme normale est écarté (les valeurs
  en forme normale suffisent : les autres leur sont égales) ; une réponse qui est une instance d'une
  autre (à normalisation près) est aussi écartée ;
- sinon, les sens ordinaires des équations (`->` et `<-`, section 1) ; les réponses sont alors souvent
  redondantes (`x = e`, `x = mul e e`, …).

Chaque réponse est affichée comme dans `backward_chaining.py`, avec sa preuve (les étapes de
surréduction, instanciées par la réponse), vérifiée par faith et, avec `--pl`, par pl. Une variable qui
reste libre est affichée `_1`, `_2`, … : toute valeur est une solution, et la preuve est donnée pour
`[*]`. La liste se termine par `N answer(s), list possibly incomplete (…)` ; la recherche s'arrête après
`--answers N` réponses (10 par défaut), après `--max` états (2000 par défaut pour la surréduction) ou
quand il ne reste aucun état. La liste n'est jamais donnée pour complète. Avec `--write`, chaque réponse
et sa preuve sont écrites (après les lemmes de la complétion).

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul ?x a" "e" --complete --pl ../src/pl-v15
```
```
completion: complete system of 10 rules, 93 critical pairs processed, 12 rules made
...
answer 1: mul (inv a) a = e   (x = inv a)
proof (narrowing, 1 rewriting steps): $((mul (inv a) a ; inv_g a))
faith check: ok
pl-v15 check: ok
1 answer(s), list possibly incomplete (search space exhausted: 29 states with terms of at most 60 nodes)
```

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "mul ?x ?y" "e" --complete
```
```
...
answer 1: mul (inv _1) _1 = e   (x = inv _1, y = _1)
(_1: any value; proof given for [*])
proof (narrowing, 1 rewriting steps): $((mul (inv [*]) [*] ; inv_g [*]))
...
1 answer(s), list possibly incomplete (limit of 2000 states reached)
```

Les réponses `x = e, y = e` et `x = _1, y = inv _1`, trouvées d'abord, sont des instances de celle-ci (à
normalisation près : `inv (inv _1)` est `_1`) et sont écartées.

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add ?x ?y" "suc (suc zero)" --complete
```
```
...
answer 1: add zero (suc (suc zero)) = suc (suc zero)   (x = zero, y = suc (suc zero))
...
answer 2: add (suc zero) (suc zero) = suc (suc zero)   (x = suc zero, y = suc zero)
...
answer 3: add (suc (suc zero)) zero = suc (suc zero)   (x = suc (suc zero), y = zero)
...
3 answer(s), list possibly incomplete (search space exhausted: 56 states with terms of at most 60 nodes)
```

Sans `--complete`, `add ?x (suc zero) = suc (suc zero)` donne `x = suc zero`, puis
`x = suc (add zero zero)`, `x = suc (add zero (add zero zero))`, … : des valeurs égales, pas en forme
normale.

**Limites.** Une réponse qui n'est une instance d'une autre que par les équations (par exemple
`x = mul (inv a) (inv _1), y = mul _1 b` et `x = inv _1, y = mul _1 (mul (inv a) b)` pour
`mul (mul a ?x) ?y = b`) n'est pas reconnue comme telle : seules les instances par filtrage, puis
normalisation, sont écartées. La surréduction peut ne pas finir (`inv ?x = a` : valeurs `mul _1 _2`, …,
jamais des réponses) : la limite `--max` l'arrête alors.

### `--answers N`

**Syntaxe.** `--answers N`, où N est un entier positif ; 10 par défaut.

**Ce qu'elle fait.** Pour un but avec variables, la recherche s'arrête après N réponses
(`limit of N answers reached`).

**Exemples.**

```
python3 equational_search.py ../tests/scripts/axioms_combinateurs.prf "add ?x (suc zero)" "suc (suc zero)" --answers 3
```

## 6. Choisir un programme de recherche

| But | Programme |
|---|---|
| `l = [*]` (ou `l = V`) à partir de clauses de Horn, gardées ou de valeur | `backward_chaining.py` ou `forward_chaining.py` (aussi essayé d'abord par `equational_search.py`). |
| `l = r` entre deux termes, à partir d'équations `L = R` | `equational_search.py`. |
| `l = r` entre termes clos, à partir d'équations closes (décision, « non » définitif) | `congruence_closure.py` ([congruence_closure_fr.md](congruence_closure_fr.md)). |
| But `l = [*]` avec variables (`?x`) | `backward_chaining.py` ou `forward_chaining.py`. |
| But `l = r` avec variables, à partir d'équations | `equational_search.py` (surréduction, avec `--complete` si possible). |
| Pas sûr, ou laisser le programme choisir | `prove.py` choisit le programme et les options (`--term-depth`, `--exclude`, …) d'après les axiomes et le but, et en essaie plusieurs à la suite ([prove_fr.md](prove_fr.md)). |

## 7. Appeler la recherche depuis Python

La fonction `recherche_preuve(fichier, l, r, opts)` fait ce que fait la ligne de commande, affiche la
même sortie et renvoie un résultat utilisable par un autre programme, par exemple pour essayer une autre
recherche quand celle-ci échoue :

```python
import equational_search as es
res = es.recherche_preuve('../tests/scripts/axioms_groupe.prf', 'mul a b', 'mul b a', {'complete': True})
print(res.code, res.etat, res.preuve)
```

`opts` donne les options par leurs noms internes (ceux de `options_defaut()` ; `'complete': True` est `--complete`), les
autres gardent leur valeur par défaut. Le résultat (classe `Resultat` de `backward_chaining.py`, la même pour
les trois programmes) contient :

| Champ | Contenu |
|---|---|
| `code` | code de sortie de la ligne de commande : 0 preuve(s) trouvée(s) et vérifiée(s), 1 pas de preuve, 2 but ou options non traités, 3 une vérification a échoué |
| `etat` | `'proof'`, `'no'` (non définitif), `'not_found'` (pas définitif), `'not_handled'` ou `'check_failed'` |
| `info` | message de la recherche (limite atteinte, tabulation ou saturation complète, …) |
| `preuves` | liste de `(commentaire, l, r, preuve)`, une par réponse pour un but à variables ; `preuve` : la première |
| `lemmes` | définitions utilisées par les preuves (`--share`, lemmes de la complétion) |
| `ignores` | axiomes que la méthode n'utilise pas : un non définitif ne vaut que pour les autres axiomes |

Pour masquer la sortie, la rediriger (`contextlib.redirect_stdout`). Exemple avec les trois programmes :
`tests/scripts/recherche_preuve.py`.
