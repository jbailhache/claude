# hilbert.py — guide d'utilisation (prototype)

*Version anglaise : [hilbert.md](hilbert.md). Voir aussi [backward_chaining_fr.md](backward_chaining_fr.md),
[forward_chaining_fr.md](forward_chaining_fr.md) et [prove_fr.md](prove_fr.md).*

`python/hilbert.py` cherche une preuve **à la manière d'un système de Hilbert**. Les faits sont des
formules `A`, au sens de `A = [*]`. Le modus ponens est une règle primitive. Les axiomes du script sont
les schémas.

Il est fait pour les scripts écrits pour le noyau, comme `ltn.prf` et `prop-v10.prf`, où le modus
ponens est l'axiome `MP (imp [*] = [*])`. Les programmes de chaînage ne peuvent pas utiliser cet
axiome : pour eux c'est le fait inutile `imp [*]`, et ils l'ignorent (voir [prove_fr.md](prove_fr.md)).

Les preuves n'utilisent que les axiomes du script, selon les schémas de ces scripts : `L1` à `L4` de
`ltn.prf`. Chaque preuve est revérifiée par `faith.py` et, avec `--pl`, par l'implémentation en C.

C'est un prototype. `prove.py` l'essaie en premier quand le but est `l = [*]` et que le script a un
modus ponens écrit pour le noyau, avec `--max 1000` ([prove_fr.md](prove_fr.md)).

## 1. Lecture des axiomes

| Axiome | Lu comme | Preuve d'un usage |
|---|---|---|
| `^x… (F = [*])`, `F` formule sans terme lambda (`Lob`, `T`, `AK`, `AS`) | schéma | `$(Nom t…)` |
| `S [*] = [*]` où `S` est l'implication (`MP (imp [*] = [*])`) | modus ponens : de `A` et `S A B`, conclure `B` | `$(MP B ; (S HA B ; HAB))` |
| `S [*] = [*]` où `S` n'est pas l'implication (`A1 (nec [*] = [*])` de `lob.prf`) | règle unaire : de `A`, conclure `S A` | `$(S HA ; A1)` |
| `^x… (p1 (… (pk C)) = [*])`, `p1 … pk` variables liées (`Nec ^A (A (nec A) = [*])` de `ltn.prf`) | règle : de `p1 … pk`, conclure `C` | `$(Hk Rk ; … $(H1 R1 ; Nec t…))` |

`HA`, `HAB`, `H1`, … sont les preuves des prémisses.

L'implication `S` est un symbole employé avec deux arguments dans un autre axiome. `--imp S` permet de
la choisir soi-même.

Tout autre axiome est affiché `axiom ignored (raison): nom` et n'est pas utilisé : équations `l = r`
avec `r` autre que `[*]` (la phrase de Löb `LS` de `lob.prf`), clauses gardées, clauses de valeur,
termes lambda.

Une clause de Horn `P (C) = [*]` est lue comme un schéma : la formule `P (C)`, pas la règle « de `P`,
conclure `C` ». Pour ces scripts, utiliser `backward_chaining.py` ou `forward_chaining.py`.

## 2. Syntaxe de la commande

```
python3 hilbert.py FICHIER.prf "but" [--term-depth N] [--max N] [--imp S] [--pl CHEMIN] [--write SORTIE.prf] [--trace]
```

À lancer depuis `python/`. Exemple :

```
python3 hilbert.py ../scripts/axioms_ltn.prf "f" --pl ../src/pl-v15
```

Le but est une formule `A`, pour `A = [*]`. Une variable `?x` dans le but demande une valeur : la
première trouvée est affichée `answer: x = …`.

