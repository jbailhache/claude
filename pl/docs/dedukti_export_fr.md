# Exporter les preuves de Proof Logic vers Dedukti

`python/dedukti_export.py` traduit un script Proof Logic en un fichier Dedukti. Dedukti vérifie
ensuite chaque preuve du script avec son propre noyau. pl et faith ne sont plus les seuls à le faire.

```
cd python
python3 dedukti_export.py FICHIER.prf [-o SORTIE.dk] [--check DK] [--fuel N]
```

- Sans `-o`, le fichier Dedukti est écrit sur la sortie standard.
- Avec `-o SORTIE.dk`, le programme écrit le fichier et liste les axiomes utilisés.
- `--check DK` lance aussi `DK check SORTIE.dk`, où `DK` est le programme `dk` de Dedukti. Cette option
  demande `-o`.
- `--fuel N` fixe le nombre maximal d'étapes de réduction pour une conclusion (20000 par défaut).

Codes de sortie :
- 0 : le fichier est écrit (et accepté par Dedukti, avec `--check`) ;
- 1 : le fichier est introuvable, ou Dedukti le refuse ;
- 2 : un énoncé ne peut pas être exporté, ou une option est fausse.

## 1. Ce qui est vérifié

Le script est lu comme le lit faith, et ses conclusions sont calculées par faith. Le fichier Dedukti a
quatre parties.

1. **Une théorie du noyau**, la même pour tous les scripts.
   - `tm` est le type des termes. `app` et `lam` sont l'application et l'abstraction ; `lam` prend une
     fonction Dedukti, donc les lieurs et la substitution sont ceux de Dedukti (HOAS).
   - `equ`, `semi`, `dol` et `red` sont les opérateurs de preuve `=`, `;`, `$` et `@`, vus comme des
     termes. Ils apparaissent dans une conclusion quand un `;` est bloqué (`x;y = x;y`).
   - `eq L R` est le type des preuves de `L = R`.
   - Les règles sont celles de la logique équationnelle avec βη :
     - `refl`, `sym`, `trans` ;
     - une congruence par constructeur (`capp`, `clam`, `cequ`, `csemi`, `cdol`, `cred`) ;
     - `beta : eq (app (lam f) a) (f a)` ;
     - `eta : eq (lam (x => app a x)) a`.
2. **Une constante par symbole** du script.
3. **Un axiome par nœud axiome** `a = b` utilisé.
   - Un nœud axiome qui a des indices de De Bruijn libres est un schéma sur les termes qu'ils
     représentent.
   - `& AK ^p ^q (thm (imp p (imp q p)) = [*])` donne
     `ax1 : y1 : tm -> y2 : tm -> eq (app thm …) (lam (x => x))`.
4. **Un théorème par définition et par expression.**
   - Son type est la conclusion calculée par faith.
   - Sa preuve est la dérivation de cette conclusion dans la théorie :
     - un `$` devient la suite de ses étapes β et η, dans l'ordre de faith ;
     - un `;` devient le cas d'appariement qu'il utilise (`sym` et `trans`, plus les réductions qui
       rendent égaux les deux côtés appariés) ;
     - une abstraction devient `clam`, une application `capp`.

Le programme vérifie que chaque dérivation donne exactement la conclusion calculée par faith. Dedukti
vérifie ensuite la dérivation elle-même. C'est un deuxième avis sur le noyau, indépendant de pl et de
faith.

Dedukti ne vérifie **pas** la cohérence des axiomes du script. Cette question relève du modèle (D∞
pour la logique classique du rapport). Tous les axiomes utilisés sont listés, dans la sortie et dans les
commentaires du fichier `.dk`, ce qui permet de lire d'un coup d'œil ce à quoi on fait confiance :

```
$ python3 dedukti_export.py ../scripts/id.prf -o id.dk --check dk
id.dk: 3 symbols, 3 axioms, 8 theorems
  axiom ax1: thm (imp '* (imp * '*)) = [*] (schema over 2 terms)
  axiom ax2: thm (imp (imp ''* (imp '* *)) (imp (imp ''* '*) (imp ''* *))) = [*] (schema over 3 terms)
  axiom ax3: thm (imp '* *) (thm '* (thm *)) = [*] (schema over 2 terms)
[SUCCESS] id.dk was successfully checked.
```

Les noms réservés par Dedukti, ou utilisés par la théorie, sont renommés : `thm` devient `pl_thm`, et
un symbole `x0` devient `pl_x0`.

## 2. `@` et les assertions scellées

**`@P`.**
- `@P` réduit le terme de preuve P lui-même, et la réduction instancie les axiomes qu'il contient. Un
  export naïf ferait de chaque instance un nouvel axiome.
