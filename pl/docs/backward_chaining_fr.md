# backward_chaining.py — guide d'utilisation

*Version anglaise : [backward_chaining.md](backward_chaining.md). Voir aussi
[forward_chaining_fr.md](forward_chaining_fr.md) et [equational_search_fr.md](equational_search_fr.md).*

`python/backward_chaining.py` cherche automatiquement une preuve d'un but `l = r` à partir des axiomes
d'un script de logique démonstrative, par **chaînage arrière**. Il part du but, cherche un axiome
dont la conclusion lui correspond, puis cherche des preuves des prémisses de cet axiome, et ainsi de
suite.

Par défaut, la recherche utilise la **tabulation**. Chaque sous-but (un « appel ») est évalué une
seule fois, et ses réponses sont gardées dans une table et réutilisées. La recherche est répétée par
passes jusqu'à ce que les tables ne changent plus. Grâce à la tabulation, la recherche se termine sur
les axiomes récursifs à gauche (`ancestor x y` défini à partir de `ancestor x z`) et, sans symbole de
fonction, elle se termine toujours.

La recherche est extérieure au noyau. Chaque preuve trouvée est une expression de logique
démonstrative, revérifiée par `faith.py` et, avec `--pl`, par l'implémentation en C.

## 1. Axiomes utilisés

Un axiome `& nom (...)` du script est utilisé s'il a l'une de ces formes. Ici, les `Pi` sont les
prémisses et `C` est la conclusion.

| Forme | Exemple |
|---|---|
| Clause de Horn `^x… (P1 (… (Pk C))) = [*]` | `& gp ^x ^y ^z (parent x y (parent y z (grandparent x z)) = [*]).` |
| Fait (clause de Horn sans prémisse) | `& f1 (parent allan brenda = [*]).` |
| Clause gardée `^x… (P1 (… (Pk (C = [*]))))` | `& AK (^a ^b (prop a (prop b (thm (imp a (imp b a)) = [*])))).` |
| Clause de valeur `^x… (P1 (… C)) = V`, avec `V` clos (par exemple `top`) | `& RPA ^p (prop p (imp (imp (imp p bot) bot) p) = top).` |
| Clause à prémisse variable (ordre supérieur) | `& MP ^p ^q (prop p (prop q (imp p q (p q))) = I).` |

Tout autre axiome est signalé par `axiom ignored (...)` et n'est pas utilisé. De même
pour un axiome écrit pour le noyau, avec un terme lambda comme `[*]` dans la clause (`MP (imp [*] = [*])` de
`lob.prf` : ce serait le fait inutile `imp [*]` ; voir le guide de `prove.py`). Exemples de scripts :
`python/axioms_famille.prf`, `tests/scripts/*.prf`, `scripts/axioms_clauses.prf`, `scripts/safe_logic.prf`.

La preuve d'un but `G` par une clause de Horn `A` est `$(Q1 (… G) ; A t…)`, où `Q1, …` sont les
preuves des prémisses et `t…` les valeurs des variables de `A`. Pour une clause gardée, c'est
`$(Q1 (… G) ; A t… ; Q1 (… [*]))`.

## 2. Syntaxe de la commande

Lancer le programme depuis le répertoire `python/` :

```
python3 backward_chaining.py FICHIER.prf "l" ["r"] [options]
```

| Argument | Signification |
|---|---|
| `FICHIER.prf` | Le script qui contient les axiomes. |
| `"l"` | Le côté gauche du but, en syntaxe de logique démonstrative et entre guillemets. Les variables s'écrivent `?x`, `?y`, … (par exemple `"ancestor allan ?x"`). |
| `"r"` | Le côté droit du but (facultatif). Par défaut, c'est `[*]`. Sinon, ce doit être le côté droit `V` d'une clause de valeur (par exemple `top`). |

