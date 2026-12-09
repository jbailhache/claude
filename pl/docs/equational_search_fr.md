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
équation `L = R`, de variables `x1 … xn`. Exemples (`tests/scripts/groupe.prf`, un groupe) :

```
& assoc ^x ^y ^z (mul (mul x y) z = mul x (mul y z)).
& neutre_g ^x (mul e x = x).
& inv_g ^x (mul (inv x) x = e).
```

**Étapes de réécriture.** Une équation peut être utilisée de gauche à droite (`->`) ou de droite à
gauche (`<-`). Une étape remplace un sous-terme du terme courant par l'autre côté d'une instance de
l'équation. Le sous-terme peut être n'importe où dans le terme, y compris sous une lambda. Les termes
sont gardés en forme normale β et comparés à βη près.

**Restrictions.** Un sens d'une équation n'est utilisé que si :
- son côté source n'est pas une variable seule (`neutre_g` n'est jamais utilisé comme
  `x -> mul e x` à partir d'un terme quelconque), et
- toutes les variables de son côté cible apparaissent dans son côté source.

Le sens `<-` de `neutre_g` (`x` devient `mul e x`) n'est donc jamais appliqué à `l`. Il peut pourtant
apparaître dans une preuve, parce que la recherche réécrit aussi `r` vers `l` (voir le troisième
exemple de la section 4).

**Recherche.** La recherche est en largeur et bidirectionnelle : depuis `l` et depuis `r` en même
temps, jusqu'à atteindre un terme des deux côtés. Les chaînes de peu d'étapes sont donc trouvées en
premier.

**Preuve.** La preuve a la forme `$(l ; p1 ; … ; pk)`, où chaque `pi` est une instance `A t1 … tn`
d'un axiome placée dans son contexte (congruence). La transitivité généralisée `;` enchaîne les étapes
dans les deux sens.

**Buts `l = [*]`.** Quand `r` est `[*]`, le chaînage arrière (comme dans `backward_chaining.py`) est
essayé d'abord ; la réécriture n'est utilisée qu'en cas d'échec.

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

Les variables dans le but (`?x`) ne sont pas traitées : `l` et `r` doivent être des termes clos (ils
peuvent contenir des lambdas).

Les options peuvent être placées n'importe où sur la ligne de commande. Une option qui prend une
valeur (`--max N`) prend l'argument suivant. Une option inconnue n'est pas refusée mais lue comme un
argument, ce qui donne le message d'utilisation.

| Option | Description courte |
|---|---|
| `--pl CHEMIN` | Vérifie aussi la preuve avec l'implémentation en C. |
| `--trace` | Affiche chaque terme nouveau atteint, depuis `l` ou depuis `r`. |
| `--max N` | S'arrête après N termes explorés ; 20000 par défaut. |
| `--max-size N` | N'explore pas les termes de plus de N nœuds ; 60 par défaut. |
| `--write SORTIE.prf` | Écrit le script suivi du but et de sa preuve. |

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

Un « non » n'est **jamais définitif**. Même quand l'espace de recherche est épuisé, il peut exister
une chaîne de réécriture qui passe par des termes plus grands, ou une preuve qui n'est pas une chaîne
de réécriture.

| Code de sortie | Signification |
|---|---|
| 0 | Preuve trouvée. |
| 1 | Pas de preuve trouvée. |
| 2 | Erreur dans la commande (mauvais nombre d'arguments, variables dans le but, etc.). |
| 3 | La preuve n'a pas passé la vérification (ou le script n'a pas pu être écrit). |

## 4. Exemples

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b"
python3 equational_search.py ../tests/scripts/groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e"
python3 equational_search.py ../tests/scripts/groupe.prf "b" "mul (inv a) (mul a b)"
python3 equational_search.py ../tests/scripts/groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w"
python3 equational_search.py ../tests/scripts/combinateurs.prf "s k k a" "a"
python3 equational_search.py ../tests/scripts/combinateurs.prf "add (suc (suc zero)) (suc zero)" "suc (suc (suc zero))"
python3 equational_search.py ../tests/scripts/combinateurs.prf "f a" "[*]"
python3 equational_search.py famille.prf "grandparent allan charles" "[*]"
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

Un but qui n'est pas vrai dans tout groupe n'est pas démontré :

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a"
```
```
no proof found (search space exhausted: 2 terms of at most 60 nodes reachable from l and r)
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
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --pl ../src/pl-v15
```
```
...
faith check: ok
pl-v15 check: ok
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "^y ^w (mul (inv y) (mul y w))" "^y ^w w" --pl ../src/pl-v15
```

### `--trace`

**Syntaxe.** `--trace` (sans valeur).

**Quand l'utiliser.** Pour voir quels termes la recherche atteint, par exemple pour comprendre
pourquoi une preuve n'est pas trouvée. Chaque terme nouveau est affiché avec le côté dont il vient :
`l:` pour la recherche depuis `l`, `r:` pour la recherche depuis `r`. Sur une grande recherche, la
sortie est très longue ; à utiliser avec `--max`.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --trace
```
```
l: mul (mul (inv a) a) b
l: mul e b
l: b
proof (3 rewriting steps, 5 terms explored): ...
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a" --trace
```

Aucun terme n'est affiché : aucune équation ne s'applique à `mul a b` ni à `mul b a`, dans aucun
sens, compte tenu des restrictions de la section 1.

### `--max N`

**Syntaxe.** `--max N`, où N est un entier positif : le nombre maximal de termes explorés (des deux
côtés ensemble). La valeur par défaut est 20000.

**Quand l'utiliser.** Pour borner le temps et la mémoire de la recherche quand les équations
engendrent beaucoup de termes, par exemple l'associativité avec de longs produits. L'augmenter quand
le message est `limit of N terms reached` et qu'on pense qu'une chaîne plus longue existe.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --max 3
```
```
no proof found (limit of 3 terms reached)
```

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max 8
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
python3 equational_search.py ../tests/scripts/groupe.prf "mul (mul a b) (mul (inv b) (inv a))" "e" --max-size 15
```
```
no proof found (search space exhausted: 2 terms of at most 15 nodes reachable from l and r)
```

Ici, `l` a 17 nœuds et n'est pas exploré ; avec `--max-size 17`, la preuve est trouvée.

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul a b" "mul b a" --max-size 9
```

### `--write SORTIE.prf`

**Syntaxe.** `--write SORTIE.prf`, où `SORTIE.prf` doit être différent du script d'entrée.

**Quand l'utiliser.** Pour garder la preuve trouvée sous la forme d'un script de logique
démonstrative que l'implémentation en C peut lire. Le fichier de sortie contient le script d'entrée,
puis le but (`$((l) = (r)).`) et sa preuve. Avec `--pl`, le script écrit est revérifié par
l'implémentation en C. Le script n'est écrit que si la preuve a passé la vérification.

**Exemples.**

```
python3 equational_search.py ../tests/scripts/groupe.prf "mul (inv a) (mul a b)" "b" --write eq.prf --pl ../src/pl-v15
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
python3 equational_search.py ../tests/scripts/combinateurs.prf "s k k a" "a" --write skk.prf
```

## 6. Choisir un programme de recherche

| But | Programme |
|---|---|
| `l = [*]` (ou `l = V`) à partir de clauses de Horn, gardées ou de valeur | `backward_chaining.py` ou `forward_chaining.py` (aussi essayé d'abord par `equational_search.py`). |
| `l = r` entre deux termes, à partir d'équations `L = R` | `equational_search.py`. |
| But avec variables (`?x`) | `backward_chaining.py` ou `forward_chaining.py`. |
