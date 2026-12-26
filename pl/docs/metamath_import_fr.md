# Importer le calcul propositionnel de set.mm

`python/metamath_import.py` lit une base Metamath et écrit son calcul propositionnel sous la forme d'un
script Proof Logic, que pl et faith vérifient ensuite. Avec `set.mm`, on obtient une bibliothèque
d'environ 1500 théorèmes, dont aucun n'a été écrit à la main.

```
cd python
python3 metamath_import.py FICHIER.mm [-o SORTIE.prf] [--max N] [--upto ÉTIQUETTE] [--no-seal]
python3 metamath_import.py FICHIER.mm --split RÉP [--part-size N] [--max N] [--upto ÉTIQUETTE] [--no-seal]
```

- **Où la lecture s'arrête.** La base est lue jusqu'à sa première variable qui n'est pas une `wff`. Dans
  `set.mm`, c'est le premier `setvar`, là où commence le calcul des prédicats.
- **Sortie.** Sans `-o` ni `--split`, le script est écrit sur la sortie standard.
- **`--max N` et `--upto ÉTIQUETTE`** s'arrêtent après le N-ième théorème, ou après le théorème
  ÉTIQUETTE.
- **`--no-seal`** écrit chaque théorème `| S P` au lieu de `|| S P` : sa preuve est alors revérifiée à
  chaque usage.
- **`--split RÉP`** écrit le script en parties `RÉP/part01.prf`, … d'au plus N théorèmes chacune (50
  par défaut ; voir la section 4).

Codes de sortie :
- 0 : le script est écrit ;
- 1 : le fichier est introuvable ;
- 2 : un énoncé est illisible, une preuve est fausse ou une option est fausse.

`set.mm` n'est pas dans le dépôt, car il fait 52 Mo. On le trouve sur <https://github.com/metamath/set.mm>
(domaine public) :

```bash
curl -O https://raw.githubusercontent.com/metamath/set.mm/develop/set.mm
```

```bash
python3 metamath_import.py set.mm --split setmm_prop
```

## 1. Vérifier comme Metamath

Avant de traduire, le programme vérifie chaque preuve comme le fait un vérificateur Metamath :
- la base est lue avec ses portées `${ $}` ;
- les hypothèses obligatoires d'une assertion sont ses `$e` actives, plus les `$f` des variables qui
  apparaissent dans l'énoncé ou dans ces `$e`, dans l'ordre de la base ;
- les preuves compressées sont décompressées, et chaque étape est appliquée à la pile ;
- chaque substitution est vérifiée, et chaque hypothèse essentielle doit correspondre.

Une preuve fausse est refusée (code 2), par exemple :

```
error: mp3: hypothesis of ax-mp does not match
```

Les formules sont analysées avec les axiomes de syntaxe de la base (`wi $a wff ( ph -> ps ) $.`). Elles
deviennent des termes : un axiome de syntaxe appliqué à ses arguments, dans l'ordre de ses variables.
Ainsi `( ph -> ps )` devient `wi ph ps`, et `-. ph` devient `wn ph`.

## 2. La traduction

- **`|- F` devient `thm F = [*]`**, comme dans `hyp.prf`.
- **Un axiome sur les variables ph, ps, …** devient un schéma :
  ```
  & ax_1 ^ph ^ps (thm (wi ph (wi ps ph)) = [*]).
  ```
  Les définitions `df-bi`, `df-an`, … sont des axiomes de la même forme.
- **`ax-mp`**, le seul axiome à hypothèses, devient la clause de `hyp.prf` :
  ```
  & ax_mp ^ph ^ps (thm (wi ph ps) (thm ph (thm ps)) = [*]).
  ```
  Un pas de modus ponens à partir de preuves `P_A` de `thm A` et `P_AB` de `thm (wi A B)` s'écrit
  ```
  ($(ax_mp A B) ; $(P_AB (thm A (thm B))) ; $(P_A (thm B)))
  ```
  et démontre `[*] = thm B`.
