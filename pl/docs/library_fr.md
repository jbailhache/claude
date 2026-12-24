# Bibliothèque de lemmes (--library, --lemma, --generalize) — guide d'utilisation

*Version anglaise : [library.md](library.md).*

Les programmes de recherche (`backward_chaining.py`, `forward_chaining.py`, `equational_search.py`,
`congruence_closure.py`, `hilbert.py`) et `prove.py` peuvent **garder les théorèmes qu'ils démontrent**. Un théorème est écrit dans une
bibliothèque sous la forme d'une définition de logique démonstrative `& NOM (preuve).`. Avec `--library`, ils
la relisent et l'utilisent comme un axiome.

Le noyau n'a besoin de rien de nouveau pour cela. Une définition est lue par sa conclusion, que calcule le
noyau. Un lemme qui conclut `L = R` sert donc comme l'axiome `L = R`. Une preuve sous `^a ^b` conclut
`^a ^b L = ^a ^b R`, qui a la forme de l'axiome `^a ^b (L = R)`. La bibliothèque reste extérieure au noyau.
Chaque lemme est vérifié par `faith.py` (et par pl avec `--pl`) avant d'être écrit, puis de nouveau dans
chaque preuve qui l'utilise.

## 1. Options

| Option | Signification |
|---|---|
| `--library LIB.prf` | Lit `LIB.prf` après le script. Ses lemmes servent comme des axiomes, et sont essayés en premier. |
| `--lemma NOM` | Une fois la preuve trouvée et vérifiée, l'ajoute à `LIB.prf` sous la forme `& NOM (preuve).` (demande `--library` ; le fichier est créé s'il n'existe pas). |
| `--generalize C1,C2,…` | Avec `--lemma` : les constantes `C1`, `C2`, … deviennent des variables liées, `& NOM ^C1 ^C2 (preuve).`, un lemme pour toute valeur. |

Chaque entrée de la bibliothèque a une ligne de commentaire avec son énoncé et le programme qui l'a trouvée :

```
# inv_mul: ^a ^b (inv (mul a b) = mul (inv b) (inv a))   (equational_search.py)
& inv_mul (^a ^b ($((((((((((inv (mul a b) ; neutre_d (inv (mul a b))) ; … ; mul (neutre_g (inv b)) (inv a))))).
```

**Contrôles avant l'écriture.** Le lemme n'est écrit que si toutes ces conditions sont remplies. Sinon, rien
n'est écrit et le programme finit avec le code 3.
- La preuve a passé ses vérifications.
- `faith` calcule pour le lemme la conclusion attendue, généralisée si demandé.
- Avec `--pl`, pl lit le script, la bibliothèque et la nouvelle entrée, et donne au lemme la conclusion de
  son énoncé (ligne `pl-v15 check of lemma NOM: ok`). Pour un lemme généralisé, pl vérifie son instance
  sur les constantes elles-mêmes, `$(NOM a b)` contre `l = r` : c'est équivalent, puisqu'elles sont
  arbitraires, et pl-v12 êta-réduit à tort un énoncé comme `^p (imp p p)` en `imp *`.

**Généralisation.** Seule une constante *arbitraire* peut être généralisée : une constante qui n'est pas un symbole du script
ni de la bibliothèque (une variable liée du même nom ne compte pas), dont aucun axiome ne dit rien. Sinon l'option est refusée avant la recherche (code 2).
Le noyau vérifie ensuite que la conclusion est bien le but généralisé. Dans un groupe, `a` et `b` de
`inv (mul a b) = mul (inv b) (inv a)` sont arbitraires. Dans `axioms_seq_classical.prf`, les atomes sont
arbitraires : `⊢ p ∨ ¬p`, démontré pour `p`, vaut donc pour toute formule.

**Définitions auxiliaires.** Ce sont les sous-preuves partagées de `--share` (`lemma1`, …) et les règles de la
complétion (`kb7`, …). Elles sont écrites avant le lemme et renommées `NOM_lemma1`, `NOM_kb7`, …, pour que deux
lemmes ne se heurtent jamais. `--generalize` ne se combine pas avec `--share` : une sous-preuve partagée
garderait la constante.

**Les lemmes d'abord.** Les lemmes de la bibliothèque sont essayés avant les axiomes. Un but qui est une
instance d'un lemme est démontré en une étape, comme avec un lemme de `simp`. Pour faith, chaque lemme est
enregistré comme l'axiome `L = R` qu'il démontre : une preuve qui l'utilise ne revérifie pas sa preuve (faith
n'a pas de cache).

**Refusés** (code 2) :
- `--lemma` sans `--library`, ou `--generalize` sans `--lemma` ;
- un nom déjà utilisé dans le script ou la bibliothèque ;
- une bibliothèque qui est le script d'entrée ;
- une constante à généraliser présente dans le script ou la bibliothèque, ou absente du but ;
- `--generalize` avec `--share` ;
- un but avec variables `?x`.

