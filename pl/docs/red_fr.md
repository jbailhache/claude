# L'opérateur `@` (RED) et l'abstraction `^v b` — guide d'utilisation

Version anglaise : [red.md](red.md). Voir aussi [assertions_fr.md](assertions_fr.md) et
[comparison_fr.md](comparison_fr.md).

`@` fait partie des extensions de pl-v12 que le rapport technique ne décrit pas. Il est présent, sans changement,
de pl-v12 à pl-v15, et faith.py le lit aussi.

## 1. Syntaxe et sens

`@P` (ou `@(P)`) est une preuve. Sa conclusion est la conclusion de la preuve `P` **une fois `P` elle-même
réduite** (βη, partout dans le terme de preuve, aussi à l'intérieur de `=`, `;` et `$`) :

```
gauche(@P) = gauche(reduce(P))      droite(@P) = droite(reduce(P))
```

Dans pl : `case RED : return side(s, reduce(x->sp1));`. Dans faith : `concl(nf(P))`.

À comparer avec `$P`, qui prend la conclusion de `P` telle quelle et en réduit les deux **côtés** :

| Opérateur | Ce qui est réduit | Conclusion |
|---|---|---|
| `$P` | les deux côtés de la conclusion de `P` | `reduce(gauche(P)) = reduce(droite(P))` |
| `@P` | la preuve `P` | `gauche(reduce(P)) = droite(reduce(P))` |

Ils diffèrent quand `P` est l'application d'une abstraction dont le corps utilise `;`. La conclusion d'une
abstraction `^x B` est calculée une seule fois, avec `x` comme indice de De Bruijn, et le `;` de `B` est tranché à
ce moment-là. `$` ne fait que réduire le résultat ; `@` construit d'abord l'instance, dont le `;` est donc tranché
avec les vrais arguments :

```
& T ^h ^k (h ; k).
& A1 (f a = g a).
& A2 (g a = h a).
$(T A1 A2).        # f a ; g a = g a ; h a    (le ; de T était bloqué sur les indices)
@(T A1 A2).        # f a = h a                (l'instance A1 ; A2 est vérifiée)
```

`@` est correct pour la même raison que n'importe quelle preuve : `reduce(P)` est lui-même un terme de preuve, dont
le noyau calcule la conclusion de la façon habituelle. `@P` ne démontre rien qu'on ne pourrait démontrer en
écrivant `reduce(P)` à la main.

## 2. L'abstraction `^v b`

pl lit `^v b` comme `lambda(v, b)`, après avoir lu `v` et `b`. En particulier :
- **`v` est une expression quelconque** : un symbole (`^x`), un nom défini (`^H1`, qui abstrait le nœud de
  `H1`), ou un terme (`^(f a) (g (f a) = h (f a))`).
- **Chaque occurrence de `v` dans `b` est remplacée par le nouvel indice**, aussi à l'intérieur des noms définis
  avant et utilisés dans `b`. Le symbole `x` de `^x` est capturé dans une définition qui contient `x`. Avec
  `& A (f x = g x).`, `& G ^x A.` fait de `G` le schéma d'axiome `^x (f x = g x)` : `$(G y)` démontre `f y = g y`.
- **`^v (f v)`, avec `v` absent de `f`, est `f`** (êta, à la lecture).

faith.py lit maintenant `^v b` de la même façon. Avant ce changement, il ne liait que les occurrences écrites dans le
texte de `b`, comme une portée lexicale ordinaire : pl et faith donnaient alors des conclusions différentes dans ces
cas. Le test `tests/scripts/abstraction.prf` vérifie les trois points ci-dessus.

À cause de la capture, abstraire sur un symbole qui apparaît dans un axiome change cet axiome en schéma d'axiome.
C'est la condition habituelle de la généralisation : ne généraliser que sur une constante qui n'apparaît dans
aucun axiome utilisé. Pour les schémas, utiliser pour les variables (`p`, `q`) d'autres symboles que pour les
valeurs (`P`, `Q`).

## 3. Schémas de démonstration à hypothèses

`@` permet d'écrire une seule fois une règle à hypothèses et de l'utiliser avec des hypothèses différentes. Exemple
(`scripts/hyp_schema.prf`, de l'auteur) : la règle `syl` de `scripts/hyp.mm`, « de `p → q` et `q → r`, déduire
`p → r` », dans le système de Hilbert de `hyp.prf` (AK, AS, MP, et la règle dérivée scellée A1I) :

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
@(schemaSYL ImpPR Hyp3 P R S).              # [*] = thm (imp P S) : syl utilisée deux fois (chain)
```

Ce qui est garanti : quels que soient les arguments, une instance `@(schemaSYL X Y a b c)` démontre un théorème des
axiomes passés, ou donne un terme bloqué (un `;` sans cas d'appariement : `x ; y = x ; y`). Avec de mauvaises
hypothèses (`junk1 junk2`, `Hyp2 Hyp1`, `Hyp1 Hyp3`, ou une formule `bot` pour laquelle il n'y a pas d'axiome), la
transitivité ne s'applique pas, et aucun théorème faux n'apparaît. Avec `$` au lieu de `@`, toutes les instances
sont bloquées.

Ce que cela ne donne pas, par rapport aux hypothèses `$e` de Metamath :
- **Pas d'énoncé** : ce que démontre le schéma n'est connu que pour une instance ; la conclusion de `schemaSYL`
  elle-même, calculée sur les indices, ne dit rien.
- **Une vérification à chaque usage** : chaque `@` développe toute la preuve, schémas imbriqués compris, et le noyau
  la revérifie. Metamath vérifie `syl` une seule fois.
- **Un mauvais usage silencieux** : un terme bloqué, pas une erreur. Une assertion à chaque usage le rend visible, et
  une assertion scellée change l'instance vérifiée en nœud d'axiome, réutilisé sans revérification :

```
& ImpPR (|| ([*] = thm (imp P R)) @(schemaSYL Hyp1 Hyp2 P Q R)).
```

## 4. Différences entre pl et faith

- pl réduit avec `reduce`, qui s'arrête sur une détection de boucle (`-f`, `-p`, au plus 10000 étapes) ; faith
  réduit avec `nf`, qui s'arrête après 200000 étapes sans forme normale (la conclusion ne peut pas être calculée :
  une assertion qui porte dessus est « non vérifiée »). Pour une preuve qui a une forme normale, les deux donnent le
  même résultat.
- faith affiche les expressions développées là où pl affiche les noms.

## 5. Tests

- `tests/scripts/assert_red.prf` : une variante de `hyp_schema.prf` avec des assertions, l'instance scellée et un
  mauvais usage (pl-v15 et faith, mêmes verdicts, code de sortie 2).
- `tests/scripts/abstraction.prf` : capture dans un nom défini, abstraction sur un nom défini et sur un terme, êta
  à la lecture (pl-v15 et faith, toutes vraies, code de sortie 0).
