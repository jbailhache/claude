# Simplification vers les formes normales : `simp.py` et l'option `--simp`

`python/simp.py` réécrit les termes vers leurs formes normales avec les équations du script, chacune
orientée par un ordre sur les termes, sans recherche et sans complétion. C'est la moins coûteuse des
méthodes : un but dont les deux côtés ont la même forme normale est démontré aussitôt, avec une preuve que
le noyau vérifie.

La même simplification sert aux autres programmes (option `--simp` de `backward_chaining.py`,
`forward_chaining.py` et `equational_search.py`) et à `prove.py`, qui l'essaie d'abord puis laisse les
autres méthodes travailler sur le but simplifié.

Version anglaise : [simp.md](simp.md).

## 1. Principe

**Règles.** Chaque équation du premier ordre `^x... (L = R)` du script (et de la bibliothèque,
`--library`) est orientée par l'ordre lexicographique sur les chemins (LPO). La précédence est celle de
`equational_search.py --complete` par défaut : chaque axiome est orienté comme il est écrit quand c'est
possible. Une équation que la LPO n'oriente pas, comme la commutativité `plus x y = plus y x`, est laissée
de côté et affichée. Les clauses de valeur (`... = top`) ne sont pas des règles. Les autres définitions ne
servent pas non plus : celles qui ne sont pas du premier ordre (une lambda, ou une variable appliquée comme
dans `s x y z = x z (y z)`), les clauses `... = [*]`, les clauses gardées.

**Forme normale.** Une règle réécrit une instance de son côté gauche, n'importe où dans le terme (d'abord
la position la plus à gauche et la plus haute), en l'instance de son côté droit. Chaque étape fait décroître
le terme pour la LPO : la simplification termine toujours. Elle est de toute façon bornée par
`--max-steps N` (1000 par défaut).

**Preuve.** Une étape est une instance d'axiome placée dans son contexte, par exemple `mul a (inv_g b)`
pour `mul a (mul (inv b) b) = mul a e`. La preuve de `l = r` est la chaîne
`$(l ; étapes de l vers la forme normale ; étapes de r vers la forme normale, à l'envers)`. Elle est
vérifiée par faith et, avec `--pl`, par pl.

**Verdict.** Formes normales égales : preuve, code 0. Différentes : « no proof found », code 1, jamais
définitif. Les règles ne forment pas un système complet : aucune paire critique n'est calculée, comme le
ferait la complétion, et les équations laissées de côté ne servent pas. Par exemple, dans le groupe,
`mul (mul (inv a) a) b` se simplifie en `mul (inv a) (mul a b)` (l'associativité passe d'abord) et non en `b`.

## 2. Syntaxe

```
python3 simp.py FICHIER.prf "l" ["r"] [--pl CHEMIN_DE_PL] [--max-steps N] [--trace] [--write SORTIE.prf]
                [--library LIB.prf [--lemma NOM [--generalize C1,C2,...]]]
```

Avec un seul terme, `simp.py` donne sa forme normale et la preuve de `t = forme normale`. `--trace` affiche
chaque étape. `--write`, `--library`, `--lemma`, `--generalize` fonctionnent comme dans les autres programmes
([library_fr.md](library_fr.md)). Le but doit être clos (pas de variable `?x` : code 2) et du premier ordre
(code 2).

## 3. Exemples

Depuis `python/` :

```
python3 simp.py ../tests/scripts/axioms_groupe.prf "mul (mul e a) (mul (inv b) b)" "a"
```

```
simplification rules (5):
  assoc: mul (mul ?0 ?1) ?2 -> mul ?0 (mul ?1 ?2)
  neutre_g: mul e ?0 -> ?0
  neutre_d: mul ?0 e -> ?0
  inv_g: mul (inv ?0) ?0 -> e
  inv_d: mul ?0 (inv ?0) -> e
normal form of mul (mul e a) (mul (inv b) b): a (4 step(s))
normal form of a: a (0 step(s))
proof (simp, normal form a, 4 rewriting steps): $(((((mul (mul e a) (mul (inv b) b) ; assoc e a (mul (inv b) b)) ; ...
faith check: ok
```

`"inv (inv (mul e a))" "mul a e"` : formes normales `inv (inv a)` et `a`, pas de preuve (code 1). Les
règles ne peuvent pas démontrer `inv (inv a) = a` : il faut une expansion (`a = mul a e`, puis
`e = mul (inv x) x`).

## 4. L'option `--simp` des autres programmes