- **Un théorème à hypothèses e1 … en et de conclusion C** s'écrit en forme déduction :
  `thm (wi e1 (… (wi en C))) = [*]`.
  - Un usage est une instance suivie de n pas de modus ponens, un par hypothèse.
  - Sa propre preuve est celle de Metamath, dont les hypothèses sont déchargées par le théorème de la
    déduction, avec ax-1 et ax-2.
  - Ainsi un théorème à hypothèses (`syl`) est démontré une fois et réutilisé, ce que `hyp.prf`, écrit
    à la main, ne pouvait pas faire. Dans l'import de `scripts/hyp.mm`, `chain` utilise `syl`.
- **Chaque théorème est une assertion scellée**, vérifiée une fois puis utilisée comme un schéma
  d'axiome :
  ```
  & syl ^ph ^ps ^ch (|| (thm (wi (wi ph ps) (wi (wi ps ch) (wi ph ch))) = [*]) ((thm …) ; P)).
  ```
  Le préfixe `(thm F) ; P` fixe l'orientation, pour que la conclusion soit exactement `thm F = [*]`.
- **Les sous-preuves utilisées plusieurs fois** dans une preuve (les `Z` des preuves compressées) sont
  définies une fois, avant le théorème : `& syl__3 (…).`. L'abstraction `^ph` du théorème capture leurs
  symboles `ph` (voir `docs/red_fr.md`).
- **Étiquettes.** `-` et `.` deviennent `_`, et une étiquette qui commence par un chiffre reçoit le
  préfixe `mm_` (`3syl` devient `mm_3syl`). Les constructeurs gardent les étiquettes de leurs axiomes de
  syntaxe (`wi`, `wn`, `wb`, `wa`, …), car set.mm a aussi un théorème nommé `imp`.

### Décharger plusieurs hypothèses

Avec une hypothèse, le théorème de la déduction s'applique comme d'habitude : chaque pas de modus ponens
devient trois pas et une instance d'ax-2.

Appliqué hypothèse après hypothèse, il multiplie la taille de la preuve à chaque hypothèse.
`syl333anc` a 10 hypothèses, et sa preuve prenait ainsi 1 Mo de texte.

Avec n ≥ 2 hypothèses h1 … hn, on les décharge toutes à la fois, avec G(x) = h1 → (… → (hn → x)) et trois
schémas :
- **K** : x → G(x), pour un pas qui n'utilise pas les hypothèses ;
- **S** : G(a → b) → (G(a) → G(b)), pour un pas de modus ponens ;
- **P_i** : G(h_i), pour une hypothèse.

Chaque pas coûte alors un nombre fixe de pas.

Les schémas sont écrits comme des théorèmes scellés `dd_K3`, `dd_S3`, `dd_P3_1`, … au premier besoin.
Le schéma de rang n est démontré à partir de celui de rang n − 1, par un arbre de preuve de taille
constante dont les hypothèses (3 au plus) sont déchargées l'une après l'autre. La plus grande preuve
(`syl333anc`) ne prend plus que 49 Ko.

### Énoncés en double