Les options peuvent être placées n'importe où sur la ligne de commande. Une option qui prend une
valeur (`--max N`) prend l'argument suivant. Attention à l'orthographe : une option inconnue n'est pas
refusée mais lue comme un argument (par exemple comme le côté droit `r`), ce qui donne une erreur
trompeuse.

| Option | Description courte |
|---|---|
| `--pl CHEMIN` | Vérifie aussi chaque preuve avec l'implémentation en C. |
| `--trace` | Affiche chaque appel et chaque réponse. |
| `--max N` | S'arrête après N appels + réponses ; 100000 par défaut. |
| `--shortest` | Donne la preuve la plus courte. |
| `--share` | Définit une seule fois, comme lemme, chaque sous-preuve répétée. |
| `--why` | Après un échec, explique quels sous-buts ont échoué. |
| `--term-depth N` | Généralise les appels et écarte les réponses plus profondes que N. |
| `--exclude S1,S2,…` | Écarte les réponses qui contiennent l'un de ces symboles. |
| `--write SORTIE.prf` | Écrit le script suivi du but et de sa preuve. |
| `--library LIB.prf`, `--lemma NOM`, `--generalize C1,…` | Lit une bibliothèque de lemmes après le script ; garde la preuve trouvée comme lemme ([library_fr.md](library_fr.md)). |
| `--forward P1,P2,… [--forward-max N]` | Sature d'abord ces prédicats par chaînage avant, puis consulte leurs appels. |
| `--id [--depth N]` | Ancienne méthode : approfondissement itératif sans tabulation, jusqu'à la profondeur N (20 par défaut). |

## 3. Sortie et codes de sortie

**But sans variable.** Le programme affiche la preuve, puis les vérifications :

```
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

La profondeur est celle de l'arbre de preuve. Le nombre de passes est le nombre de passes de
tabulation effectuées avant que la preuve soit trouvée. La recherche s'arrête à la première preuve du
but.

**But avec variables.** Le programme affiche toutes les réponses, chacune avec sa preuve et ses
vérifications, puis le nombre de réponses :

```
answer 1: ancestor allan brenda   (x = brenda)
proof (depth 2): $(f1 (ancestor allan brenda) ; anc1 allan brenda)
faith check: ok
...
7 answer(s), full list (tabling complete: 16 calls, 23 answers, 2 passes)
```

**Messages de fin de recherche.**

| Message | Signification |
|---|---|
| `tabling complete` | Chaque appel a toutes ses réponses. `no proof (...)` est alors un non définitif, et `full list` signifie que toutes les réponses sont données. |
| `limit of N calls + answers reached` | La recherche s'est arrêtée sur `--max`. |
| `answers with terms deeper than N … discarded` | Des réponses ont été écartées par `--term-depth` ou `--exclude`. |
| `calls nested too deeply` | Les appels sont devenus trop profonds pour Python (symboles de fonction sans `--term-depth`). |

Dans les trois derniers cas, le résultat n'est pas définitif : `no proof found` ou
`list possibly incomplete`.

| Code de sortie | Signification |
|---|---|
| 0 | Preuve trouvée (ou au moins une réponse). |
| 1 | Pas de preuve (ou aucune réponse). |
| 2 | Erreur dans la commande (argument manquant, côté droit non traité, options incompatibles, etc.). |
| 3 | Une preuve n'a pas passé la vérification. |

## 4. Exemples

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles"
python3 backward_chaining.py axioms_famille.prf "grandparent brenda eve"
python3 backward_chaining.py axioms_famille.prf "ancestor allan ?x"
python3 backward_chaining.py ../tests/scripts/axioms_famille_gauche.prf "ancestor allan eve"
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))"
```

Le deuxième exemple donne un non définitif, parce que le script n'a pas de symbole de fonction :

```
no proof (tabling complete: 3 calls, 1 answers, 2 passes)
```

Le quatrième exemple utilise un axiome récursif à gauche (`ancestor x y` et `parent y z` donnent
`ancestor x z`), qui fait boucler une recherche arrière naïve (Prolog) ; la tabulation le traite.

