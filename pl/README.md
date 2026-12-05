# Logique démonstrative (Proof Logic)

Implémentation de référence en C (`src/`), réimplémentation Python (`python/`), scripts (`scripts/`),
tests (`tests/`, `sh tests/run_tests.sh`) et documents (`docs/`). Voir `CLAUDE.md` pour le principe
du système et les conventions.

Les tableaux ci-dessous décrivent les fichiers du dossier `python/` et ceux de `src/` et `scripts/`
(chemins relatifs à ces dossiers).


Fichiers qui accompagnent le rapport technique « Logique démonstrative (Proof Logic) : rapport technique ».
Python 3, sans dépendance externe. Chaque script se lance avec `python3 nom.py`, depuis ce dossier.

| Fichier | Rôle | Résultat attendu |
| --- | --- | --- |
| `faith.py` | Réimplémentation fidèle du système : réduction βη, `concl` (left et right), `;`, `$`, analyse syntaxique des notations `^`, `&`, `=`. Noyau de 72 lignes (réduction + conclusion), 125 lignes en tout. | Bibliothèque, pas de sortie. |
| `deriv_lib.py` | Clauses de D⁺ᵀ (MP, AK, AS, PIMP, RPA, axiomes d'atomes), génération de définitions, décharge des gardes. | Bibliothèque. |
| `deriv.py` | Génère la dérivation de `thm (imp p1 p1) = [*]` et l'écrit dans `deriv_out.txt`. | 32 définitions écrites (26 pas `;`) ; dernière conclusion affichée : la conclusion (`thm (imp p1 p1)`, `[*]`). |
| `deriv_out.txt` | Dérivation produite par `deriv.py` (32 définitions `& nom (expr).`). | Fichier fourni, réécrit à chaque lancement de `deriv.py`. |
| `lemma_check.py` | Vérification mécanique du lemme 1 et du théorème 2 (section 4.2 du rapport) : appartenance au fragment 𝔈, au plus un redex, nombre de pas égal au nombre d'arguments, témoins négatifs. | 472 définitions, 926 nœuds `$`, 370 `;`, 0 violation. |
| `modele_fini.py` | Test du calcul par cas du modèle de la section 5.2, sur un modèle fini à 148 éléments. | 3 307 652 équations testées, 0 échec ; trois contre-tests qui échouent comme prévu (71 éléments, 15 975 couples, 5 467 échecs) ; variante de MP à quatre gardes : 0 échec. |
| `core_funcs_reduit.c` | Fonctions du mécanisme de base de l'implémentation en C de l'auteur (`pl-v12.c`), sans les extensions : 203 lignes de code, sans commentaires ni lignes vides. Fichier non autonome : il remplace les fonctions correspondantes de `pl-v12.c` (de `shift` à `right`, `mkproof` restant celle de l'original). Les conclusions sont calculées par `sides`, utilisée par défaut. | Testé en remplacement des fonctions d'origine, en mode par défaut : même sortie que l'original sur la dérivation de `thm (imp p1 p1)`, avec et sans `-f`. |
| `eval_preuves.prf` | Script pour l'implémentation en C (`./pl-v12 -f eval_preuves.prf`) : représentation des expressions par des fonctions (codage de Church) et évaluateur défini par point fixe. | Avec `-f`, chaque `$(eval …)` a pour conclusion l'expression représentée (par exemple `a ; b` pour `GTR (SMB a) (SMB b)`, et `(a, b)` pour `EQU (SMB a) (SMB b)`). Sans `-f`, la réduction s'arrête trop tôt. |
| `contrad_sans_barres.prf` | Script pour l'implémentation en C (`./pl-v12 contrad_sans_barres.prf`) : paradoxe de Curry dans un système sans gardes `prop` ni `thm` (section 5.4 du rapport). | En mode par défaut, la dernière définition `T` a pour conclusion `false = [*]`. Avec `-f`, le calcul ne termine pas. |
| `recherche.py` | Prototype de recherche automatique d'une démonstration `d` telle que `left(d) = l` et `right(d) = r`, au-dessus de `faith.py` (recherche extérieure au noyau, résultat toujours revérifié par le noyau). Partie A : théories équationnelles (monoïde de la section 3.1), par réécriture en largeur. Partie B : fragment `imp` de D⁺ᵀ, par fermeture sous MP puis fabrication de la démonstration avec `deriv_lib.py`. | Partie A : 5 énoncés démontrés et vérifiés, `a = b` non trouvé. Partie B : 4 théorèmes démontrés et vérifiés (`imp p1 p1` en 37 définitions, 26 pas `;`), `p1` non trouvé. |
| `hilb.py` | Clôture de formules sous AK, AS, RPA et MP ; montre qu'une forme erronée de AS fait dériver `bot`. | `S ok : bot False` ; `S bad : bot True`. |
| `curry.py` | Test du paradoxe de Curry (section 5.4) : trois tentatives de dériver `prop Υ`. | Les trois tentatives échouent. |

Ces scripts vérifient des cas, ils ne remplacent pas les démonstrations du rapport.
Le script `modele_fini.py` valide le calcul par cas, pas l'existence du modèle D∞.

Licence : MIT (voir le fichier `LICENSE`). Le rapport technique associé est sous licence CC BY 4.0.