| Option | Effet |
|---|---|
| `--term-depth N` | écarte les faits plus profonds que `N`. Par défaut : la plus grande profondeur du but et des axiomes. Profondeur d'un symbole ou d'une variable : 1 ; de `f a1 … an` : 1 + la plus grande profondeur des `ai`. |
| `--max N` | arrêt après `N` faits (5000 par défaut). |
| `--imp S` | le symbole `S` est l'implication du modus ponens. |
| `--pl CHEMIN` | vérifie aussi la preuve avec l'implémentation en C. |
| `--write SORTIE.prf` | écrit le script d'entrée suivi du but et de sa preuve (relu par pl avec `--pl`). |
| `--library LIB.prf`, `--lemma NOM`, `--generalize C1,…` | Lit une bibliothèque de lemmes après le script ; garde la preuve trouvée comme lemme ([library_fr.md](library_fr.md)). |
| `--trace` | affiche les faits à mesure qu'ils sont trouvés. |

Code de sortie : 0 preuve trouvée et vérifiée, 1 pas de preuve trouvée, 2 option, fichier ou but
incorrect, 3 une vérification a échoué.

## 3. La recherche

La recherche est une **saturation en avant**, par passes. Elle part des schémas. À chaque passe, le
modus ponens et les règles sont appliqués, par unification, avec au moins une prémisse trouvée à la
passe précédente (évaluation semi-naïve).

Un fait est gardé au renommage de ses variables près. Ce peut être une formule variable `x` : alors
toute formule est un théorème (Löb et `T` dans `ltn.prf`), et ce fait s'unifie avec tout but.

La recherche s'arrête :

- au premier fait qui s'unifie avec le but ;
- à `--max N` faits ;
- ou quand une passe ne donne aucun fait nouveau.

« no proof found » n'est jamais définitif : un axiome a pu être ignoré, ou un fait écarté par
`--term-depth`. Le message donne ces nombres.

La preuve n'est construite qu'à la fin, de haut en bas, à partir des prémisses enregistrées avec
chaque fait.

Chaque passe essaie toutes les paires de faits (indexés par symbole de tête). Le coût croît comme le
carré du nombre de faits : environ 1,5 s pour 500 faits, 20 s pour 2000.

## 4. Exemples

Löb et `T` ensemble démontrent n'importe quoi (`scripts/axioms_ltn.prf`) :

```
$ python3 hilbert.py ../scripts/axioms_ltn.prf "f" --pl ../src/pl-v15
schema Lob: imp (nec (imp (nec x0) x0)) (nec x0)
schema T: imp (nec x0) x0
modus ponens MP: from A and imp A B, conclude B (proof $(MP B ; (imp HA B ; HAB)))
rule Nec: from x0, conclude nec x0
proof (6 steps, 3 passes, 6 facts): $(MP f ; (imp $(MP (nec f) ; (imp $($(T f) (nec (imp (nec f) f)) ; Nec (imp (nec f) f)) (nec f) ; $(Lob f))) f ; $(T f)))
faith check: ok
pl-v15 check: ok
```

C'est la preuve de `ltn.prf` : `Nec` appliquée à `T`, puis modus ponens avec `Lob` (`nec f`), puis
modus ponens avec `T` (`f`). Elle prend 0,04 s. Les autres programmes ne trouvent pas de preuve de ce but ; `prove.py` essaie
`hilbert.py` en premier.

Autres exemples :

| Script et but | Résultat |
|---|---|
| `axioms_ltn.prf` `"nec ?x"` | `x = imp (nec [*]) [*]`, 2 étapes |
| `axioms_prop-v10.prf` `"imp p p"` | `AK`, `AS`, deux modus ponens, 5 étapes |
| `axioms_mpn.prf` `"Q"` | `$(MP Q ; (imp A2 Q ; A1))` |
| `axioms_lob.prf` `"C" --max 300` | pas de preuve : la phrase de Löb `LS` est une équation, ignorée |

## 5. Limites

- Les équations ne sont pas utilisées (le théorème de Löb de `lob.prf` a besoin de `LS`).
- Les clauses de Horn sont lues comme des formules, pas comme des règles.
- Les clauses gardées (D⁺ᵀ, `safe_logic.prf`) sont ignorées.
- Le coût est quadratique en nombre de faits.

## 6. Tests

11 cas dans `tests/run_tests.sh` (lignes `ok   hilbert …`), attendus dans `tests/expected/hilbert/`.