Avec des symboles de fonction (`s` dans `axioms_nat.prf`, `imp` dans `axioms_clauses.prf`), les appels peuvent
devenir de plus en plus profonds. Il faut alors utiliser `--term-depth`, `--exclude` ou `--max` (voir
ci-dessous).

## 5. Options

### `--pl CHEMIN`

**Syntaxe.** `--pl CHEMIN_DE_PL`, où `CHEMIN_DE_PL` est une implémentation en C compilée
(`../src/pl-v15`, `../src/pl-v14`, …).

**Quand l'utiliser.** Quand la preuve doit être acceptée par l'implémentation de référence, et pas
seulement par `faith.py` : par exemple avant de publier une preuve ou de l'écrire dans un script.
L'implémentation en C doit d'abord être compilée (`cd ../src && make`, ou
`cc -O2 -DGLOBAL -o pl-v15 pl-v15.c`).

**Exemples.**

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
```
```
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
```

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --pl ../src/pl-v15
```

### `--trace`

**Syntaxe.** `--trace` (sans valeur).

**Quand l'utiliser.** Pour comprendre comment la recherche progresse, ou pourquoi elle ne se termine
pas. Avec la tabulation, chaque appel nouveau est affiché sous la forme `call: ...` et chaque réponse
nouvelle sous la forme `answer: ...`. Avec `--id`, chaque but est affiché sous la forme `goal: ...`,
indenté selon sa profondeur. Sur une grande recherche, la sortie est très longue ; à utiliser sur de
petits scripts, ou avec `--max`.

**Exemples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --trace
```
```
call: nat (s (s zero))
call: nat (s zero)
call: nat zero
answer: nat zero
answer: nat (s zero)
proof (depth 3, 1 passes): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --id --trace
```
```
goal: nat (s (s zero))
goal: nat (s (s zero))
  goal: nat (s zero)
goal: nat (s (s zero))
  goal: nat (s zero)
    goal: nat zero
proof (depth 3): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

### `--max N`

**Syntaxe.** `--max N`, où N est un entier positif. N compte ensemble les appels et les réponses. La
valeur par défaut est 100000.

**Quand l'utiliser.** Pour borner le temps et la mémoire d'une recherche qui peut ne pas se terminer,
par exemple avec des symboles de fonction et sans `--term-depth`. Une petite valeur sert aussi à voir
les premières réponses. Quand la limite est atteinte, le résultat n'est pas définitif.

**Exemples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero" --max 50
```
```
no proof found (limit of 50 calls + answers reached)
```

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat ?n" --max 6
```
```
...
5 answer(s), list possibly incomplete (limit of 6 calls + answers reached)
```

### `--shortest`

**Syntaxe.** `--shortest` (sans valeur). Pas avec `--id`.

**Quand l'utiliser.** Quand on veut la preuve la plus courte (le moins d'utilisations d'axiomes, puis
la moins profonde), et pas seulement la première trouvée. Par défaut, la recherche s'arrête à la
première preuve, qui peut être longue. Avec `--shortest`, la tabulation va jusqu'à son point fixe
complet et garde la preuve la plus courte de chaque réponse, ce qui prend plus de temps : sur de
grands espaces de recherche (`thm (imp p1 p1)` dans `axioms_clauses.prf`), cela peut prendre plusieurs
minutes. La sortie donne la taille de la preuve (nombre d'utilisations d'axiomes), et n'affiche
`shortest proof` que si la tabulation est complète. Avec un but à variables, chaque réponse reçoit sa
preuve la plus courte.