- À la place, chaque nœud axiome qui a des indices libres est d'abord remplacé par une marque
  appliquée à ces indices. Après la réduction, la marque porte les termes substitués, et l'instance est
  exportée comme le schéma d'axiome appliqué à ces termes.
- Ainsi, les axiomes de `hyp_schema.prf` sont seulement ceux qu'écrit le script (les 4 schémas et les
  3 hypothèses), et Dedukti vérifie chaque instance produite par `@`.
- Un argument clos supplémentaire sur la marque empêche une étape η que le nœud axiome ne permettrait
  pas.

**Les assertions scellées.**
- Une assertion scellée vraie `|| S P` se lit comme l'axiome `l = r`, mais elle n'est pas exportée
  comme un axiome : elle est démontrée par P.
  - Close, elle devient un théorème nommé `lemmaN`, écrit une fois.
  - Sous une lambda, P remplace le nœud scellé.
- Une abstraction qui réécrit le nœud réécrit aussi P. Une instance produite par `@` utilise
  l'instance de P.
- `tests/scripts/export_scelle.prf` couvre ces cas : ses seuls axiomes sont `f x = g x` et
  `g x = h x`.

## 3. Ce qui est refusé

Le programme refuse, avec le code 2 :
- **Les énoncés qui contiennent des opérateurs que faith ne lit pas.** Le programme les nomme, par
  exemple `error: not read by faith (~): ~(MP A1 A2 a b c d)`. Ce sont :
  - les extensions de pl-v12 `/`, `\`, `?`, `~` et `` ` `` ;
  - les évaluations à la lecture de pl-v15 `!`, `%` et `+` ;
  - l'inconnue `_`.

  Faith lirait ces énoncés autrement que pl, et l'export vérifierait donc autre chose.
- **Les conclusions sans forme normale dans la limite d'étapes.** Le paradoxe de Curry
  (`contrad_sans_barres.prf`) a besoin de la détection de boucle de pl, qui n'est pas une dérivation.
- **Les énoncés que faith ne sait pas lire** (parenthèses déséquilibrées).

Sur les 102 scripts de `scripts/` et `tests/scripts/` :
- 80 sont exportés et acceptés par Dedukti, dont `deriv32.prf`, `hyp.prf`, `hyp_schema.prf` et
  `paradoxes.prf` ;
- 21 sont refusés pour l'une des raisons ci-dessus ;
- un (`contrad_sans_barres.prf`) atteint la limite d'étapes.

## 4. Installer Dedukti

Dedukti est écrit en OCaml. Sous Ubuntu 24.04, les paquets de la distribution suffisent :

```bash
sudo apt-get install -y ocaml ocaml-dune menhir libmenhir-ocaml-dev libcmdliner-ocaml-dev ocaml-findlib
```

```bash
git clone --depth 1 https://github.com/Deducteam/Dedukti.git
```

Les sources actuelles demandent dune 3.18, mais le dune 3.14 de la distribution les compile une fois
cette exigence abaissée :

```bash
cd Dedukti && sed -i 's/(lang dune 3.18)/(lang dune 3.14)/; /maintenance_intent/d' dune-project && rm -rf universo tests && dune build -p dedukti
```

Le vérificateur est alors `_build/install/default/bin/dk`, à lancer par `dk check FICHIER.dk`. Avec
opam, `opam install dedukti` donne le même programme.

## 5. Tests

`tests/run_tests.sh` lance 15 cas (lignes `ok   dedukti_export …`).
- Chaque cas compare la sortie du programme à `tests/expected/dedukti_export/NOM.txt`.
- Pour `id`, `abstraction`, `assert_scelle` et `export_scelle`, il compare aussi le fichier `.dk`.
- Si la variable `DK` donne le programme `dk`, chaque fichier écrit est aussi vérifié par Dedukti :

```bash
DK=/chemin/vers/dk sh tests/run_tests.sh pl-v15
```

## 6. Limites

- **Le noyau décrit est celui de faith.** faith suit pl-v15 pour les opérateurs qu'il lit, mais la
  détection de boucle (`-f`, `-p`) et les inconnues de pl n'en font pas partie.
- **Preuves longues.** Chaque étape β est écrite avec les termes de ses deux côtés. `deriv32.prf`
  donne un fichier de 124 Ko et `hyp_schema.prf` de 131 Ko, que Dedukti vérifie en une fraction de
  seconde.
- **Pas de traduction vers d'autres systèmes.** Le fichier `.dk` utilise sa propre théorie, donc les
  outils qui traduisent des théories Dedukti connues (Logipedia) ne s'y appliquent pas.
