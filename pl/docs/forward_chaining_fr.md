# forward_chaining.py — guide d'utilisation

*Version anglaise : [forward_chaining.md](forward_chaining.md). Voir aussi
[backward_chaining_fr.md](backward_chaining_fr.md) et [equational_search_fr.md](equational_search_fr.md).*

`python/forward_chaining.py` cherche automatiquement une preuve d'un but `l = r` à partir des axiomes
d'un script de logique démonstrative, par **chaînage avant**. Il part des faits (axiomes sans
prémisse), applique les axiomes aux faits déjà connus, passe après passe, et s'arrête quand le but est
trouvé ou quand aucun fait nouveau n'apparaît (saturation). La recherche est extérieure au noyau.
Chaque preuve trouvée est une expression de logique démonstrative, revérifiée par `faith.py` et, avec
`--pl`, par l'implémentation en C.

Le programme lit les mêmes axiomes, accepte les mêmes buts et écrit les mêmes preuves que
`backward_chaining.py`. Les deux programmes diffèrent par la stratégie de recherche et par certaines
options.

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

## 2. Syntaxe de la commande

Lancer le programme depuis le répertoire `python/` :

```
python3 forward_chaining.py FICHIER.prf "l" ["r"] [options]
```

| Argument | Signification |
|---|---|
| `FICHIER.prf` | Le script qui contient les axiomes. |
| `"l"` | Le côté gauche du but, en syntaxe de logique démonstrative et entre guillemets. Les variables s'écrivent `?x`, `?y`, … (par exemple `"ancestor allan ?x"`). |
| `"r"` | Le côté droit du but (facultatif). Par défaut, c'est `[*]`. Sinon, ce doit être le côté droit `V` d'une clause de valeur (par exemple `top`). |

Les options peuvent être placées n'importe où sur la ligne de commande. Une option qui prend une
valeur (`--max N`) prend l'argument suivant.