**`equational_search.py --simp`** (but clos du premier ordre) : les deux côtés sont d'abord simplifiés.
Formes normales égales : la preuve est la chaîne. Sinon la recherche (ou la complétion avec `--complete`)
travaille sur le but simplifié `l' = r'`, et la preuve du but d'origine est recollée :
`$(l ; étapes de l vers l' ; (preuve de l' = r') ; étapes de r vers r', à l'envers)`.

```
python3 equational_search.py ../tests/scripts/axioms_groupe.prf "inv (inv (mul e a))" "mul a e" --simp
```

simplifie le but en `inv (inv a) = a` (97 termes explorés au lieu de 116), puis recolle
`$(inv (inv (mul e a)) ; inv (inv (neutre_g a)) ; ($(...)) ; neutre_d a)`.

**`backward_chaining.py --simp`, `forward_chaining.py --simp`** (but clos, `l = [*]` ou `l = top`) : le but
est simplifié, et les clauses aussi. Une clause de Horn ou de valeur `^x... (C = V)` dont le corps `C` se
réécrit devient un lemme

```
& simp1 (^v0 ($(((pair v0 (bon v0) ; pair (neutre v0) (bon v0)) ; Pp v0)))).
```

enregistré pour faith comme l'axiome `^v0 (C' = V)` qu'il démontre, et donné à pl avec la preuve. Les
clauses sont souvent écrites sur des termes en forme normale, les buts non ; après simplification, ils se
rejoignent. Dans `tests/scripts/axioms_simp_mixte.prf` :

```
& neutre ^x (plus zero x = x).
& succ_plus ^x ^y (plus (succ x) y = succ (plus x y)).
& Pz (pair zero = [*]).
& Ps ^n (pair n (pair (succ (succ n))) = [*]).
& Pp ^n (pair (plus zero n) (bon n) = [*]).
```

`backward_chaining.py axioms_simp_mixte.prf "pair (plus (succ zero) (succ zero))"` : pas de preuve (le but
ne s'unifie pas avec `pair (succ (succ n))`) ; avec `--simp` : le but devient `pair (succ (succ zero))`,
démontré par `Pz`, `Ps`. Le but `bon (plus zero (succ (succ zero)))` demande aussi la clause simplifiée
`simp1`. Les clauses gardées (`^x (P1 (C = [*]))`) ne sont pas simplifiées.

## 5. Dans `prove.py`

L'analyse affiche les règles de simplification, dit si le but se simplifie (`can be simplified`) et, pour un
but relationnel, quelles clauses se simplifient. Puis :

- **but équationnel, clos, du premier ordre, qui se simplifie** : premier essai `simp.py` (0,01 s en
  général), puis les essais de `equational_search.py` avec `--simp` ;
- **but relationnel, clos, dont le but ou des clauses se simplifient** : les essais des chaînages reçoivent
  `--simp`.

`axioms_combinateurs.prf` `f a` : démontré à l'essai 1 (`backward_chaining.py --simp` : `f a` réécrit en
`g b` par `eq1`, puis `eq2`) au lieu de l'essai 3 (recherche par réécriture). Avec une bibliothèque qui
contient `inv_mul`, `inv (mul (mul c d) f) = mul (inv f) (mul (inv d) (inv c))` est démontré par `simp.py`
en deux étapes.

## 6. Limites

- Pas de paire critique : des formes normales différentes ne disent rien (`mul (mul (inv a) a) b` et `b`
  dans le groupe). Utiliser `equational_search.py --complete`, qui calcule un système complet quand il
  en existe un.
- Les équations non orientées ne servent pas, même sur leurs instances décroissantes (la complétion
  ordonnée le fait).
- Buts à variables et buts qui ne sont pas du premier ordre : non traités.
- `prove.py` : les chaînages avec `--simp` ne voient que le but simplifié ; un « non » reste celui des
  chaînages, qui ne termine pas le plan quand il y a des équations.

## 7. Appeler la simplification depuis Python

```python
import simp as sp
res = sp.recherche_preuve('../tests/scripts/axioms_groupe.prf', 'mul e a', 'a', {'pl': None})
print(res.code, res.etat, res.preuves)
```

`sp.Simp(axiomes, termes, mots)` construit les règles (`regles`, `non_orientees`) ; `normalise(t)` renvoie
la chaîne `[(t, None), (t1, p1), ...]` et si la forme normale est atteinte ; `colle(cl, preuve, cr)` recolle
une preuve ; `simplifie_clauses(axiomes, simp, mots)` simplifie les clauses.