**Exemples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_court.prf "ch a d"
```
```
proof (depth 4, 1 passes): $(e1 ($(e2 ($(e3 (ch c d) ; ch1 c d) (ch b d)) ; ch2 b c d) (ch a d)) ; ch2 a b d)
```

```
python3 backward_chaining.py ../tests/scripts/axioms_court.prf "ch a d" --shortest
```
```
proof (depth 2, size 2): $(e4 (ch a d) ; ch1 a d)
shortest proof (tabling complete: 12 calls, 9 answers, 2 passes)
faith check: ok
```

```
python3 backward_chaining.py ../tests/scripts/axioms_court.prf "ch a ?y" --shortest
python3 backward_chaining.py axioms_famille.prf "ancestor allan eve" --shortest
```

### `--higher-order`

Unifie les motifs d'ordre supérieur (Miller) et bêta-réduit après unification : les clauses et
les buts peuvent contenir des lambdas, les quantificateurs s'écrivent `all (^x (p x))` et s'instancient par
application (`f t`). Hors motif, l'unification reste du premier ordre et le « non » n'est alors pas définitif.
Détails, exemples et limites : [higher_order_fr.md](higher_order_fr.md) (`scripts/axioms_seq_ho.prf`,
`tests/scripts/axioms_ordre_sup.prf`).

### `--simp`

Simplifie d'abord le but et les clauses avec les équations du script orientées par la LPO
([simp_fr.md](simp_fr.md)) : une clause `^x... (C = V)` dont le corps se réécrit devient un lemme `simpN`, donné
à pl avec la preuve ; la preuve du but simplifié est recollée aux étapes du but. Buts clos seulement. Utile quand
les clauses sont écrites sur des termes en forme normale et le but non (`tests/scripts/axioms_simp_mixte.prf` :
`"pair (plus (succ zero) (succ zero))" --simp`).

### `--share`

**Syntaxe.** `--share` (sans valeur). Pas avec `--id`.

**Quand l'utiliser.** Quand la preuve est longue et répète des sous-preuves, ce qui est fréquent en
logique (le même lemme `prop` ou `thm` utilisé plusieurs fois). Chaque sous-preuve répétée est
définie une seule fois, sous la forme `& lemma1 (...).`, avant la preuve. La preuve devient plus
courte et plus lisible, et elle est toujours vérifiée.

**Exemples.**

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share
```
```
& lemma1 ($(P1 (P1 (thm (imp p1 (imp p1 p1)))) ; AK p1 p1 ; P1 (P1 [*]))).
& lemma2 ($(P1 (P1 (prop (imp p1 p1))) ; PIMP p1 p1 ; P1 (P1 [*]))).
...
sharing: 5 lemma(s), 607 characters instead of 2202
proof (depth 5, 2 passes): $(lemma5 (lemma1 (thm (imp p1 p1))) ; MP (imp p1 (imp p1 p1)) (imp p1 p1) ; lemma5 (lemma1 [*]))
faith check: ok
```

Cet exemple retrouve la preuve de `scripts/deriv32.prf` (AS, AK, MP), en 0,06 s.

```
python3 backward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
```

### `--why`

**Syntaxe.** `--why` (sans valeur). Pas avec `--id`.

**Quand l'utiliser.** Quand la recherche échoue et qu'on veut savoir pourquoi : il manque peut-être un
axiome, ou une prémisse est peut-être fausse. Après l'échec, le programme affiche l'arbre des
sous-buts qui ont échoué : pour chaque axiome qui pourrait conclure un sous-but, les prémisses dont il
a besoin. Un sous-but qu'aucun axiome ne conclut est marqué `no axiom concludes it`. Un sous-but déjà
expliqué est marqué `(see above)`. La liste des sous-buts échoués qu'aucun axiome ne conclut vient à
la fin ; c'est en général là qu'il manque un axiome. Avec `--term-depth`, un sous-but dont les
prémisses sont démontrées mais dont la réponse est trop profonde est marqué
`premises proved, answer deeper than N discarded`. L'explication a au plus 200 lignes.

**Exemples.**

