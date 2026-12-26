# Assertions `| S P` et `|| S P` (pl-v15, faith.py) — guide d'utilisation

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
faith développe les définitions (expressions au lieu des noms). Sous une lambda, les deux affichent le symbole
(`k x`) : l'assertion est vérifiée pendant la lecture du corps, avant l'abstraction. Une réduction qui ne finit pas dans le budget de `nf`
donne « non vérifiée ». Lues par les programmes de recherche (une bibliothèque, par exemple), les assertions
sont vérifiées et enregistrées sans être affichées.

faith lit aussi `@P` (RED de pl-v12 à pl-v15) : sa conclusion est celle de la preuve `P` réduite (βη, comme
`reduce` dans pl). C'est ce qui rend utilisable un schéma de démonstration à hypothèses, `& S ^h1 ^h2 ^p … (…)`
puis `@(S H1 H2 P …)` : l'instance est vérifiée sur la preuve réduite, avec les vraies hypothèses ; de mauvaises
hypothèses donnent un terme bloqué, pas un théorème faux (`$(S …)` est bloqué : la conclusion de `S` a été
calculée sur les indices). Exemples : `scripts/hyp_schema.prf`, test `tests/scripts/assert_red.prf` (pl-v15 et faith). Description complète :
[red_fr.md](red_fr.md).

## 6. Assertions scellées `|| S P`

```
|| S P
```

Même contrôle que `| S P`, avec les mêmes verdicts, messages (préfixés par « Sealed ») et codes de sortie.
Seul le résultat change :

| Verdict | `\| S P` se lit comme | `\|\| S P` se lit comme |
|---|---|---|
| vraie | `P` | l'axiome `l = r`, où `l = r` est la conclusion commune (opacité) |
| fausse, non vérifiée | `P` | `P` (ligne « Not sealed : reads as the proof ») : un énoncé non démontré n'est jamais lu |

`|` sert à contrôler sans rien changer (étapes intermédiaires, tests, mise au point, conclusion calculée pour
chaque argument) ; `||` sert aux lemmes utilisés souvent, aux lemmes de bibliothèque et aux schémas.

```
& A1 (f a = g a).
& A2 (g a = h a).
& L1 (|| (f a = h a) (A1 ; A2)).        # L1 est l'axiome f a = h a ; A1 ; A2 ne sert plus
& K ^x ^y (|| (thm (imp x (imp y x)) = [*]) P).
$(K p q).                               # thm (imp p (imp q p)) = [*]
```

- `||` : deux barres sans rien entre elles ; `| | S P X` est une assertion sur `| S P`.
- Sous une lambda, le contrôle est fait une fois, avec les noms liés comme symboles ; `^x (|| S P)` est un
  schéma. La conclusion d'une abstraction est de toute façon calculée une fois (avec `x` variable) : une
  instance par application `$(T t)` conclut `S` avec `x` remplacé, scellée ou non ; seule une instance écrite
  directement peut conclure autre chose (premier cas d'appariement de `;`, `tests/scripts/assert_scelle.prf`).
- Le résultat est le nœud axiome `l = r` ordinaire (sans marque) : il est partagé avec un axiome qui a les
  mêmes côtés, et les opérateurs qui regardent la preuve elle-même (`1`, `2`, `` ` ``, `@`, `~`) voient cet
  axiome.
- Comme pour toute définition, `& X (N)` où `N` est le nœud d'un nom existant renomme ce nœud, et l'ancien nom
  n'est plus connu (dans toutes les versions de pl). Ainsi `& X (|| (f a = g a) A1)` quand `A1` est l'axiome
  `f a = g a` rend `A1` inconnu (de même qu'une assertion scellée fausse dont la preuve est `A1`).
- faith.py : mêmes verdicts ; une assertion scellée vraie donne `('eq', l, r)`. Les programmes de recherche
  lisent leurs définitions avec faith : un lemme scellé sert comme l'axiome qu'il démontre
  (`equational_search.py` : `L1` en une étape ; `backward_chaining.py` : `K` comme une clause), et sa preuve
  n'est pas revérifiée.

Tests : `tests/scripts/assert_scelle.prf` (attendus `tests/expected/pl-v15/assert_scelle.default.txt`,
`tests/expected/faith/assert_scelle.txt`).

## 7. Pas fait

- **Marque sur le nœud scellé** : le résultat est l'axiome `l = r` lui-même ; une marque (un nouveau type de
  nœud) distinguerait un lemme scellé d'un axiome dans les sorties et éviterait le partage ci-dessus, mais
  demande de modifier les fonctions du noyau (`side1`).
- **Hypothèses** (`H1, …, Hn ⊢ A = B`), plus tard.
