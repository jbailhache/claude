# congruence_closure.py — guide d'utilisation

*Version anglaise : [congruence_closure.md](congruence_closure.md). Voir aussi
[equational_search_fr.md](equational_search_fr.md) et [backward_chaining_fr.md](backward_chaining_fr.md).*

`python/congruence_closure.py` **décide** si une égalité `l = r` entre deux termes clos découle des
équations closes du script, par réflexivité, symétrie, transitivité et congruence. C'est la clôture
par congruence (Nelson-Oppen, Downey-Sethi-Tarjan) : une procédure de décision, sans recherche. Le
programme ne s'arrête jamais sur une limite : il donne une preuve ou un « non », et ce « non » est
définitif (sauf lambda dans un terme, voir la section 1).

La décision est extérieure au noyau. Chaque preuve trouvée est une expression de logique
démonstrative, revérifiée par `faith.py` et, avec `--pl`, par l'implémentation en C.

## 1. Principe

**Hypothèses.** Chaque axiome du script dont la conclusion est une égalité close `L = R` (sans
lambda de tête) est une hypothèse. Exemple (`tests/scripts/axioms_congruence.prf`) :

```
& H1 (f (f (f a)) = a).
& H2 (f (f (f (f (f a)))) = a).
& H3 (b = c).
& H4 (g b d = e).
& H5 (h = k).
& Q ^x (m x x = x).
```

Un axiome quantifié comme `Q` (`^x (m x x = x)`) n'est pas utilisé. Le programme l'affiche
(`not used (not closed equations): Q`), et un « non » ne vaut que pour les autres axiomes.

**Termes.** Les termes sont des applications curryfiées : `g b d` est `((g b) d)`. La règle de
congruence est donc celle de l'application dans le noyau : si `p` démontre `a = b` et `q` démontre
`c = d`, alors `p q` démontre `a c = b d`. Elle s'applique aussi aux symboles de fonction : de `h = k`,
le programme déduit `h (f a) = k a`. Les termes sont pris en forme normale βη.

**Algorithme.** Les sous-termes des hypothèses et du but sont rangés en classes d'équivalence
(union-find). Chaque hypothèse fusionne deux classes. Une table des signatures associe à chaque
application `u v` le couple (classe de `u`, classe de `v`). Quand deux classes fusionnent, les
applications qui utilisent la plus petite reçoivent une nouvelle signature, et deux applications de même
signature fusionnent à leur tour (congruence). On s'arrête au point fixe. Le but est démontré si `l` et
`r` sont dans la même classe.

**Preuve.** Chaque fusion ajoute une arête entre deux termes, étiquetée par sa raison : une hypothèse,
ou une congruence entre deux applications (forêt de preuves de Nieuwenhuis et Oliveras). La preuve de
`s = t` suit le chemin de `s` à `t` dans cette forêt : `s ; e1 ; … ; ek`, où chaque `ei` est le nom d'une
hypothèse ou, pour une congruence entre `f1 x1` et `f2 x2`, l'application `P1 P2` des preuves de
`f1 = f2` et de `x1 = x2` (calculées de la même façon). Un terme est la preuve de sa propre réflexivité.
La transitivité généralisée `;` enchaîne les arêtes dans les deux sens ; le `s` de tête oriente la
chaîne de `s` vers `t`, ce qui est nécessaire dans une congruence.

**Lambdas.** Une lambda (aussi `[*]`, qui est `^x x`) est un atome : il n'y a pas de congruence sous un
lieur, ni de β-réduction entre classes. De `u = [*]`, le programme déduit `u = ^x x`, mais pas
`u a = a`. Si un terme contient une lambda, un échec n'est donc pas définitif : le programme écrit
`no proof found … (terms with lambdas: not definitive)`.

## 2. Syntaxe de la commande

Lancer le programme depuis le répertoire `python/` :

```
python3 congruence_closure.py FICHIER.prf "l" "r" [options]
```

| Argument | Signification |
|---|---|
| `FICHIER.prf` | Le script qui contient les équations. |
| `"l"`, `"r"` | Les deux côtés du but : des termes clos (pas de variable `?x`). |