```
python3 backward_chaining.py axioms_famille.prf "ancestor eve allan" --why
```
```
no proof (tabling complete: 4 calls, 0 answers, 2 passes)
why:
  ancestor eve allan:
    by anc1: needs parent eve allan
      parent eve allan: no axiom concludes it
    by anc2: needs parent eve _1
      parent eve _1: no axiom concludes it
    by anc3: needs ancestor eve _1
      ancestor eve _1:
        ...
failed sub-goals that no axiom concludes (2): parent eve allan, parent eve _1
```

```
python3 backward_chaining.py axioms_famille.prf "cousin charles hugo" --why
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 3 --why
```

Le dernier exemple échoue parce que la profondeur 3 est trop petite pour cette preuve (il faut la
profondeur 5).

### `--term-depth N`

**Syntaxe.** `--term-depth N`, où N est un entier positif. Pas avec `--id`. La profondeur d'un but est
celle de son argument le plus profond ; un symbole ou une variable a la profondeur 1, et
`s (s zero)` a la profondeur 3.

**Quand l'utiliser.** Chaque fois que le script a des symboles de fonction (`s`, `imp`, …). Sans cette
option, les appels peuvent devenir de plus en plus profonds (`p zero` appelle `p (s zero)`, qui
appelle `p (s (s zero))`, …), et la recherche ne s'arrête que sur `--max` ou sur
`calls nested too deeply`. Avec `--term-depth N`, un appel plus profond que N est généralisé (ses
sous-termes profonds sont remplacés par des variables) : le nombre d'appels est fini et la recherche
se termine toujours. Les réponses plus profondes que N sont écartées. Si rien n'est écarté, le
résultat reste définitif (`tabling complete`). Choisir N au moins égal à la profondeur des termes dont
la preuve a besoin. Si N est trop petit, la preuve n'est pas trouvée. Si N est trop grand, la
recherche est lente.

**Exemples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero"
```
```
no proof found (calls nested too deeply)
```

```
python3 backward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero" --term-depth 3
```
```
no proof (tabling complete: 4 calls, 0 answers, 2 passes)
```

Ici, le non est définitif.

```
python3 backward_chaining.py ../tests/scripts/axioms_peano.prf "plus ?a ?b (s (s zero))" --term-depth 3
```
```
...
3 answer(s), full list (tabling complete: 3 calls, 6 answers, 2 passes)
```

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5
```

### `--exclude S1,S2,…`

**Syntaxe.** `--exclude S1,S2,...` : une liste de symboles séparés par des virgules, sans espace. Pas
avec `--id`.

**Quand l'utiliser.** Quand le script a plusieurs atomes ou constantes et que la preuve n'a pas besoin
de certains d'entre eux. Dans `safe_logic.prf`, par exemple, la clause MP a une prémisse variable : la
recherche essaie donc des formules construites avec tous les atomes (`p1`, `p2`, `p3`, `bot`). La
preuve de `imp p1 p1` n'utilise ni `p2`, ni `p3`, ni `bot` : les exclure fait terminer la recherche
rapidement. Il ne faut pas exclure un symbole dont la preuve a besoin. Les réponses écartées rendent
le résultat non définitif.

**Exemples.**

```
python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot
```

Cette recherche prend 0,15 s ; sans `--exclude`, aucune preuve n'est trouvée en 2 minutes.

```
python3 backward_chaining.py ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --exclude p2,p3
```

Cet exemple démontre `p1 → ¬¬p1 → p1` avec AK, RPA et MP en 0,05 s. Son côté droit est `top`, la
marque de la clause de valeur RPA : le but s'écrit donc avec `top` autour de la formule.

```
python3 backward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3
```

Ce but a le côté droit `top` et une variable : il donne 4 réponses (`p = p1`, `p2`, `p3`, `bot`).
Avec `--exclude p2,p3`, il ne donne que les réponses `p1` et `bot`.

### `--write SORTIE.prf`

**Syntaxe.** `--write SORTIE.prf`, où `SORTIE.prf` doit être différent du script d'entrée.

