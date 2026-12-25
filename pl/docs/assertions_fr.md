# Assertions `| S P` (pl-v15, faith.py) — guide d'utilisation

*Version anglaise : [assertions.md](assertions.md).*

Une assertion `| S P` vérifie que deux preuves ont la **même conclusion**. En général, `S` est l'énoncé,
écrit comme un axiome `a = b` dont la conclusion est `a = b`, et `P` est sa preuve. Le noyau ne change pas :
l'assertion est évaluée à la lecture, comme `!`, `%` et `+`, et elle **se lit toujours comme `P`**. Ainsi
`& L | S P.` donne le nom `L` à la preuve `P`, et une assertion peut se placer n'importe où dans une preuve.

## 1. Syntaxe

```
| S P
```

- L'énoncé d'abord, puis la preuve.
- `S` et `P` sont lus comme des opérandes : des parenthèses sont nécessaires, sauf pour un nom, `[...]`,
  `(...)` ou une expression préfixée (`$ x`, `^x y`, une autre `| x y`).
- `|` termine un nom (depuis pl-v14, c'était un caractère ordinaire des noms ; aucun script ne l'utilisait).

```
& ax (f a = g a).
& bx (g a = h a).
| (f a = h a) (ax ; bx).          # anonyme
& L | (f a = h a) (ax ; bx).      # nommée : L est la preuve ax ; bx
^x | (k x = k x) (k x).           # sous une lambda : x est un symbole quelconque pendant la lecture
```

## 2. Comparaison et résultats

Les conclusions sont comparées **exactement** : même côté gauche et même côté droit. Avec les nœuds partagés
(hash-consing) de pl, c'est une comparaison de pointeurs, et l'α-équivalence est gratuite avec les indices de
De Bruijn. Pour comparer après réduction, écrire `$` des deux côtés : `| $(f a = h a) $(([*] f) a = h a)`.

| Résultat | Condition | Signification |
|---|---|---|
| **vraie** | conclusions identiques | `P` démontre l'énoncé ; définitif, même si une réduction a été arrêtée (la conclusion d'une preuve est ce que calcule le noyau) |
| **fausse** | conclusions différentes, les quatre côtés en forme normale | différentes même après réduction (sous réserve de confluence de la réduction de pl) |
| **non vérifiée** | conclusions différentes, un côté pas en forme normale | une réduction plus poussée pourrait les rendre égales |

Un côté est en forme normale si un pas de réduction (`reduce1step`) le laisse inchangé : ni β-radical, ni
η-radical, ni `<`, `>`, `1`, `2`. Aucun indicateur global n'est nécessaire, et les caches de la réduction ne
jouent pas : le test porte sur les termes comparés. Un terme sans forme normale (paradoxe de Curry) donne
toujours « non vérifiée ».

## 3. Messages

Les expressions qui diffèrent sont marquées `<===`.

```
Assertion true : same conclusion for
    f a = h a
and ax ; bx
Both prove :
       f a
equals h a
```

```
Assertion false :
f a = h a proves :
       f a
equals h a <===
ax proves :
       f a
equals g a <===
```

```
Assertion not verified (conclusions differ, not in normal form; use $ to compare after reduction) :
f a = h a proves :
       f a <===
equals h a
[*] f a = h a proves :
       [*] f a <===
equals h a
```

pl affiche une preuve nommée par son nom. Comme deux expressions identiques partagent le même nœud, un énoncé
peut s'afficher avec le nom d'une définition de même expression (`ax` pour `(f a = g a)`).

## 4. Options et codes de sortie de pl-v15

- `-a` : les assertions vraies ne sont pas affichées (les autres le sont toujours). `pl-v15 -qa FICHIER.prf`
  n'affiche que les assertions en échec.
- Code de sortie : **0** toutes les assertions vraies (ou aucune), **1** fichier introuvable (inchangé),
  **2** une assertion fausse, **3** une assertion non vérifiée et aucune fausse.
- En mode interactif (aussi avec une entrée redirigée, `pl-v15 < FICHIER.prf`), le message apparaît dès que
  `P` est lu, avant l'affichage habituel de l'énoncé ; le code de sortie est le même qu'en mode fichier.

```
../src/pl-v15 -Q ../tests/scripts/assert.prf          # code de sortie 2
../src/pl-v15 -Qa ../tests/scripts/assert_vraies.prf  # rien d'affiché pour les assertions, code 0
```

## 5. faith.py

`faith.py` vérifie les assertions de la même façon, à la lecture (`faith.assertions` : verdict, `S`, `P` et
leurs conclusions). En ligne de commande :

```
python3 faith.py [-a] FICHIER.prf
```

lit les définitions et expressions du script (sans chargement `"fichier.prf"`), affiche les assertions dans le
même format et rend les mêmes codes de sortie (1 aussi pour un énoncé illisible). Différences d'affichage :
faith développe les définitions (expressions au lieu des noms) et, sous une lambda, affiche l'indice de De
Bruijn (`k *`) là où pl affiche le symbole (`k x`). Une réduction qui ne finit pas dans le budget de `nf`
donne « non vérifiée ». Lues par les programmes de recherche (une bibliothèque, par exemple), les assertions
sont vérifiées et enregistrées sans être affichées.

## 6. Pas fait (volontairement)

**Scellement** : `| S P` rendant `S` quand l'assertion est vraie rendrait les lemmes opaques, mais `L` aurait
alors l'apparence d'un axiome (un `=` dans les preuves), et les opérateurs qui regardent la preuve elle-même
(`1`, `2`, `` ` ``, `@`, `~`, un `;` bloqué) verraient `S`. À ajouter plus tard comme un opérateur distinct,
avec un marquage du nœud.