| Option | Description |
|---|---|
| `--pl CHEMIN` | Vérifie aussi la preuve avec l'implémentation en C. |
| `--classes` | Affiche les classes qui contiennent plus d'un terme. |
| `--share` | Sous-preuves répétées définies une fois comme lemmes (comme dans `equational_search.py`). |
| `--write SORTIE.prf` | Écrit le script suivi du but et de sa preuve (relu par `--pl`). |
| `--library LIB.prf`, `--lemma NOM`, `--generalize C1,…` | Lit une bibliothèque de lemmes après le script ; garde la preuve trouvée comme lemme ([library_fr.md](library_fr.md)). |

Une option inconnue est refusée (`unknown option: …`, code 2).

## 3. Sortie et codes de sortie

```
not used (not closed equations): Q
proof (congruence closure, 2 steps; 16 terms, 5 hypotheses, 8 merges): ((f a ; f (((a ; H2) ; f ((f (f (f (f a))) ; f ((f (f (f a)) ; H1))))))) ; H1)
  f a
  = f (f (f a))   [congruence]
  = a   [H1]
faith check: ok
pl-v15 check: ok
```

La première ligne donne la preuve ; les suivantes, le chemin de `l` à `r`, avec la raison de chaque
étape (le nom de l'hypothèse, ou `congruence`).

| Code | Signification |
|---|---|
| 0 | Preuve trouvée et vérifiée. |
| 1 | Pas de preuve : `no proof: …` (définitif) ou `no proof found: …` (lambda dans un terme). |
| 2 | But ou options non traités (variable dans le but, option inconnue, script ou but illisible). |
| 3 | Une vérification a échoué. |

## 4. Exemples

Depuis `python/`, avec `T=../tests/scripts` :

```
python3 congruence_closure.py $T/axioms_congruence.prf "f a" "a"                       # f³a = a, f⁵a = a ⊢ f a = a
python3 congruence_closure.py $T/axioms_congruence.prf "g c d" "e"                     # b = c, g b d = e
python3 congruence_closure.py $T/axioms_congruence.prf "h (f a)" "k a"                 # h = k : congruence sur la fonction
python3 congruence_closure.py $T/axioms_congruence.prf "f a" "b"                       # « non » définitif
python3 congruence_closure.py $T/axioms_congruence.prf "m a a" "a"                     # « non » : Q quantifié non utilisé
python3 congruence_closure.py $T/axioms_congruence.prf "g b d" "g c d" --classes
python3 congruence_closure.py $T/axioms_congruence.prf "f (f a)" "f (f (f (f a)))" --share
python3 congruence_closure.py $T/axioms_congruence_chaine.prf "g (f c0) c30" "g (f c30) c0"
python3 congruence_closure.py $T/axioms_congruence_lambda.prf "u a" "a"                # pas définitif (lambda)
```

`--classes` affiche, pour `axioms_congruence.prf` :

```
class: a = f a = f (f a) = f (f (f a)) = f (f (f (f a))) = f (f (f (f (f a))))
class: b = c
class: e = g b d = g c d
class: h = k
class: g b = g c
```

**Comparaison avec `equational_search.py`.** Sur `f a = a`, les deux programmes trouvent une preuve
(environ 0,05 s). Mais `equational_search.py` cherche : sans `--complete`, son échec n'est jamais définitif.
Sur une chaîne de 300 hypothèses `c0 = c1`, …, `c299 = c300`, `g (f c0) c300 = g (f c300) c0` est
démontré par la clôture en 0,06 s (preuve revérifiée par `pl-v15`) ; `equational_search.py` atteint sa
limite de 20000 termes (0,5 s).

## 5. Limites

- Seulement les équations closes : un axiome quantifié (`^x (m x x = x)`) n'est pas instancié.
- Pas de variable dans le but.
- Lambdas : atomes, sans β-réduction entre classes (un échec n'est alors pas définitif).

## 6. Appeler la décision depuis Python

Comme pour les autres programmes, `recherche_preuve(fichier, l, r, opts)` fait ce que fait la ligne de
commande et renvoie un `Resultat` de `backward_chaining.py` (`code`, `etat`, `info`, `preuves`, `lemmes`,
`ignores`) :

```python
import congruence_closure as cc
res = cc.recherche_preuve('../tests/scripts/axioms_congruence.prf', 'f a', 'b')
print(res.code, res.etat)    # 1 no
```