**Quand l'utiliser.** Pour garder la preuve trouvée sous la forme d'un script de logique
démonstrative que l'implémentation en C peut lire. Le fichier de sortie contient le script d'entrée,
puis le but (`$((l) = (r)).`) et sa preuve (ou, pour un but avec variables, chaque réponse avec sa
preuve). Avec `--pl`, le script écrit est revérifié par l'implémentation en C. Le script n'est pas
écrit si une preuve n'a pas passé la vérification.

**Exemples.**

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --write gp.prf --pl ../src/pl-v15
```
```
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
script written: gp.prf (1 proof(s))
pl-v15 check of gp.prf: ok
```

Fin de `gp.prf` :

```
# ---- Proofs found by backward_chaining.py, goal: grandparent allan charles ----
$((grandparent allan charles) = ([*])).
$(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles).
```

```
python3 backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share --write thm.prf
```

Avec `--share`, les lemmes sont écrits avant la preuve.

### `--forward P1,P2,…` et `--forward-max N`

**Syntaxe.** `--forward P1,P2,…`, où `P1`, `P2`, … sont des noms de prédicats (symboles de tête, comme
`prop`), séparés par des virgules ; en option, `--forward-max N` (5000 par défaut). Pas avec `--id`
(erreur, code de sortie 2).

**Ce qu'elle fait.** Elle combine chaînage avant et chaînage arrière. Avant la recherche, les
prédicats `P1`, `P2`, … sont saturés par chaînage avant (`forward_chaining.py`, avec les mêmes
`--term-depth`, `--exclude` et `--shortest`). Pendant la recherche, un appel de l'un de ces prédicats est
alors consulté dans les faits trouvés, au lieu d'être évalué avec les axiomes. Cela s'applique :
- toujours aux appels clos (sans variable), comme la garde `prop (imp p1 p1)` ;
- aux appels avec variables (`prop ?x`) seulement quand le point fixe complet est calculé de toute façon
  (but avec variables, `--shortest`). Quand la recherche s'arrête à la première preuve, donner d'un coup
  tous les faits à un appel avec variables multiplie les combinaisons dès la première passe.

Si la saturation d'un prédicat atteint N faits, le prédicat reste en chaînage arrière, et une ligne
`forward: P/n not saturated (...), left to backward chaining` est affichée ; rien n'est perdu. Si des
faits ont été écartés par `--term-depth` ou `--exclude` pendant la saturation, le résultat le dit
(`forward saturation incomplete for ...`). Avec `--trace`, une ligne `forward: P/n, K facts (...)` donne
la taille de chaque saturation, et un appel consulté dans les faits est affiché sous la forme
`call: ... (forward: K answers)`. Avec `--why`, un appel consulté sans fait est affiché sous la forme
`no fact (forward saturation)`. Les réponses et les preuves sont les mêmes que sans l'option.

**Quand l'utiliser.** Pour des prédicats bon marché et finis à saturer, utilisés comme gardes par
beaucoup d'axiomes : `prop` dans `safe_logic.prf` avec `--exclude`. Le gain n'est réel que lorsque le
point fixe complet est calculé ; pour une recherche qui s'arrête à la première preuve, la saturation
peut coûter plus qu'elle ne fait gagner :

| But (`safe_logic.prf`) | Sans | Avec `--forward prop` |
|---|---|---|
| `imp p1 p1`, `--term-depth 4 --exclude p2,p3,bot --shortest` | 0,64 s | 0,22 s |
| `imp ?p ?p`, `--term-depth 4 --exclude p2,p3,bot` | 0,61 s | 0,21 s |
| `imp (imp (imp ?p bot) bot) ?p top`, `--term-depth 3` | 4,4 s | 2,1 s |
| `imp p1 p1`, `--term-depth 4 --exclude p2,p3,bot` | 0,17 s | 0,22 s |
| `top (imp p1 (imp (imp (imp p1 bot) bot) p1))`, `--term-depth 5 --exclude p2,p3` | 0,05 s | 1,6 s (saturation arrêtée à 5000 faits) |

**Exemples.**

```
python3 backward_chaining.py axioms_famille.prf "grandparent allan charles" --forward parent --trace
```
```
forward: parent/2, 7 facts (saturation complete: 7 facts, 2 passes)
call: grandparent allan charles
call: parent allan ?1
answer: parent allan brenda
answer: parent allan frank
call: parent brenda charles (forward: 1 answers)
proof (depth 2, 1 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

L'appel `parent allan ?1` a une variable et la recherche s'arrête à la première preuve : il est évalué
par chaînage arrière ; l'appel clos `parent brenda charles` est consulté.

```
python3 backward_chaining.py ../scripts/safe_logic.prf "imp ?p ?p" --term-depth 4 --exclude p2,p3,bot --forward prop
python3 backward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --forward prop --shortest
```

### `--id` et `--depth N`

**Syntaxe.** `--id`, éventuellement avec `--depth N` (N est un entier positif, 20 par défaut).

**Quand l'utiliser.** C'est l'ancienne méthode, gardée pour comparaison : approfondissement itératif
sans tabulation. Le programme cherche une preuve de profondeur 1, puis 2, et ainsi de suite jusqu'à N,
sans garder les réponses des sous-buts. Elle est simple, mais elle recalcule de nombreuses fois les
mêmes sous-buts, et un échec n'est jamais définitif, même sans symbole de fonction
(`no proof found up to depth N`). Elle n'est compatible ni avec les variables dans le but, ni avec
`--shortest`, `--share`, `--why`, `--term-depth` ou `--exclude` (erreur, code de sortie 2). Préférer
la méthode par défaut (tabulation) dans tous les autres cas.

**Exemples.**

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --id
```
```
proof (depth 3): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

```
python3 backward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --id --depth 2
```
```
no proof found up to depth 2
```

## 6. Choisir entre chaînage arrière et chaînage avant

| Situation | Conseil |
|---|---|
| Script sans symbole de fonction (Datalog) | Les deux programmes se terminent ; un « non » est définitif. |
| But avec des arguments clos dans un grand espace de recherche (`top (imp p1 F)` dans `safe_logic.prf`) | `backward_chaining.py` (ou `forward_chaining.py --magic`). |
| But avec beaucoup de variables, toutes les réponses voulues (`thm ?x`) | `forward_chaining.py` sans `--magic`. |
| Preuve la plus courte voulue | `--shortest` avec l'un ou l'autre programme ; `forward_chaining.py --shortest` est souvent plus rapide. |
| Explication d'un échec | `--why` avec l'un ou l'autre programme. |
| Axiomes récursifs à gauche (`anc3` de `axioms_famille.prf`) | Les deux programmes les traitent. |
| Gardes bon marché à saturer (`prop` avec `--exclude`), point fixe complet | `backward_chaining.py --forward prop`. |
| Pas sûr, ou laisser le programme choisir | `prove.py` choisit le programme et les options (`--term-depth`, `--exclude`, …) d'après les axiomes et le but, et en essaie plusieurs à la suite ([prove_fr.md](prove_fr.md)). |

## 7. Appeler la recherche depuis Python

La fonction `recherche_preuve(fichier, l, r, opts)` (`r` vaut `[*]` par défaut) fait ce que fait la ligne de commande, affiche la
même sortie et renvoie un résultat utilisable par un autre programme, par exemple pour essayer une autre
recherche quand celle-ci échoue :

```python
import backward_chaining as bc
res = bc.recherche_preuve('axioms_famille.prf', 'grandparent allan charles', '[*]', {'court': True})
print(res.code, res.etat, res.preuve)
```

`opts` donne les options par leurs noms internes (ceux de `options_defaut()` ; `'court': True` est `--shortest`), les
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