## 2. Exemples

Depuis `python/`, avec `T=../tests/scripts` (ce sont les cas `lemma` de `tests/run_tests.sh`).

**Groupe : un lemme qui évite une longue recherche.** `inv (mul a b) = mul (inv b) (inv a)` demande 9 étapes
de réécriture (747 termes explorés) :

```
python3 equational_search.py $T/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --library groupe_lib.prf --lemma inv_mul --generalize a,b --pl ../src/pl-v15
```

Sans la bibliothèque, `inv (mul (mul c d) f) = mul (inv f) (mul (inv d) (inv c))` atteint la limite de
20000 termes (0,8 s). Avec elle, la preuve fait 2 étapes (6 termes, 0,05 s) :

```
python3 equational_search.py $T/axioms_groupe.prf "inv (mul (mul c d) f)" "mul (inv f) (mul (inv d) (inv c))" --library groupe_lib.prf
proof (2 rewriting steps, 6 terms explored): $(((inv (mul (mul c d) f) ; inv_mul (mul c d) f) ; mul (inv f) (inv_mul c d)))
```

En ajoutant `--lemma inv_mul3 --generalize c,d,f`, cette preuve est gardée à son tour : un lemme démontré avec
un lemme. Le même but prend alors 1 étape, `inv_mul3 c d f`.

**Complétion.** Avec `--complete`, les règles de la complétion qu'utilise la preuve sont écrites aussi
(`im_kb2`, …, `im_kb7`) :

```
python3 equational_search.py $T/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --complete --library kb_lib.prf --lemma im --generalize a,b
```

**Calcul des séquents : le tiers exclu pour toute formule.**

```
python3 backward_chaining.py ../scripts/axioms_seq_classical.prf "seq nil (cons (or p (not p)) nil)" --term-depth 4 --library seq_lib.prf --lemma tiers --generalize p
python3 backward_chaining.py ../scripts/axioms_seq_classical.prf "seq nil (cons (or (imp (and q r) (or q r)) (not (imp (and q r) (or q r)))) nil)" --term-depth 7 --library seq_lib.prf
proof (depth 1, 1 passes): $(tiers (imp (and q r) (or q r)))
```

**Faits et équations closes.** Un lemme clos est un fait pour les chaînages et une hypothèse pour la clôture
par congruence :

```
python3 forward_chaining.py axioms_famille.prf "grandparent allan charles" --library famille_lib.prf --lemma gac
python3 congruence_closure.py $T/axioms_congruence.prf "f a" "a" --library cc_lib.prf --lemma fa
python3 congruence_closure.py $T/axioms_congruence.prf "g (f a) d" "g a d" --library cc_lib.prf
proof (congruence closure, 1 step; …): (g (f a) d ; ((g (f a) ; g ((f a ; fa)))) d)
```

**Relire une bibliothèque avec pl.** Le script suivi de sa bibliothèque est un script ordinaire :

```
cat $T/axioms_groupe.prf groupe_lib.prf > all.prf && ../src/pl-v15 -Q all.prf
```

**Recherche à la Hilbert.** Pour `hilbert.py`, un lemme généralisé est un schéma (`schema id: imp x0 x0`) :

```
python3 hilbert.py ../scripts/axioms_prop-v10.prf "imp p p" --library prop_lib.prf --lemma id --generalize p
python3 hilbert.py ../scripts/axioms_prop-v10.prf "imp (imp q r) (imp q r)" --library prop_lib.prf
proof (1 steps, 0 passes, 1 facts): $(id (imp q r))
```

**prove.py.** Les options sont contrôlées une fois, puis transmises à chaque essai. L'analyse compte les lemmes
parmi les axiomes, et seul l'essai qui trouve la preuve écrit le lemme (aucun avec `--plan`) :

```
python3 prove.py $T/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --library groupe_lib.prf --lemma inv_mul --generalize a,b
python3 prove.py $T/axioms_groupe.prf "inv (mul (mul c d) f)" "mul (inv f) (mul (inv d) (inv c))" --library groupe_lib.prf
```

## 3. Limites

- Dans un calcul des séquents, un théorème `⊢ F` ne sert directement que s'il est une instance du but. Pour
  l'utiliser comme prémisse, il faut une règle de coupure (correcte en G3c, mais pas dans
  `axioms_sets_quant.prf` sans sa garde `pr`).
- La bibliothèque n'est pas filtrée : chaque lemme est essayé. Avec beaucoup de lemmes, la recherche ralentit.
- Pas de lemme pour un but à variables `?x` : donner des constantes et `--generalize`.