| Option | Description courte |
|---|---|
| `--pl CHEMIN` | Vérifie aussi chaque preuve avec l'implémentation en C. |
| `--trace` | Affiche chaque fait trouvé (et, avec `--magic`, chaque demande ; avec `--shortest`, chaque preuve remplacée). |
| `--max N` | S'arrête après N faits (+ demandes avec `--magic`) ; 100000 par défaut. |
| `--share` | Définit une seule fois, comme lemme, chaque sous-preuve répétée. |
| `--term-depth N` | Écarte les faits dont les termes sont plus profonds que N. |
| `--exclude S1,S2,…` | Écarte les faits qui contiennent l'un de ces symboles. |
| `--write SORTIE.prf` | Écrit le script suivi du but et de sa preuve. |
| `--library LIB.prf`, `--lemma NOM`, `--generalize C1,…` | Lit une bibliothèque de lemmes après le script ; garde la preuve trouvée comme lemme ([library_fr.md](library_fr.md)). |
| `--magic` | Saturation guidée par le but (magic sets). |
| `--shortest` | Donne une preuve la plus courte (le moins d'axiomes, puis la moins profonde). |
| `--why` | En l'absence de preuve, explique pourquoi. |
| `--dump FAITS.prf` | Écrit le script suivi de tous les faits calculés, comme lemmes. |

`--id` (et `--depth`) n'existent que dans `backward_chaining.py` ; ici, elles provoquent
l'erreur `unknown option` (code de sortie 2).

## 3. Sortie et codes de sortie

**But sans variable.** Le programme affiche la preuve, puis les vérifications :

```
proof (depth 2, 2 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

La profondeur est celle de l'arbre de preuve. Le nombre de passes est le nombre de passes de
saturation nécessaires : chaque fait garde sa première preuve, donc la preuve trouvée a le moins de
passes (ce n'est pas toujours la plus courte : voir `--shortest`).

**But avec variables.** Le programme affiche toutes les réponses, chacune avec sa preuve et ses
vérifications, puis le nombre de réponses :

```
answer 1: ancestor allan brenda   (x = brenda)
proof (depth 2): $(f1 (ancestor allan brenda) ; anc1 allan brenda)
faith check: ok
...
7 answer(s), full list (saturation complete: 23 facts, 5 passes)
```

**Messages de fin de recherche.**

| Message | Signification |
|---|---|
| `saturation complete` | Tous les faits qu'on peut déduire ont été trouvés. `no proof (...)` est alors un non définitif, et `full list` signifie que toutes les réponses sont données. |
| `limit of N facts reached` | La recherche s'est arrêtée sur `--max`. |
| `facts with terms deeper than N … discarded` | Des faits ont été écartés par `--term-depth` ou `--exclude`. |

Dans les deux derniers cas, le résultat n'est pas définitif : `no proof found` ou
`list possibly incomplete`.

| Code de sortie | Signification |
|---|---|
| 0 | Preuve trouvée (ou au moins une réponse). |
| 1 | Pas de preuve (ou aucune réponse). |
| 2 | Erreur dans la commande (argument manquant, option inconnue, côté droit non traité, etc.). |
| 3 | Une preuve n'a pas passé la vérification. |

## 4. Exemples

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles"
python3 forward_chaining.py axioms_famille.prf "grandparent brenda eve"
python3 forward_chaining.py axioms_famille.prf "ancestor allan ?x"
python3 forward_chaining.py axioms_famille.prf "ancestor ?x ?y"
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))"
```

Le deuxième exemple donne un non définitif, parce que le script n'a pas de symbole de fonction :

```
no proof (saturation complete: 12 facts, 3 passes)
```

Avec des symboles de fonction (par exemple `s` dans `axioms_nat.prf` ou `imp` dans `axioms_clauses.prf`), le nombre
de faits peut être infini. Il faut alors utiliser `--term-depth`, `--exclude` ou `--max` (voir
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
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --pl ../src/pl-v15
```
```
proof (depth 2, 2 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --pl ../src/pl-v15
```

### `--trace`

**Syntaxe.** `--trace` (sans valeur).

**Quand l'utiliser.** Pour comprendre comment la recherche progresse, ou pourquoi elle ne se termine
pas : chaque fait nouveau est affiché sous la forme `fact: ...`, avec `--magic` chaque demande
nouvelle sous la forme `demand: ...`, et avec `--shortest` chaque preuve remplacée sous la forme
`shorter proof: ...`. Sur une grande recherche, la sortie est très longue ; à
utiliser sur de petits scripts, ou avec `--max`.

**Exemples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s zero))" --trace
```
```
fact: nat zero
fact: nat (s zero)
fact: nat (s (s zero))
proof (depth 3, 3 passes): $($(z0 (nat (s zero)) ; zs zero) (nat (s (s zero))) ; zs (s zero))
faith check: ok
```

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --magic --trace
```
```
demand: grandparent allan charles
demand: parent allan ?0
fact: parent allan brenda
fact: parent allan frank
demand: parent brenda charles
demand: parent frank charles
fact: parent brenda charles
fact: grandparent allan charles
proof (depth 2, 5 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
```

### `--max N`

**Syntaxe.** `--max N`, où N est un entier positif. La valeur par défaut est 100000. Avec `--magic`,
N compte ensemble les faits et les demandes.

**Quand l'utiliser.** Pour borner le temps et la mémoire d'une recherche qui peut ne pas se terminer :
avec des symboles de fonction et sans `--term-depth`, ou avec `--magic` et sans `--term-depth` (les
demandes peuvent alors croître sans fin). Une petite valeur sert aussi à voir les premiers faits ou
les premières réponses. Quand la limite est atteinte, le résultat n'est pas définitif.

**Exemples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat ?n" --max 3
```
```
...
3 answer(s), list possibly incomplete (limit of 3 facts reached; 3 facts, 4 passes)
```

```
python3 forward_chaining.py ../tests/scripts/axioms_fonction_infinie.prf "p zero" --magic --max 50
```
```
no proof found (limit of 50 facts + demands reached; 0 facts, 50 demands, 50 passes)
```

### `--simp`

Simplifie d'abord le but et les clauses avec les équations du script orientées par la LPO
([simp_fr.md](simp_fr.md)) : une clause `^x... (C = V)` dont le corps se réécrit devient un lemme `simpN`, donné
à pl avec la preuve ; la preuve du but simplifié est recollée aux étapes du but. Buts clos seulement. Utile quand
les clauses sont écrites sur des termes en forme normale et le but non (`tests/scripts/axioms_simp_mixte.prf` :
`"pair (plus (succ zero) (succ zero))" --simp`).

### `--share`

**Syntaxe.** `--share` (sans valeur).

**Quand l'utiliser.** Quand la preuve est longue et répète des sous-preuves, ce qui est fréquent en
logique (le même lemme `prop` ou `thm` utilisé plusieurs fois). Chaque sous-preuve répétée est
définie une seule fois, sous la forme `& lemma1 (...).`, avant la preuve. La preuve devient plus
courte et plus lisible, et elle est toujours vérifiée.

**Exemples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_partage.prf "common brenda charles eve" --share
```
```
& lemma1 ($(p3 ($(p4 (ancestor dave eve) ; anc1 dave eve) (ancestor charles eve)) ; anc2 charles dave eve)).
sharing: 1 lemma(s), 223 characters instead of 307
proof (depth 5, 4 passes): $($(p2 (lemma1 (ancestor brenda eve)) ; anc2 brenda charles eve) (lemma1 (common brenda charles eve)) ; com brenda charles eve)
faith check: ok
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share
```

Cet exemple retrouve la preuve de `scripts/deriv32.prf` (AS, AK, MP) en 5 lemmes : 607 caractères au
lieu de 2202.

### `--term-depth N`

**Syntaxe.** `--term-depth N`, où N est un entier positif. La profondeur d'un fait est celle de son
argument le plus profond ; un symbole ou une variable a la profondeur 1, et `s (s zero)` a la
profondeur 3.

**Quand l'utiliser.** Chaque fois que le script a des symboles de fonction (`s`, `imp`, …). Sans
cette option, le nombre de faits est infini et la recherche ne s'arrête que sur `--max`. Choisir N au
moins égal à la profondeur des termes dont la preuve a besoin. Si N est trop petit, la preuve n'est
pas trouvée. Si N est trop grand, la recherche est lente. Les faits plus profonds que N sont écartés,
donc le résultat n'est alors pas définitif. Avec `--magic`, une demande plus profonde que N est
généralisée ; aucune réponse n'est perdue à cause de cela.

Comme en chaînage arrière, le but et ses réponses ne sont jamais coupés : si le but est plus profond
que N, N est porté à la profondeur du but (les messages donnent la valeur utilisée). Écarter un fait
général (avec variables) ne fait rien perdre de plus : ses instances sont au moins aussi profondes que
lui. Sans `--magic`, une réponse peut même être plus profonde que N quand elle est une instance d'un
fait général qui ne l'est pas (avec `--magic` et avec `backward_chaining.py`, une telle réponse est
écartée).

**Exemples.**

```
python3 forward_chaining.py ../tests/scripts/axioms_peano.prf "plus ?a ?b (s (s zero))" --term-depth 3
```
```
answer 1: plus zero (s (s zero)) (s (s zero))   (a = zero, b = s (s zero))
...
answer 3: plus (s (s zero)) zero (s (s zero))   (a = s (s zero), b = zero)
...
3 answer(s), list possibly incomplete (facts with terms deeper than 3 discarded; 3 facts, 4 passes)
```

Avec `--term-depth 2` ou `--term-depth 1`, le même but donne les mêmes 3 réponses : le but a la
profondeur 3 (`s (s zero)`), donc N est porté à 3.

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm ?x" --term-depth 4
```

### `--exclude S1,S2,…`

**Syntaxe.** `--exclude S1,S2,...` : une liste de symboles séparés par des virgules, sans espace.

**Quand l'utiliser.** Quand le script a plusieurs atomes ou constantes et que la preuve n'a pas besoin
de certains d'entre eux. Dans `safe_logic.prf`, par exemple, la preuve de `imp p1 p1` n'utilise ni
`p2`, ni `p3`, ni `bot`, mais la saturation construirait toutes les formules avec ces atomes. Les
exclure réduit beaucoup le nombre de faits. Il ne faut pas exclure un symbole dont la preuve a besoin.
Les faits écartés rendent le résultat non définitif.

**Exemples.**

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot
```

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3
```
```
answer 1: imp (imp (imp p1 bot) bot) p1   (p = p1)
proof (depth 2): $(prop1 (imp (imp (imp p1 bot) bot) p1) ; RPA p1)
faith check: ok
answer 2: imp (imp (imp bot bot) bot) bot   (p = bot)
proof (depth 2): $(propbot (imp (imp (imp bot bot) bot) bot) ; RPA bot)
faith check: ok
2 answer(s), list possibly incomplete (facts with terms deeper than 3 or with an excluded symbol (p2, p3) discarded; 88 facts, 5 passes)
```

Le second exemple montre aussi un but dont le côté droit est `top` (clause de valeur RPA).

### `--write SORTIE.prf`

**Syntaxe.** `--write SORTIE.prf`, où `SORTIE.prf` doit être différent du script d'entrée.

**Quand l'utiliser.** Pour garder la preuve trouvée sous la forme d'un script de logique
démonstrative que l'implémentation en C peut lire. Le fichier de sortie contient le script d'entrée,
puis le but (`$((l) = (r)).`) et sa preuve (ou, pour un but avec variables, chaque réponse avec sa
preuve). Avec `--pl`, le script écrit est revérifié par l'implémentation en C. Le script n'est pas
écrit si une preuve n'a pas passé la vérification.

**Exemples.**

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --write gp.prf --pl ../src/pl-v15
```
```
proof (depth 2, 2 passes): $(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles)
faith check: ok
pl-v15 check: ok
script written: gp.prf (1 proof(s))
pl-v15 check of gp.prf: ok
```

Fin de `gp.prf` :

```
# ---- Proofs found by forward_chaining.py, goal: grandparent allan charles ----
$((grandparent allan charles) = ([*])).
$(f1 (f2 (grandparent allan charles)) ; gp allan brenda charles).
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share --write thm.prf
```

Avec `--share`, les lemmes sont écrits avant la preuve.

### `--magic`

**Syntaxe.** `--magic` (sans valeur).

**Quand l'utiliser.** Quand le but a des arguments clos (constants) et que la saturation sans cette
option construit beaucoup de faits inutiles pour ce but. Sans `--magic`, la saturation n'est pas
guidée par le but : elle construit tous les faits (dans les limites de `--term-depth` et de
`--exclude`). Avec `--magic`, le programme sature des « demandes » en même temps que les faits. La
première demande est le but, et un axiome n'est appliqué que pour répondre à une demande. Les réponses
sont les mêmes que sans `--magic`.

Temps mesurés :

| But | Sans `--magic` | Avec `--magic` |
|---|---|---|
| `top (imp p1 (imp (imp (imp p1 bot) bot) p1))`, `--term-depth 5` | s'arrête sur la limite de 100000 faits | 0,09 s |
| `imp (imp (imp ?p bot) bot) ?p top`, `--term-depth 3` | 1,3 s | 0,08 s |
| `thm ?x`, `--term-depth 5` (`axioms_clauses.prf`) | 0,3 s | 75 s |

**Ne pas l'utiliser** quand tous les arguments du but sont des variables (`thm ?x`) : les demandes ne
guident alors rien et elles sont très nombreuses. Sans `--term-depth`, les demandes peuvent croître
sans fin, comme les appels en chaînage arrière (`axioms_fonction_infinie.prf`) ; il faut alors utiliser
`--term-depth` ou `--max`.

**Exemples.**

```
python3 forward_chaining.py ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --magic
```
```
proof (depth 6, 15 passes): $($($($(prop1 (propbot (prop (imp p1 bot))) ; propimp p1 bot) ...
faith check: ok
```

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --magic
python3 forward_chaining.py axioms_famille.prf "ancestor allan ?x" --magic
```

### `--shortest`

**Syntaxe.** `--shortest` (sans valeur). Elle peut être combinée avec toutes les autres options, y
compris `--magic`.

**Ce qu'elle fait.** Sans cette option, chaque fait garde sa première preuve, celle qui a le moins de
passes. Cette preuve n'est pas toujours la plus courte : un fait trouvé à la passe 2 par un axiome à
cinq prémisses a une preuve de 6 utilisations d'axiomes, alors qu'une preuve trouvée à la passe 3 peut
n'en avoir que 3. Avec `--shortest`, chaque preuve donnée a le moins d'utilisations d'axiomes, puis la
plus petite profondeur, comme avec `backward_chaining.py --shortest`. Quand un fait connu est trouvé de
nouveau avec une preuve plus courte, sa preuve est remplacée, et les faits qui en sont déduits sont
reconstruits à la passe suivante. La recherche ne s'arrête pas au but : elle continue jusqu'à ce que la
saturation soit complète.

La ligne de la preuve donne la taille (le nombre d'utilisations d'axiomes) au lieu du nombre de passes,
et une deuxième ligne dit si la preuve est sûrement la plus courte :

| Message | Signification |
|---|---|
| `shortest proof (saturation complete …)` | Aucun fait n'a été écarté : il n'existe pas de preuve plus courte. |
| `proof possibly not the shortest (…)` | Des faits ont été écartés par `--term-depth` ou `--exclude`, ou la limite a été atteinte : une preuve plus courte pourrait les utiliser. |

Pour un but avec variables, la dernière ligne dit `full list, shortest proofs` ou `list possibly
incomplete, proofs possibly not the shortest`. Avec `--trace`, chaque preuve remplacée est affichée sous
la forme `shorter proof: ...`.

**Quand l'utiliser.** Quand la longueur de la preuve compte (pour la lire, ou pour l'écrire avec
`--write`). C'est souvent beaucoup plus rapide que `backward_chaining.py --shortest` :

| But | `backward_chaining.py --shortest` | `forward_chaining.py --shortest` |
|---|---|---|
| `thm (imp p1 p1)`, `--term-depth 5` (`axioms_clauses.prf`) | plusieurs minutes | 0,17 s |
| chaîne de 60 faits, `ancestor` transitif (`anc4` : `ancestor x y`, `ancestor y z`), `ancestor n0 n60` | 1,5 s | 0,3 s |

**Exemples.** `tests/scripts/axioms_court_avant.prf` contient les faits `a`, `b`, `c`, `d` et les axiomes
`big (a (b (c (d q))))`, `s1 (q s)`, `r1 (a r)`, `q1 (r q)` :

```
python3 forward_chaining.py ../tests/scripts/axioms_court_avant.prf s
```
```
proof (depth 3, 3 passes): $($(fa (fb (fc (fd q))) ; big) s ; s1)
faith check: ok
```

```
python3 forward_chaining.py ../tests/scripts/axioms_court_avant.prf s --shortest --trace
```
```
fact: a
...
fact: s
shorter proof: q
shorter proof: s
proof (depth 4, size 4): $($($(fa r ; r1) q ; q1) s ; s1)
shortest proof (saturation complete: 7 facts, 5 passes)
faith check: ok
```

```
python3 forward_chaining.py ../tests/scripts/axioms_court.prf "ch ?x d" --shortest
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --shortest --share
```

### `--why`

**Syntaxe.** `--why` (sans valeur). Elle peut être combinée avec toutes les autres options.

**Ce qu'elle fait.** Quand il n'y a pas de preuve (ou pas de réponse), le programme explique l'échec à
partir des faits qu'il a calculés, sous la même forme que `backward_chaining.py --why`. Pour chaque
axiome dont la conclusion s'unifie avec le but, il donne les prémisses qui n'ont aucun fait (les
sous-buts en échec), et les explique à leur tour. Chaque sous-but n'est expliqué qu'une fois ; ensuite,
il est marqué `(see above)`. L'explication peut aussi dire :

| Ligne | Signification |
|---|---|
| `has facts` | Le sous-but a des faits : il n'a pas échoué. |
| `no axiom concludes it` | Aucun axiome ne peut donner ce sous-but (il manque peut-être un axiome ou un fait). |
| `deeper than N, no such fact is kept (--term-depth)` | Le sous-but est plus profond que `--term-depth` : il ne peut avoir aucun fait. |
| `contains an excluded symbol, no such fact is kept (--exclude)` | Le sous-but contient un symbole de `--exclude`. |
| `premises proved, fact deeper than N discarded: …` | Toutes les prémisses ont des faits, mais la conclusion a été écartée (ou : symbole exclu, limite atteinte). |
| `(and maybe others: too many combinations of facts)` | La recherche des prémisses en échec a été coupée (plus de 20000 unifications pour cet axiome). |

Deux lignes de résumé terminent l'explication : les sous-buts en échec qu'aucun axiome ne conclut, et
les signatures pertinentes (symbole de tête et nombre d'arguments) qui n'ont aucun fait. Avec
`--magic`, seuls les faits qui répondent à une demande sont calculés : cette dernière ligne est alors
moins parlante. L'explication est coupée après 200 lignes. Quand une preuve est trouvée, `--why` ne
change rien.

**Quand l'utiliser.** Quand un but qui devait être démontrable échoue, pour trouver l'axiome ou le fait
qui manque, ou pour voir si `--term-depth` ou `--exclude` en est la cause.

**Exemples.**

```
python3 forward_chaining.py axioms_famille.prf "ancestor eve allan" --why
```
```
no proof (saturation complete: 23 facts, 5 passes)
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
relevant signatures without any fact (0): none
```

```
python3 forward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p2)" --term-depth 5 --why
```
```
no proof found (facts with terms deeper than 5 discarded; 723 facts, 6 passes)
why:
  thm (imp p1 p2):
    by MP: needs thm (imp _1 (imp p1 p2))
      thm (imp _1 (imp p1 p2)):
        by AK: needs prop p2
          prop p2: no axiom concludes it
...
                  thm (imp _1 (imp _2 (imp _3 (imp _4 (imp p1 p2))))): deeper than 5, no such fact is kept (--term-depth)
failed sub-goals that no axiom concludes (1): prop p2
relevant signatures without any fact (0): none
```

```
python3 forward_chaining.py ../tests/scripts/axioms_nat.prf "nat (s (s (s zero)))" --max 3 --why
python3 forward_chaining.py ../tests/scripts/axioms_court.prf "ch d ?y" --why
```

### `--dump FAITS.prf`

**Syntaxe.** `--dump FAITS.prf`, où `FAITS.prf` doit être différent du script d'entrée. Elle se
combine avec toutes les autres options.

**Ce qu'elle fait.** Le programme sature complètement (il ne s'arrête pas à la première preuve du but ;
la preuve affichée reste celle trouvée en le moins de passes, ou la plus courte avec `--shortest`),
puis écrit le script d'entrée suivi de tous les faits calculés, dans l'ordre de découverte, chacun
défini avec sa preuve comme un lemme `& factN (...)`, précédé d'un commentaire qui donne le fait :

- un fait clos `C` (ou `C = V` pour une clause de valeur) est une preuve de `C = [*]` (ou `C = V`) ;
  sa preuve nomme les faits déjà écrits qu'elle utilise ;
- un fait avec variables est abstrait sur ses variables, comme un axiome :
  `& factN (^v0 ^v1 (...))` prouve `^v0 ^v1 C = ^v0 ^v1 [*]`, et `factN t0 t1` est une preuve de
  l'instance (`$(factN t0 t1)` l'affiche réduite). Dans un autre fait avec variables, il est utilisé
  sous la forme `(factN v0 …)`. Les noms `v0`, `v1`, … (`vv0`, … si le script les utilise déjà) et
  `factN` n'entrent jamais en conflit avec les noms du script.

Les faits sont écrits même quand le but n'a pas de preuve (ce sont ceux qui sont démontrables dans les
limites données). Chaque définition est vérifiée par faith ; avec `--pl`, le fichier écrit est relu
par pl, suivi (dans une copie seulement) d'une vérification de chaque fait : son énoncé et son nom
doivent avoir la même conclusion (pour un fait avec variables, son instance sur les nouveaux
symboles `v0`, … et `$(factN v0 …)`). Deux lignes s'ajoutent à la sortie :

```
facts written: FAITS.prf (N facts)
faith check of the facts: ok
```

et, avec `--pl`, `pl-v15 check of FAITS.prf: ok`. Si une vérification échoue, le code de sortie
est 3 (au lieu de 0).

**Quand l'utiliser.** Pour construire une bibliothèque de faits démontrés : le fichier écrit est lu par
pl, et ses faits peuvent servir de lemmes dans d'autres scripts (en recopiant les définitions, ou en
ajoutant un script à la suite). Attention à la taille : sans `--term-depth`, `--exclude` ou `--magic`,
la saturation peut être grande ; avec `--magic`, seuls les faits utiles au but sont écrits.

**Exemples.**

```
python3 forward_chaining.py axioms_famille.prf "ancestor ?x ?y" --dump ancetres.prf --pl ../src/pl-v15
```
```
...
16 answer(s), full list (saturation complete: 23 facts, 5 passes)
facts written: ancetres.prf (23 facts)
faith check of the facts: ok
pl-v15 check of ancetres.prf: ok
```
Le fichier se termine par :
```
# ---- Facts saturated by forward_chaining.py, goal: ancestor ?x ?y (23 facts) ----
# parent allan brenda
& fact1 (f1).
...
# ancestor allan brenda
& fact8 ($(fact1 (ancestor allan brenda) ; anc1 allan brenda)).
...
# ancestor allan eve
& fact23 ($(fact1 (fact21 (ancestor allan eve)) ; anc2 allan brenda eve)).
```

Faits avec variables (addition de Peano) :

```
python3 forward_chaining.py ../tests/scripts/axioms_peano.prf "plus ?a ?b (s (s zero))" --term-depth 3 --dump plus.prf
```
```
# plus zero ?0 ?0
& fact1 (^v0 ($(pz v0))).
# plus (s zero) ?0 (s ?0)
& fact2 (^v0 ($((fact1 v0) (plus (s zero) v0 (s v0)) ; ps zero v0 v0))).
# plus (s (s zero)) ?0 (s (s ?0))
& fact3 (^v0 ($((fact2 v0) (plus (s (s zero)) v0 (s (s v0))) ; ps (s zero) v0 (s v0)))).
```
Un script ajouté à la suite de `plus.prf` peut alors démontrer
`plus (s (s zero)) (s zero) (s (s (s zero)))` par `$(fact3 (s zero))`.

Faits de valeur (`safe_logic.prf`, avec RPA) :

```
python3 forward_chaining.py ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3 --magic --dump rpa.prf
```
écrit 40 faits, dont
```
# imp (imp (imp p1 bot) bot) p1 = top
& fact9 ($(fact1 (imp (imp (imp p1 bot) bot) p1) ; RPA p1)).
```

## 6. Choisir entre chaînage avant et chaînage arrière

| Situation | Conseil |
|---|---|
| Script sans symbole de fonction (Datalog) | Les deux programmes se terminent ; un « non » est définitif. |
| But avec beaucoup de variables, toutes les réponses voulues (`thm ?x`, `ancestor ?x ?y`) | `forward_chaining.py` sans `--magic`. |
| But avec des arguments clos dans un grand espace de recherche | `backward_chaining.py`, ou `forward_chaining.py --magic`. |
| Preuve la plus courte voulue | `--shortest` avec l'un ou l'autre programme ; `forward_chaining.py --shortest` est souvent plus rapide. |
| Explication d'un échec | `--why` avec l'un ou l'autre programme. |
| Axiomes récursifs à gauche (`anc3` de `axioms_famille.prf`) | Les deux programmes les traitent. |
| Gardes bon marché à saturer (`prop` avec `--exclude`), point fixe complet | `backward_chaining.py --forward prop` : gardes saturées en avant, le reste en arrière. |
| Pas sûr, ou laisser le programme choisir | `prove.py` choisit le programme et les options (`--term-depth`, `--exclude`, …) d'après les axiomes et le but, et en essaie plusieurs à la suite ([prove_fr.md](prove_fr.md)). |

## 7. Performances

Quelques temps mesurés, sans `--magic` :

| Script et but | Faits | Temps |
|---|---|---|
| Chaîne de 150 faits `parent`, `ancestor` (récursion à droite), but sans réponse | 11475 | 0,25 s |
| Arbre binaire de 511 nœuds, même génération `sg`, but sans réponse | 87890 | 2,8 s |
| Chaîne de 60 faits `parent`, `"ancestor ?x ?y"` (1830 réponses) | 1890 | 2,3 s |

Quand le but a beaucoup de réponses, l'essentiel du temps est passé à vérifier chaque preuve avec
`faith.py` (et avec l'implémentation en C si `--pl` est donné), et non dans la saturation elle-même.

## 8. Appeler la recherche depuis Python

La fonction `recherche_preuve(fichier, l, r, opts)` (`r` vaut `[*]` par défaut) fait ce que fait la ligne de commande, affiche la
même sortie et renvoie un résultat utilisable par un autre programme, par exemple pour essayer une autre
recherche quand celle-ci échoue :

```python
import forward_chaining as fc
res = fc.recherche_preuve('axioms_famille.prf', 'grandparent allan charles', '[*]', {'magic': True})
print(res.code, res.etat, res.preuve)
```

`opts` donne les options par leurs noms internes (ceux de `options_defaut()` ; `'magic': True` est `--magic`), les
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