`set.mm` contient beaucoup de théorèmes qui ont l'énoncé d'un théorème précédent :
- le même énoncé, comme `idALT`, seconde preuve de `id` ;
- le même énoncé une fois les hypothèses déchargées : `id` est `idi` (⊢ ph de l'hypothèse ph), et `a1i`
  est `ax-1`.

Dans pl, deux nœuds égaux sont le même nœud. Une seconde définition `& a1i ^ph ^ps (…)` renommerait donc
le nœud de `ax_1`, et `ax_1` deviendrait inconnu (le défaut d'alias noté dans CLAUDE.md).

Un tel théorème ne définit donc rien. Sa preuve est vérifiée par une assertion `| (thm F = [*]) (…)`
précédée de `# a1i: same statement as ax_1`, et ses usages ultérieurs renvoient au premier nom. L'ordre
des variables compte : deux énoncés sont les mêmes s'ils sont égaux une fois leurs variables numérotées
dans l'ordre des lambdas.

### Ordre

Les axiomes viennent en tête du script. Le théorème de la déduction a besoin d'ax-1 et d'ax-2, or set.mm
démontre `idi` et `a1ii` avant d'énoncer ax-mp.

## 3. Résultats sur set.mm

La partie propositionnelle de set.mm (jusqu'à `vx.wal`, le premier setvar) contient :
- 11 axiomes de syntaxe ;
- 13 axiomes : ax-mp, ax-1 à ax-3 et 9 définitions ;
- 1545 théorèmes, dont 100 ont l'énoncé d'un théorème précédent.

L'import prend 3 s et donne 8,2 Mo de Proof Logic en 31 parties de 50 théorèmes. Chaque partie est
vérifiée par faith et par pl-v15, et toutes les assertions sont vraies : code 0 pour les 31 parties.
- faith met au plus 2 s par partie, et 18 s pour tout l'import en un seul fichier (6,3 Mo).
- pl-v15 met de 4 s à 218 s par partie, 19 minutes en tout (section 4).

Les axiomes sont ceux de set.mm : la cohérence du résultat repose donc sur la leur, celle du calcul
propositionnel classique, qui a un modèle à deux valeurs.

## 4. Pourquoi le script est découpé

pl-v15 garde tous les nœuds qu'il construit, dans une table limitée à 100 000 nœuds (`MAXPROOFS`), et
retrouve un nœud par une recherche linéaire (les patchs `src/hash_*.patch`, non appliqués, la
remplaceraient par une table de hachage). Lu en un seul fichier, l'import s'arrête après environ 340 des 1545 théorèmes avec `Memory overflow` (au bout de 150 s).

Les parties contournent cette limite sans toucher à `src/`. Chaque partie contient :
1. les axiomes ;
2. les énoncés des théorèmes des parties précédentes, comme axiomes ;
3. ses propres théorèmes, avec leurs preuves.

C'est sûr pour la même raison que le scellement : chaque énoncé utilisé comme axiome est démontré dans
sa propre partie, et toutes les parties sont vérifiées.

faith n'a pas cette limite : il vérifie l'import en un seul fichier (`-o`) en 18 s.

## 5. Tests

`tests/run_tests.sh` lance 11 cas (lignes `ok   metamath_import …`) :
- `scripts/id.mm` et `scripts/hyp.mm`, ce dernier aussi avec `--no-seal` ;
- `tests/scripts/setmm_syl.mm`, le début de set.mm jusqu'à `syl` sans ses commentaires, aussi avec
  `--max`, `--upto` et `--split` ;
- `tests/scripts/mm_hyp3.mm` : un théorème à trois hypothèses, une preuve au format normal (non
  compressé) et un arrêt sur un setvar ;
- `tests/scripts/mm_bad.mm` : une preuve fausse ;
- un fichier absent et une option inconnue.

Chaque cas compare la sortie et les scripts écrits à `tests/expected/metamath_import/`. Chaque script est
aussi vérifié par faith (code 0), et avec pl-v15 aussi par pl.

## 6. Limites

- **Seulement le calcul propositionnel.** Les variables d'autres types (`setvar`, `class`), les
  conditions de variables distinctes `$d` et l'inclusion de fichiers `$[ $]` ne sont pas traitées.
- **Énoncés en forme déduction.** Un théorème à hypothèses devient une implication close, pas une
  règle. En logique propositionnelle classique, cela démontre les mêmes théorèmes, et c'est ainsi qu'il
  est réutilisé.
- **Les définitions sont des axiomes.** `df-bi` et les autres sont pris comme axiomes, comme le fait
  set.mm. Leur caractère conservatif est vérifié par les outils de Metamath, pas ici.
- **Taille de pl.** pl a besoin du découpage en parties, faith non.
