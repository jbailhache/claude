# Logique démonstrative (Proof Logic) — notes pour Claude Code

Auteur : Jacques Bailhache. Langue de travail : français (code et commentaires du C en anglais).
Référence : `docs/rapport_technique.txt` (rapport technique, copie texte) et `docs/resume_TYPES_2027.md`.

## Principe
λ-calcul sans types, indices de De Bruijn. Chaque expression est une démonstration dont la conclusion
est une égalité `gauche = droite`. Opérateurs :
- `a = b` : axiome (conclusion `a = b`).
- `p ; q` : transitivité généralisée. Quatre cas d'appariement entre les côtés de `p` et de `q`
  (a≡c, b≡c, a≡d, b≡d) ; si aucun ne convient, le terme est bloqué (`x;y = x;y`).
- `$ p` : réduit les deux côtés de la conclusion de `p` (βη).
- `^x e` : abstraction. `& nom (expr).` : définition. Chaque énoncé du script se termine par `.`.
Fonctions du noyau : `left`, `right` (conclusion), `;`, `$`, réduction βη, nœuds hash-consed (`mkproof`),
cache par nœud de `side`/`reduce`.
Exemple : logique propositionnelle classique D⁺ᵀ (thm, prop, imp, bot ; clauses PIMP/AK/AS/RPA/MP),
cohérence par modèle de Scott D∞ (relue à la main, non mécanisée).

## Code
- `src/pl-v12.c` (+ `schedule.c/h`) : implémentation de référence de l'auteur. Compiler : `cd src && make`.
  Contient des extensions NON décrites dans le rapport : `/` RSL, `\` RSR, RRR, `?` PRT, RET, ALT, ALR,
  `@` RED, coroutines (`-a -g -U`), certitudes, inconnues `_`, `~`. Ne pas les décrire dans le rapport
  sans demande de l'auteur.
- `src/pl-v13.c` (+ `schedule.c/h`) : version nettoyée de `pl-v12` (correction de la règle eta, option `-p`).
- `src/pl-v14.c` : coroutines supprimées : plus d'options `-a -g -U`, plus d'opérateurs `|` (ALT)
  et `,` (ALR), qui deviennent des caractères ordinaires (utilisables dans les noms) ; ne dépend plus de
  `schedule.c/h` (conservés pour `pl-v12` et `pl-v13`). Compilé avec `-O2 -DGLOBAL` (table des preuves
  globale, pas de grosse réservation de pile : récursions plus profondes possibles). Option `-s` et
  fonction `sides` supprimées : la conclusion est toujours calculée par `side1` (ancien `-s`).
  Patchs non appliqués : `src/hash_fixed.patch` et `src/hash_progressive.patch` (tables de hachage pour
  `mkproof`, `smb` et les noms ; mêmes sorties, beaucoup plus rapide sur de grandes tables de preuves).
- `src/pl-v15.c` : copie de `pl-v14.c`, version en cours de développement (les modifications se font sur
  ce fichier sauf indication contraire). Même compilation (`-O2 -DGLOBAL`) et mêmes tests que `pl-v14`.
  Assertions (demande de l'auteur) : `| S P` (`assertion`, évaluée à la lecture comme `!` `%` `+`, noyau
  inchangé ; `|` termine un nom) compare exactement (pointeurs) les conclusions de S (l'énoncé, en général
  `a = b`) et de P (sa preuve), `$` des deux côtés pour comparer après réduction ; se lit toujours comme P (pas
  de scellement). Vraie ; fausse si les quatre côtés sont en forme normale (`normal_form` : pas de radical β/η,
  ni `<` `>` `1` `2`) ; sinon non vérifiée. Messages avec `<===` ; `-a` masque les vraies ; code de sortie
  0, 1 fichier introuvable, 2 une fausse, 3 une non vérifiée sans fausse (aussi en mode interactif). Même
  vérification dans `faith.py` (`python3 faith.py [-a] FICHIER.prf`, `faith.assertions`). Tests
  `tests/scripts/assert*.prf` (attendus `tests/expected/pl-v15/assert*`, `tests/expected/faith/`). Guide :
  `docs/assertions.md`, `docs/assertions_fr.md`.
  Assertions scellées (demande de l'auteur) : `|| S P` (deux barres collées ; `| | S P X` = assertion sur `| S P`),
  même contrôle, mêmes verdicts et codes ; vraie : se lit comme l'axiome `l = r` (conclusion commune, `equ(ls, rs)`,
  P ne sert plus) ; fausse ou non vérifiée : se lit comme P (« Not sealed »). Sous une lambda : schéma (mais la
  conclusion d'une abstraction est de toute façon calculée une fois : `$(U d)` transparent conclut aussi l'énoncé ;
  seule une instance écrite directement diffère). Nœud sans marque, partagé avec un axiome de mêmes côtés ; défaut
  existant de toutes les versions : `& X (N)` avec N le nœud d'un nom existant renomme ce nœud (l'ancien nom devient
  inconnu). faith : `('eq', l, r)` ; les programmes de recherche utilisent un lemme scellé comme l'axiome qu'il
  démontre. Test `tests/scripts/assert_scelle.prf` (pl-v15 et faith).
- `src/core_funcs_reduit.c` : 203 lignes (hors commentaires et lignes vides) = mécanisme de base seul,
  version `sides`. Non autonome : remplace les fonctions de `shift` à `right` de `pl-v12.c`
  (`mkproof` reste celle de l'original). Même sortie que l'original sur `deriv32.prf` avec et sans `-f`.
- `python/` : réimplémentation (`faith.py`, noyau 72 lignes), génération de dérivations (`deriv*.py`),
  vérifications (`lemma_check.py`, `modele_fini.py`, `hilb.py`, `curry.py`), prototype de recherche
  de preuve (`recherche.py`). Python 3 sans dépendance ; lancer depuis `python/`.
  `backward_chaining.py` : prototype de recherche automatique par chaînage arrière avec tabulation (clauses de Horn
  `^x… (P1 (… C)) = [*]`, et clauses gardées de D⁺ᵀ `^x… (P1 (… (C = [*])))`, but `l = [*]`) ; `python3 backward_chaining.py FICHIER.prf "l" [--pl ../src/pl-v15]` ;
  preuve `$(Q1 (… G) ; A t…)` (clause gardée : `$(Q1 (… G) ; A t… ; Q1 (… [*]))`) revérifiée par `faith` et `pl-v15` ; exemple `axioms_famille.prf`. Sans symbole
  de fonction (Datalog), termine toujours et « no proof (tabling complete …) » est un non définitif,
  même avec récursion ; sinon arrêt à `--max N` appels + réponses (défaut 100000). `--id` : ancienne
  méthode (approfondissement itératif, `--depth N`). Variables dans le but : `?x`
  (`"ancestor allan ?x"`) → toutes les réponses, chacune avec sa preuve vérifiée. `--shortest` : preuve la plus
  courte (moins d'axiomes, puis moins profonde ; point fixe complet). `--write SORTIE.prf` : écrit le script
  d'entrée suivi de chaque but et de sa preuve (relu par `--pl`). `--share` : sous-preuves répétées définies
  une fois (`& lemma1 (...).`). `--why` : en cas d'échec, sous-buts sans réponse et feuilles qu'aucun
  axiome ne conclut (200 lignes au plus). `--term-depth N` : symboles de fonction ; appels plus profonds que N
  généralisés, réponses plus profondes écartées (termine toujours ; « non » définitif si rien n'est écarté).
  `scripts/axioms_clauses.prf` : `"thm (imp p1 p1)" --term-depth 5 --share` retrouve la preuve de `deriv32.prf`
  (AS, AK, MP) en moins d'une seconde ; `--shortest` ou un but `thm ?x` à la profondeur 5 (point fixe complet)
  dépassent plusieurs minutes. Ordre supérieur (`scripts/safe_logic.prf`) : dans
  `MP ^p ^q (prop p (prop q (imp p q (p q))) = I)`, la variable `p` en position de fonction est une prémisse
  (prémisses `prop p`, `prop q`, `imp p q`, `p`, conclusion `q`) ; `?p ?q` n'est jamais une conclusion ; une
  conclusion variable est essayée après les autres clauses ; les prémisses d'une clause à prémisse variable sont
  résolues d'abord sans variable, gardes `prop ?p` en dernier (preuves dans l'ordre de la clause). `--exclude
  S1,S2,…` écarte les réponses contenant ces symboles. `"imp p1 p1" --term-depth 4 --exclude p2,p3,bot` :
  0,15 s ; sans `--exclude` (4 atomes) ou sans `--term-depth`, pas de preuve. Clauses de valeur
  `^x… (P1 (… C)) = V`, V clos autre que `[*]` (RPA `… = top`, `top` non défini : une marque) : but `"l" "top"` ;
  une prémisse peut être démontrée avec la valeur `top`, la conclusion garde la marque comme le calcule le
  noyau (MP avec `p` par RPA conclut `top q = [*]`) ; `"top (imp p1 (imp (imp (imp p1 bot) bot) p1))"
  --term-depth 5 --exclude p2,p3` : AK, RPA, MP en 0,06 s. Exemples avec RPA : `sh tests/rpa_tests.sh [pl-v1x]`
  (`pl-v15` par défaut ; 11 exemples et le script écrit par `--write`, attendus dans `tests/expected/rpa/` ; aussi lancé par
  `tests/run_tests.sh` avec la version testée, lignes `ok   rpa …`). `--forward P1,P2,… [--forward-max N]`
  (point 8, combinaison avant/arrière) : prédicats saturés d'abord par `forward_chaining.Saturation` (mêmes
  `--term-depth`, `--exclude`, `--shortest` ; signatures prises dans les règles pertinentes pour le but ; au-delà
  de N faits, 5000 par défaut, le prédicat reste en chaînage arrière), puis leurs appels consultés dans les faits
  (`reponses_avant`, mis dans la table) : appels clos toujours, appels avec variables seulement en point fixe
  complet (`toutes` : but avec variables, `--shortest`) ; en recherche de la première preuve, donner tous les
  faits d'un coup à `prop ?x` multiplie les combinaisons (`axioms_clauses.prf` `thm (imp p1 p1)` profondeur 5 : plus
  d'une minute au lieu de 0,07 s). Mêmes réponses et preuves. `safe_logic.prf` avec `--forward prop` :
  `imp p1 p1 --term-depth 4 --exclude p2,p3,bot --shortest` 0,64 s → 0,22 s, `imp ?p ?p` 0,61 s → 0,21 s,
  RPA `?p` profondeur 3 4,4 s → 2,1 s ; recherche de la première preuve un peu plus lente (saturation en plus,
  jusqu'à 1,6 s si elle atteint la limite). `--why` : appel consulté sans fait `no fact (forward saturation)`.
  Testé par `tests/run_tests.sh` (155 cas, attendus dans `tests/expected/backward_chaining/`, scripts `axioms_famille.prf` et `tests/scripts/`).
  Guide d'utilisation : `docs/backward_chaining.md` (anglais) et `docs/backward_chaining_fr.md` (français).
  `forward_chaining.py` : chaînage avant (approche 2) ; mêmes clauses, buts, preuves et options que
  `backward_chaining.py` sauf `--id` (`--pl`, `--trace`, `--max N` faits, `--share`, `--shortest`, `--why`,
  `--term-depth N`, `--exclude`, `--write`, buts `?x` et `l = top`). Saturation semi-naïve à partir des faits
  (à chaque passe, une prémisse au moins vient de la passe précédente) ; première preuve trouvée = la
  moins de passes. Décompositions utilisées : celles dont la conclusion a une signature (tête, arité)
  pertinente (celle du but, puis celles des prémisses, point fixe ; conclusion variable toujours), sinon
  `plus x y z (plus (s x) y (s z))` se lirait avec la conclusion `s z`. Datalog : « no proof (saturation
  complete …) » définitif (aussi `axioms_fonction_infinie.prf`, sans fait). Jointures (point 2) : index des faits par
  signature de tête et, par position d'argument, par forme de l'argument (position la plus sélective, faits dans
  l'ordre de découverte : mêmes preuves) ; prémisse de la passe précédente d'abord, puis celle qui a le moins de
  candidats ; jointure coupée dès que la conclusion serait écartée, testé sans construire le terme résolu
  (`trop_profond`, `contient_s`) ; fait clos filtré sans test d'occurrence (`filtre`). Faits clos (point 3) :
  arbre d'un fait clos repris tel quel (`construit` ; avant, chaque fait reparcourait ses sous-preuves :
  quadratique), pas renommé ; prémisse `delta` parcourant directement les faits de la passe précédente
  (`delta_ordre`) quand ils sont moins nombreux ; `resout_canon`. Chaîne de 150 faits `parent`, saturation de
  `ancestor` (11475 faits) : 5,4 s → 0,25 s ; arbre de 511 nœuds, `sg` (87890 faits) : 12,4 s → 2,8 s ; mêmes
  sorties. `--magic` : contraintes semi-naïves indexées par prémisse (et non par rang d'évaluation, qui dépend
  du nombre de candidats depuis le point 2 : une combinaison ancien/nouveau pouvait n'être acceptée par aucun
  motif) ; une demande ancienne ne reprend une clause que si une prémisse a la tête d'un fait de la passe
  précédente. Non guidé par le but :
  `axioms_clauses.prf` `"thm (imp p1 p1)" --term-depth 5` 0,05 s (0,6 s avant le point 2), `"thm ?x" --term-depth 5`
  (46 réponses) 0,3 s, `safe_logic.prf` `"imp p1 p1" --term-depth 4 --exclude p2,p3,bot` 0,06 s (1,9 s),
  mais `top (imp p1 F)` à la profondeur 5 atteint la limite de 100 000 faits (chaînage arrière : 0,06 s) ;
  `--term-depth` (point 7) : N porté à la profondeur du but comme en chaînage arrière (avant : peano
  `plus ?a ?b (s (s zero))` profondeur 2 donnait 2 réponses au lieu de 3) ; un fait général n'est jamais moins
  profond que ses instances, l'écarter ne perd rien d'autre ; sans `--magic`, une réponse plus profonde que N
  peut venir d'un fait général (`plus ?a (s zero) ?c` profondeur 3 : 3 réponses, 2 avec `--magic` et en
  chaînage arrière, qui écartent les réponses trop profondes). Mêmes réponses que le chaînage arrière (et
  `--magic`) sur 9 autres buts avec `--term-depth` (peano, nat, `axioms_clauses.prf`, `safe_logic.prf`). `--magic` : saturation guidée par le but (magic sets / magic templates) : demandes (buts avec
  variables, graine = le but) saturées avec les faits, clause appliquée seulement à une demande (toutes ses
  décompositions, via `bc.Index`/`bc.essais`), chaque prémisse atteinte dans la jointure devient une demande
  (généralisée au-delà de `--term-depth`), jointure coupée dès que la conclusion serait écartée ; `--max` compte
  faits + demandes ; ordre des jointures : d'abord une prémisse déjà demandée, la moins de candidats. Mêmes
  réponses que sans `--magic` et que le chaînage arrière (14 buts comparés) ; `top (imp p1 F)` profondeur 5 :
  0,09 s avec ou sans `--exclude p2,p3` (7,6 s avant le point 2) ; `imp (imp (imp ?p bot) bot) ?p top
  --term-depth 3` sans `--exclude` : 0,08 s (sans `--magic` : 1,3 s) ; `safe_logic` `imp p1 p1` : 0,06 s ;
  `axioms_clauses.prf` `thm (imp p1 p1)` : 0,85 s (0,05 s sans) ; `thm ?x` profondeur 5 : 75 s, 5878 demandes
  (but sans argument clos : `--magic` inutile) ; sans `--term-depth`, demandes infinies possibles
  (`axioms_fonction_infinie.prf`, comme le chaînage arrière). `--shortest` (point 5, aussi avec `--magic`) : mesure (taille, profondeur) gardée
  pour chaque fait ; fait connu redéduit avec une preuve plus courte → preuve remplacée et fait remis dans le
  delta (passe suivante : les faits qui en dépendent sont reconstruits) ; pas d'arrêt au but (point fixe
  complet) ; pour une réponse, le fait de plus petite mesure parmi ceux qui s'unifient. Mêmes tailles et
  profondeurs que `backward_chaining.py --shortest` (test aléatoire : 90 programmes, 7 buts chacun, avec et sans
  `--magic`) ; script `tests/scripts/axioms_court_avant.prf` (preuve la moins de passes : 5 axiomes ; la plus courte :
  4, avec propagation). `axioms_clauses.prf` `thm (imp p1 p1)` profondeur 5 : 0,17 s (chaînage arrière : plusieurs
  minutes) ; chaîne de 60 faits avec `ancestor` transitif : 0,3 s (chaînage arrière 1,5 s). Patch non appliqué
  du point 4 (évaluation par strates, `--strata`, pas de gain général) : `python/forward_chaining_4_strata.patch`.
  `--why` (point 6, aussi avec `--magic`) : explication à partir des faits calculés, même forme que
  `backward_chaining.py --why` (prémisses sans fait, expliquées à leur tour ; toutes les prémisses ont des faits :
  conclusion écartée, raison donnée ; sous-but plus profond que `--term-depth` ou avec un symbole exclu : pas
  expliqué plus loin), puis feuilles et « relevant signatures without any fact » ; 200 lignes au plus,
  20000 unifications par axiome (`axioms_clauses.prf` `thm (imp p1 p2)` profondeur 5 : 0,3 s).
  `--dump SORTIE.prf` (point 9, `ecrit_faits`) : saturation complète (drapeau `complet` : pas d'arrêt au but ;
  preuve affichée inchangée), puis script d'entrée suivi de tous les faits (`sat.ordre`) comme lemmes
  `& factN (...)`, même sans preuve du but ; fait clos : preuve de `C = [*]` (ou `= V`), sous-preuves égales à un
  fait clos déjà écrit remplacées par son nom ; fait avec variables abstrait comme un axiome
  `& factN (^v0 … (...))`, réutilisé dans un autre fait général sous la forme `(factN v0 …)` ; noms `v…`, `fact…`
  sans collision avec le script. Vérifié par faith ; avec `--pl`, fichier relu par pl suivi (copie seulement)
  d'un contrôle par fait (fait avec variables : instance sur les symboles `v0`… et `$(factN v0 …)`, car pl-v12
  eta-réduit à tort `^v0 (plus zero v0 v0)`). `axioms_clauses.prf` `thm (imp p1 p1)` profondeur 5 : 723 faits, 3 s avec `--pl`.
  47 cas dans `tests/expected/forward_chaining/` (+ script écrit, 4 fichiers de faits `dump_*.prf`). Exemples :
  `sh tests/forward_chaining_tests.sh [pl-v1x]` (`pl-v15` par défaut ; 23 exemples et le script écrit, attendus
  dans `tests/expected/forward_chaining_examples/` ; aussi lancé par `tests/run_tests.sh` avec la version testée,
  lignes `ok   forward_chaining_tests …`). Guide d'utilisation (syntaxe, exemples, chaque option : syntaxe, quand
  l'utiliser, exemples) : `docs/forward_chaining.md` (anglais) et `docs/forward_chaining_fr.md` (français).
  `equational_search.py` : buts `l = r` quelconques par réécriture (point 9) ; `python3 equational_search.py
  FICHIER.prf "l" "r" [--pl ../src/pl-v15] [--max N] [--max-size N] [--trace] [--write SORTIE.prf]
  [--no-expand] [--breadth] [--complete] [--ordered] [--answers N] [--share] [--why]`. Axiomes `^x… (L = R)` utilisés dans les deux sens, réécriture d'un sous-terme
  (aussi sous lambda), termes en forme normale β (identifiés à βη près), recherche bidirectionnelle ; preuve
  `$(l ; C1[A t…] ; … )` revérifiée par `faith` et `pl`. Sens expansifs (amélioration 1 ; `--no-expand` : sens
  ordinaires seulement, comme avant) : source variable seule (`x -> mul x e`) appliquée aux positions
  d'argument (pas à la fonction d'une application), variables de la cible absentes de la source
  (`e -> mul (inv ?x) ?x`) prises parmi les sous-termes clos en position d'argument de `l` et `r`
  (`candidats`). Recherche meilleur d'abord (amélioration 3) : priorité = taille du terme + coût depuis son
  extrémité (étape ordinaire 1, expansive `POIDS` = 20 ; au-delà de 20, plus de changement) ; un terme est
  développé d'abord par les sens ordinaires, ses expansions seulement quand il ressort une seconde fois
  (priorité + 19) : les buts sans expansion gardent les mêmes preuves et les mêmes nombres de termes.
  `--breadth` : en largeur niveau par niveau (la plus petite frontière), niveau fini à la rencontre :
  chaîne la plus courte, mais coûteuse avec expansions. `inv (inv a) = a` 97 termes, `inv e = e` 8,
  `inv (mul a b) = mul (inv b) (inv a)` 9 étapes, 747 termes, 0,09 s (avec un coût expansif de 1 :
  25934 termes ; `--breadth` : pas trouvé en 200000) ; `mul a b = mul b a` : limite de 20000 termes, 1,1 s.
  Option inconnue refusée. Si `r` est `[*]`, chaînage arrière d'abord. « no proof found » n'est jamais
  définitif. `--complete` (amélioration 2, classe `Completion`, aussi impliquée par `--precedence S1,S2,…`
  et `--max-rules N`, 200 par défaut ; paires critiques bornées par `--max`) : complétion de Knuth-Bendix des
  équations du premier ordre (`premier_ordre` : symbole appliqué, variable jamais appliquée, ni lambda ni
  `[*]`), LPO ; précédence par défaut : chaque axiome orienté comme écrit (tête de L > autres symboles de R,
  tri topologique, contrainte cyclique ignorée), puis unaires, arités décroissantes, constantes (sinon
  Peano `adds` s'orientait à l'envers et la complétion échouait) ; inter-réduction (gauche réductible par
  la nouvelle règle → équation, droite normalisée). Chaque règle = lemme `& kbN (^v0 … ($(s ; p1 ; …)))`
  (chaîne d'instances d'axiomes et de lemmes en contexte), vérifié une fois par faith puis enregistré dans
  `faith.macros` comme l'axiome `^v0 … (L = R)` qu'il démontre (sinon chaque usage recalculerait la preuve,
  faith n'ayant pas de cache) ; axiome sans preuve nécessaire : son nom gardé. Substitution d'un filtrage
  appliquée une fois (`filtrage=True`), d'un unificateur jusqu'au bout (sinon boucle `?0 → ?1 → ?0`).
  Système complet : but décidé par formes normales (égales : preuve `$(l ; … ; r)` ; différentes et toutes
  les équations utilisées : « non » définitif, code 1) ; échec (non orientable, limites) : formes normales
  égales = preuve, sinon recherche avec les règles démontrées en plus ; lemmes utiles
  (`lemmes_utiles`) affichés, passés à `bc.verifie` et écrits par `--write` (`bc.ecrit_script`, paramètre
  `titre_lemmes`). Groupes : système classique de 10 règles (93 paires, 12 règles créées, 0,04 s),
  `inv (mul a b) = mul (inv b) (inv a)` en une étape `kb7 a b` ; `mul a b = mul b a` : non définitif ;
  `--precedence mul,inv,e` : échec (non orientable), preuve par la recherche avec les lemmes. Scripts
  `tests/scripts/axioms_commutatif.prf` (non orientable) et `axioms_divergent.prf` (`f (g^n (f x)) -> g^n (f x)`).
  Variables dans le but (amélioration 4, `surreduit`) : `l = r` avec `?x` (premier ordre ; `r` = `[*]` → code 2,
  renvoi vers les chaînages) résolu par surréduction : états (s, t) meilleur d'abord, unification d'un
  sous-terme non variable avec le côté gauche d'une règle, réponse quand s et t s'unifient ; règles de la
  complétion avec `--complete` (complète : surréduction normalisante, termes normalisés, états/réponses à
  valeur réductible écartés, réponses subsumées à normalisation près écartées), sinon sens ordinaires
  (réponses redondantes). Historiques en listes chaînées non instanciées, index des règles par signature,
  chaînes sans boucle (`sans_boucles`, sinon `;` appariait du mauvais côté). Variable libre affichée `_1`,
  preuve donnée pour `[*]`. `--answers N` (10 par défaut) ; limite 2000 états sauf `--max`. Liste jamais
  donnée pour complète. `mul ?x a = e --complete` : `x = inv a` ; `mul ?x ?y = e` : `x = inv _1, y = _1` ;
  Peano `add ?x ?y = suc (suc zero)` : 3 réponses. Limite : réponses égales seulement modulo les équations
  non écartées ; `inv ?x = a` sans fin (3,8 s pour 2000 états).
  `--ordered` (amélioration 5, implique `--complete`) : complétion ordonnée (unfailing) ; équation non
  orientable (commutativité) gardée (`comp.equations`, lemme démontré), utilisée dans les deux sens sur les
  instances décroissantes pour la LPO (`pas`, réécriture ordonnée) et dans les paires critiques (paires
  ordonnées : pas d'étape croissante au pic) ; inter-réduction aussi des équations ; équation subsumée
  (instance en une même position, `subsume_eq`) ou nouvelle règle/équation joignable sur les termes clos
  (`joignable_clos`, Martin-Nipkow : chaque partition ordonnée des variables, 4 au plus, variables comparées
  par ce rang dans la LPO, `rang_vars`) écartée. Système complet sur les termes clos : but clos décidé par
  formes normales (« non » définitif), sauf équation aux deux côtés de variables différentes (`douteux`).
  Surréduction : équations = étapes dans les deux sens, normalisation et élagage par les règles seules.
  Cache de la LPO (`cache_lpo`), `vars_fs`/`decompose_c` mis en cache. Monoïde commutatif
  (`tests/scripts/axioms_monoide_commutatif.prf`) : 3 règles + 3 équations, 1,2 s ; groupe abélien
  (`axioms_groupe_abelien.prf`) : ne termine pas (`x (y (inv x)) -> y`, … ; 40 règles 3,4 s, 80 règles 56 s),
  d'où `--max-rules` à 25 par défaut avec `--ordered` (`MAX_REGLES_ORDONNEE`, 0,1 s ; 200 sinon). Petits
  buts : recherche seule 0,05 s, `--ordered` 1,4 s (coût fixe) ; sommes de 7 termes et plus : seul `--ordered`
  trouve (la recherche atteint 20000 termes).
  Amélioration 6 (options des autres prototypes) : `--share` (`partage_preuves`) : sous-expressions de la
  preuve (termes des contextes et sous-preuves, hors fonction d'une application, sans indice libre, 3 nœuds au
  moins) apparaissant au moins deux fois dans le texte final (comptage comme `bc.partage`, par taille
  décroissante) nommées `& lemmaN (...)` si le texte raccourcit (c × (longueur − 7) > longueur + 15) ;
  lecture sans développer les définitions (`faith.macros` vidé pendant `parse`) ; aussi pour les réponses de
  la surréduction et `--write` (titre `titre_lemmes`) ; gain modeste (≈ 10 %, contextes différents à chaque
  étape). `--why` (`pourquoi`, `cherche(…, diag)`) : termes atteints de chaque côté (8 plus petits), paire la
  plus proche (`ecart`, parmi les 200 plus petits), réécritures coupées par `--max-size`, sens expansifs non
  utilisés (`--no-expand`) ou valeurs essayées (`candidats`), définitions qui ne sont pas des équations.
  Bibliothèque : un script écrit par `--write` (ou `--dump`) se relit tel quel (lemmes = équations par
  `concl`) ; testé (`bibliotheque` : `kb_ecrit.prf`, `kb3` réutilisé).
  Amélioration 7 (vitesse, mêmes sorties, 2 à 3,5 fois plus vite) : `IndexSens` (sens par signature de la
  source, ordre d'origine gardé : mêmes voisins dans le même ordre ; sources de tête non symbolique essayées
  partout) ; terme sans lambda (`contient_l`) : pas de `nf_beta`/`nf`, il est sa propre clé, taille déduite
  de celle de t (`voisins` la renvoie) ; `filtre` ne teste `libre_sous` que sous un lieur (k > 0) ;
  `unifie_po` avec `deref`/`apparait` (avant : `applique` à chaque niveau, quadratique) ; surréduction :
  `red_nouveau` ne revérifie que les sous-termes contenant une variable nouvellement liée, instance construite
  de bas en haut. Un cache de réductibilité n'aidait pas (variables renommées à chaque étape). `mul a b = mul
  b a` 20000 termes 3,2 → 1,1 s ; somme de 7 termes 1,7 → 0,5 s ; `plus a b = plus a c` 8,5 → 2,5 s ;
  `inv ?x = a --complete` 2000 états 8,7 → 3,8 s ; complétion ordonnée 1,4 → 1,2 s (reste : LPO du test de
  joignabilité close, cache vidé à chaque ordre des variables).
  Exemples `tests/scripts/axioms_groupe.prf`, `axioms_combinateurs.prf` ; 45 cas dans
  `tests/expected/equational_search/` (+ 4 scripts écrits) (`lambda` :
  pas avec `pl-v12`, qui ne calcule pas la conclusion d'une instance d'axiome sous deux lambdas). Guide
  d'utilisation : `docs/equational_search.md` (anglais) et `docs/equational_search_fr.md` (français).
  `congruence_closure.py` (demande de l'auteur) : clôture par congruence, décision de `l = r` entre termes clos à
  partir des équations closes du script (axiome `L = R` sans lambda de tête ; quantifié `^x (…)` non utilisé, listé
  `not used`) ; `python3 congruence_closure.py FICHIER.prf "l" "r" [--pl …] [--classes] [--share] [--write …]`.
  Classe `Cloture` : union-find, usages par classe, table des signatures (classe de la fonction, classe de
  l'argument) des applications curryfiées (congruence = application des preuves du noyau, aussi sur les
  fonctions : `h = k` donne `h (f a) = k a`), forêt de preuves (Nieuwenhuis-Oliveras) : preuve `s ; e1 ; … ; ek`
  le long du chemin, `ei` = nom d'hypothèse ou `P(f1,f2) P(x1,x2)` (mémoïsé) ; le `s` de tête oriente la chaîne
  (sinon l'application d'une preuve à l'envers conclurait `f2 x1 = f1 x2`). « non » définitif (code 1, état `no`)
  sauf lambda dans un terme (`[*]` compris : atome, pas de β entre classes, `u = [*]` ne donne pas `u a = a`) ;
  but à variables : code 2. Chaîne de 300 hypothèses `ci = ci+1`, `g (f c0) c300 = g (f c300) c0` : 0,06 s
  (`equational_search.py` : limite de 20000 termes, 0,5 s). 17 cas `ccl` (attendus dans
  `tests/expected/congruence_closure/`, scripts `tests/scripts/axioms_congruence*.prf`, dont `ecrit` avec
  `--write`). Guide : `docs/congruence_closure.md`, `docs/congruence_closure_fr.md`.
  Bibliothèque de lemmes (demande de l'auteur), dans `backward_chaining.py`, `forward_chaining.py`,
  `equational_search.py` et `congruence_closure.py` (code commun dans `backward_chaining.py`) : `--library LIB.prf`
  lit LIB.prf après le script (`bc.lit_script`, aussi pour la vérification par pl et `--write` ; global
  `bc.BIBLIOTHEQUE` fixé par `prepare_bibliotheque` à chaque `recherche_preuve`), ses lemmes essayés avant les axiomes
  (`lemmes_d_abord`) et enregistrés pour faith comme l'axiome `L = R` qu'ils démontrent (`fige_bibliotheque`) ;
  `--lemma NOM` : preuve trouvée et vérifiée ajoutée à LIB.prf (`lemme_si_demande`) : ligne `# NOM: énoncé
  (programme)`, définitions auxiliaires (`--share`, `kbN` de la complétion) renommées `NOM_…`, puis
  `& NOM (preuve).`, après contrôle par faith (conclusion = but, généralisé) et pl (script + bibliothèque + entrée) ;
  sinon rien n'est écrit (code 3). `--generalize C1,…` : `& NOM ^C1 … (preuve)` (forme d'un axiome `^C1 … (l = r)`) ;
  seulement une constante absente du script et de la bibliothèque (arbitraire) et présente dans le but. Refusés
  (code 2) : `--lemma` sans `--library`, `--generalize` sans `--lemma` ou avec `--share`, nom déjà utilisé,
  bibliothèque = script, but à variables. Groupe : `inv (mul a b) = mul (inv b) (inv a)` (747 termes) gardé
  `inv_mul` ; `inv (mul (mul c d) f) = mul (inv f) (mul (inv d) (inv c))` : limite de 20000 termes sans
  bibliothèque, 2 étapes (6 termes) avec ; `axioms_seq_classical.prf` : tiers exclu généralisé sur `p`, puis
  instance en une étape. Relu par pl-v12 à pl-v15. Aussi dans `hilbert.py` (lemme généralisé = schéma ;
  `axioms_prop-v10.prf` `imp p p` gardé `id`, puis `imp (imp q r) (imp q r)` : `$(id (imp q r))`) et `prove.py`
  (options contrôlées une fois dans `main`, analyse sur script + bibliothèque, transmises à chaque essai et
  affichées dans les lignes de commande ; seul l'essai qui trouve la preuve écrit le lemme, aucun avec `--plan`).
  Constante généralisable : pas un symbole des définitions lues (`bc.symboles`), une variable liée du même nom
  ne compte pas. Lemme généralisé : pl vérifie `$(NOM a b)` contre `l = r` (pl-v12 êta-réduit à tort
  `^p (imp p p)` en `imp *`), faith la forme généralisée. 42 cas `lem` (la
  bibliothèque grandit d'un cas au suivant ; attendus et 8 bibliothèques dans `tests/expected/lemma/`). Guide :
  `docs/library.md`, `docs/library_fr.md`.
  Enchaînement des méthodes (étape 1, préparation d'un script qui choisirait la méthode et les options) :
  dans les trois programmes, `main` = lecture des options (`options_defaut()`) puis
  `recherche_preuve(fichier, l, r, opts)` (pas `resout`, déjà pris par l'application d'une substitution),
  même sortie, qui renvoie un `bc.Resultat` : `code` (0/1/2/3), `etat` (`proof`, `no` définitif, `not_found`,
  `not_handled`, `check_failed`), `info`, `preuves` (commentaire, l, r, preuve), `preuve`, `lemmes`, `ignores`
  (axiomes non utilisés par la méthode : un « non » définitif ne vaut que pour les autres). Définitif : liste
  complète (`complet`), message `no proof (…)`, ou complétion décisive. `bc.toutes_reponses` et
  `es.reponses_but` renvoient toujours un code (paramètre `res` en plus) : les copies versionnées
  (`forward_chaining_6.py` …) qui importent `backward_chaining` marchent toujours. Remarque : `^x (mul e x = x)`
  est lu par le chaînage arrière comme une clause (`^x x` est `[*]`). Test : `tests/scripts/recherche_preuve.py`
  (attendu `tests/expected/recherche_preuve/api.txt`, ligne `ok   recherche_preuve api`) ; section « Calling
  the search from Python » / « Appeler la recherche depuis Python » des trois guides.
  `prove.py` (étape 2 : analyse et plan ; étape 3 : exécution) : `python3 prove.py FICHIER.prf "l" ["r"]
  [--plan] [--verbose] [--times] [--time-limit S] [--pl …] [--share] [--write …]`. Classe `Analyse` : axiomes classés (Horn, gardées,
  de valeur, à prémisse variable, équations : pas du premier ordre, permutatives comme la commutativité,
  expansives, aussi lues comme clauses ; autres définitions comme `& I [*].`) ; clause de valeur seulement si
  `V` est une marque absente de tout autre terme (`top`), sinon équation (`mul (inv x) x = e` : `e` est dans
  `mul e x = x`) ; but relationnel (`r` = `[*]` ou une marque) ou équationnel. Clauses pertinentes
  (`fc.regles`, sur les vraies clauses) : symboles de fonction, prémisses variables, argument le plus
  profond N, constantes absentes du but (`safe_logic` `imp p1 p1` : `bot, p2, p3`, comme l'option donnée à la
  main). Plan (`plan`) : Datalog → chaînage arrière puis avant ; sinon `--term-depth N, N+1, N+2` avec
  `--exclude`, puis sans exclusion, à chaque profondeur, avant `--magic` puis arrière (`--max 20000`) ; équations → `equational_search.py` (un « non »
  des chaînages ne termine pas le plan, `decisif`) ; but équationnel : `--max 2000`, `--complete` (ou
  `--ordered` si permutative), `--ordered` ; variables : surréduction. Mesures pour l'étape 3 : `--max` ne
  borne pas le temps (`safe_logic` `imp p1 p1` profondeur 3 sans `--exclude` : 33 s, échec) ; `axioms_clauses.prf`
  profondeur 4 : échec en 3,6 s, profondeur 5 : preuve en 0,06 s.
  Exécution (étape 3, `execute`, `lance_essai`) : chaque essai dans un processus fils (`multiprocessing`
  fork : état global comme `faith.macros`, essai arrêté proprement), sortie capturée (`--verbose` : affichée,
  lignes `  | `), au plus `--time-limit` s (10 par défaut) ; arrêt à la première preuve (réponses pour un but à
  variables ; sortie de l'essai affichée, puis sa ligne de commande) ou à un « non » définitif (`decisif`) ;
  `--pl`, `--share`, `--write` transmises à chaque essai. Code : celui de l'essai qui réussit, 1 sinon.
  `safe_logic` `imp p1 p1` : essai 2 ; `axioms_clauses.prf` : essais 1-2 échouent (3,6 s), essai 3 (`--magic`) ; somme de 8 termes
  du monoïde commutatif : essai 1 (`--max 2000`) échoue, essai 2 `--ordered` 1,1 s ; `axioms_combinateurs.prf` `f a` :
  « non » des chaînages pas définitif, réécriture à l'essai 3. Le résultat peut dépendre de la vitesse de la
  machine (limite de temps). 36 cas (`pv` : plans ; `pvr` : exécutions avec `--pl`, dont `--time-limit 1`,
  `--verbose`, `--write` ; attendus dans `tests/expected/prove/`). Guide : `docs/prove.md`, `docs/prove_fr.md`.
  Étape 4 : `tests/prove_eval.py [--time-limit S] [--only]` (pas dans `run_tests.sh`, ≈ 5 min) : chaque but des
  cas de test des trois programmes (`run_tests.sh`, `rpa_tests.sh`, `forward_chaining_tests.sh`) lancé par
  `prove.py` sans option, code comparé au meilleur cas de test. 82 buts (avant `axioms_lob_search.prf`) : 62 preuves et 17 « non » comme les
  tests, 3 cas d'erreur des tests traités autrement ; toutes les preuves trouvées. Défaut trouvé et corrigé :
  but sans constante (`imp ?x ?x`) → toutes exclues ; maintenant la première constante (`a.gardee`, `p1`) est
  gardée (cas `constante_gardee`, `run_constante`). 212 s en tout (plan d'alors), surtout les échecs (jusqu'à 47 s : tous
  les essais). Ligne « Not sure… / Pas sûr… » vers `prove.py` dans la section 6 des trois guides.
  `--write` identique au script d'entrée ou `--pl` qui n'est pas un exécutable : refusés d'emblée (code 2,
  cas `ecrit_entree`, `pl_absent`) ; avant, chaque essai refusait et le plan finissait sans preuve (code 1).
  Guide : `--pl`, `--share`, `--write` détaillées (ce qu'elles font, quand les utiliser, exemples).
  `scripts/axioms_lob_search.prf` : théorème de Löb écrit pour la recherche (`lob.prf` : MP `imp [*] = [*]` et inconnues
  `_`, inutilisables par la recherche) ; MP et nécessitation `A1 ^x (x (nec x) = [*])` en clauses, B1/B2 en
  règles (AI, AK, AS omis), phrase de Löb en deux implications LS1/LS2. `forward_chaining.py … "C" --term-depth 4
  --magic` : 4,7 s (exemple `magic_lob`) ; chaînage arrière profondeur 4 : 23 s, preuve longue. Plan de
  `prove.py` modifié pour lui : sans exclusion, à chaque profondeur N, N+1, N+2, `forward_chaining.py --magic`
  puis chaînage arrière (avant : `--magic` seulement à N+2 après tous les essais en arrière, 100 s ici) ;
  `prove.py axioms_lob_search.prf C` : essai 6 (`--term-depth 4 --magic`), 27 s (cas `pv lob` : plan). `prove_eval.py` :
  83 buts, mêmes résultats plus la preuve de Löb ; 295 s au lieu de 212 (échecs jusqu'à 68 s au lieu de 47) ;
  `axioms_clauses.prf` `thm (imp p1 p1)` trouvé par `--magic` profondeur 5 (essai 3), peano par `--magic` (essai 1).
  Patch non appliqué (amélioration 1, gain jugé trop faible par l'auteur) : `python/prove_1_skip.patch`
  (`cd pl && git apply python/prove_1_skip.patch`) : essais sautés quand un essai fini sans preuve ni limite
  en donne déjà le résultat (`Resultat.ecartes`, rien d'écarté pour l'exclusion ou pour la profondeur ;
  chaînage arrière et avant `--magic` = même point fixe borné) ; `prove_eval.py` 240 s au lieu de 295.
  Axiomes seuls (demande de l'auteur : les scripts de `scripts/` mêlent axiomes et démonstrations, ils ne sont
  pas faits pour être donnés à `prove.py`) : `python/axioms.py FOO.prf …` écrit `axioms_FOO.prf` à côté
  (`--check` : dit seulement ce qui est gardé) ; énoncé = de `&` (ou début d'expression) au `.`, sur plusieurs
  lignes s'il le faut ; axiome = définition contenant `=` (au sommet ou sous des prémisses, clauses gardées),
  sans opérateur de preuve (`` ; $ / \ ` ? @ ~ | ``, inconnue `_`) ni nom d'axiome ou de théorème défini avant ;
  définition de terme (sans `=` : `I [*]`, combinateurs, `plus (Y rplus)`) gardée ; théorème
  (`Step3 $(A3 (nec L) C)`, `conclusion _`) et ligne sans `&` (expression) écartés ; lignes copiées telles
  quelles avec les commentaires juste au-dessus et les lignes vides séparant les groupes. Pas de copie
  sans axiome (`fac`, `fact`, `int`, `mu`, `rep`, `eval_preuves`, `skk-new`, `skk-np-b`). 22 scripts
  `scripts/axioms_*.prf` écrits, relus par `pl-v15` sans erreur. Scripts déjà réduits aux axiomes renommés
  `axioms_*.prf` (demande de l'auteur ; avant : `clauses.prf`, `lob_search.prf`, `famille.prf`, les 15 de
  `tests/scripts/` sauf `order.prf` et `reduce_unknown.prf`, sans axiome) ; références mises à jour (scripts
  de test, attendus, guides, commentaires des programmes courants ; pas dans les copies versionnées ni les
  patchs). `mp.prf` : point final ajouté à la définition de `MP` (avant, `& A1 …` en faisait partie et `A1`
  était écarté) ; même sortie de pl. Tests de `prove.py` (`pv`, `pvr`) sur `axioms_safe_logic.prf` au lieu de
  `safe_logic.prf` (sorties : seul le nom change) ; `prove_eval.py` donne `axioms_FOO.prf` quand il existe
  (15 buts), mêmes codes. Relancé après le renommage : 83 buts, 82 sur un `axioms_*.prf` (le dernier sur
  `kb_ecrit.prf`, écrit par un test), mêmes codes (0 → 0 : 63, 1 → 1 : 17, 2 → 0 : 1, 2 → 1 : 2), Löb
  toujours à l'essai 6 (27,6 s) ; 305 s en tout (295 avant), échecs jusqu'à 70 s. Cas `prove axioms` : `axioms.py` relancé sur une copie de `scripts/`, sortie
  (`tests/expected/prove/axioms.txt`, les deux `axioms_` de `scripts/` : rien à retirer) et 22 fichiers identiques. `prove.py axioms_lob.prf C` : pas de preuve
  (MP `imp [*] = [*]`, nécessitation `nec [*] = [*]`, LS équation). Guide : « Give it the axioms only ».
  Défauts trouvés en lançant `prove.py --plan` sur les 22 `axioms_*.prf` (corrigés) : (A) `axioms_contrad-v12`,
  `-v8-d`, `_sans_barres` : lecture sans fin, même avec `--plan` (`bc.en_clause` normalisait `c = Y [imp * false]`
  par `faith.nf`, 200000 étapes sur un terme qui grandit) ; maintenant `bc.nf_axiome` (borne `bc.PAS_AXIOME`
  = 500 étapes, 0,1 s ; les axiomes des scripts en demandent au plus 3), aussi dans `es.en_equation` : axiome
  sans forme normale ignoré par les trois programmes (`bc.SANS_FORME_NORMALE`), rangé par `prove.py` sous
  « without a normal form » (`Y`, `defc`). (B) `prop-v10.prf` : parenthèse fermante manquante dans `AK`
  (ajoutée, même sortie de pl ; `axioms_prop-v10.prf` régénéré) ; `prove.py` plantait (`IndexError`) :
  `bc.ErreurLecture` levée par `lire_axiomes` (nom de la définition) et `lire_but`, message et code 2.
  Cas `sans_forme_normale`, `def_illisible` (`tests/scripts/illisible.prf`), `but_illisible`. Axiomes écrits pour le noyau
  (premier remède, demande de l'auteur) : `MP (imp [*] = [*])` était lu par les chaînages comme le fait inutile
  `imp [*]`, pas compté parmi les ignorés : `axioms_prop-v10.prf` `imp p p` donnait un « non » définitif faux.
  Maintenant `bc.en_clause` (sur `en_clause_brute`) ignore une clause dont le corps n'est pas une lambda mais
  en contient une (`bc.STYLE_NOYAU`, message `bc.raison_ignore` : « a lambda term such as [*] in the clause ») ;
  conclusion elle-même lambda (`& I [*].`, `^x (mul x e = x)`) inchangée (sinon 46 tests changeaient). Concerne
  `MP` de `axioms_lob`, `ltn`, `mpn`, `prop-v10`, `A1` de `axioms_lob`, `teu` de `axioms_paradoxes`. Pour
  `prove.py` c'est une équation : « non » des chaînages pas définitif ; `imp p p` maintenant démontré à l'essai 7
  par réécriture (`MP` à l'envers : `imp p p = imp [*] (imp p p)`, puis `AK`, `AS`), vérifié par faith et pl.
  `axioms_lob.prf C` : toujours rien. Cas `style_noyau` (bc), `run_style_noyau` (pvr).
  Patch non appliqué (règle dérivée, commit 083a9df annulé : gain jugé trop faible par l'auteur, échecs de
  `lob` 29 à 57 s au lieu de 1,5 s ; sens de `imp [*] = [*]` à revoir par l'auteur dans `ltn` et `lob`) :
  `python/regle_derivee.patch` (`cd pl && git apply python/regle_derivee.patch`) : axiome `C[[*], …] = [*]`
  → règle « de x1 … xk, conclure C[x1 …] », preuve `$(C[H1, …] ; A)` (comme `L3` de `ltn.prf`) ; aussi
  équation pour `prove.py`. `axioms_ltn` `nec f`, `axioms_prop-v10` `imp p p`, `axioms_mpn` `Q` : essai 1.
  La clause `^p ^q (imp p q (p q) = [*])` n'est PAS équivalente à `imp [*] = [*]` (aucune ne se déduit de
  l'autre).
  `hilbert.py` (prototype, demande de l'auteur) : recherche à la Hilbert,
  saturation en avant sur des formules (fait `A` = `A = [*]`), modus ponens primitif ; `python3 hilbert.py
  FICHIER.prf "but" [--term-depth N] [--max N] [--imp S] [--pl …] [--write …] [--trace]`. Axiomes : schémas
  `^x… (F = [*])` sans lambda (`$(Nom t…)`) ; `S [*] = [*]` écrit pour le noyau, `S` l'implication (symbole
  binaire ailleurs, ou `--imp S`) = modus ponens, preuve `$(MP B ; (S HA B ; HAB))` (`L3`, `L4` de `ltn.prf`) ;
  `S` autre (`A1 (nec [*] = [*])` de `lob.prf`) = règle unaire `$(S HA ; A1)` ; `^x… (p1 (… C)) = [*]` à
  prémisses variables liées (`Nec`) = règle, `$(H R ; Nec t…)` (`L2`) ; le reste ignoré et affiché (clause
  de Horn lue comme une formule). Semi-naïf, index par tête, faits au renommage près (fait variable `x`
  admis : nécessaire pour `ltn` `f`), preuve reconstruite à la fin ; « no proof found » jamais définitif.
  `axioms_ltn` `f` : 6 étapes, 0,04 s (la preuve de `ltn.prf` ; les autres programmes échouent) ; `nec ?x`,
  `axioms_prop-v10` `imp p p` (5 étapes), `axioms_mpn` `Q` ; `axioms_lob` `C` : rien (`LS` équation
  ignorée ; coût quadratique : 500 faits 1,5 s, 1000 faits 4 s, 2000 faits 20 s). 12 cas (`hb`, attendus dans
  `tests/expected/hilbert/`, dont `ecrit` avec `--write`). Guide : `docs/hilbert.md`, `docs/hilbert_fr.md`.
  Dans `prove.py` (demande de l'auteur) : `recherche_preuve` (`bc.Resultat`, état jamais `no`) ; but
  `l = [*]` et modus ponens écrit pour le noyau trouvé par `hb.Axiomes` (avec au moins un schéma :
  `Analyse.hilbert`, ligne « modus ponens written for the kernel ») → premier essai `hilbert.py --max 1000`
  (`MAX_HILBERT`, échec en 4 s sur `axioms_lob`) ; `--share` pas transmise. `axioms_ltn` `f` et
  `axioms_prop-v10` `imp p p` : essai 1 (avant : rien, essai 7). Cas `pv hilbert`, `pvr run_hilbert` ;
  `run_style_noyau` changé (essai 1 au lieu de 7).
  `simp.py` (demande de l'auteur : simplification intégrée à `prove.py`) : réécriture vers les formes normales,
  sans recherche ni complétion ; `python3 simp.py FICHIER.prf "l" ["r"] [--pl …] [--max-steps N] [--trace]
  [--write …] [--library …]`. Règles : équations du premier ordre (script + bibliothèque) orientées par la LPO
  (`es.Completion`, précédence par défaut de `--complete`), non orientables (commutativité) laissées de côté et
  affichées ; clause `… = V` pas une règle si V est une marque (`vraies_valeurs`, critère de `prove.py`). Étape
  la plus à gauche et la plus haute (`comp.pas`), bornée par `--max-steps` (1000). Formes normales égales : preuve
  `$(l ; étapes ; étapes de r à l'envers)` (code 0) ; différentes : non définitif (code 1) ; un seul terme : sa
  forme normale ; but à variables ou pas du premier ordre : code 2. Option `--simp` (`colle`) : `equational_search.py`
  simplifie les deux côtés, cherche sur le but simplifié, recolle `$(l ; étapes ; (preuve) ; étapes à l'envers)` ;
  `backward_chaining.py` et `forward_chaining.py` (but clos) simplifient le but et les clauses de Horn/de valeur
  non gardées (`simplifie_clauses` : lemme `& simpN (^v0 … ($(C' ; étapes jusqu'à C ; A v0 …)))`, enregistré pour
  faith comme `^v0 … (C' = V)`, passé à pl devant les lemmes de `--share`), recollent `$(l ; étapes ; (preuve))`.
  `prove.py` : analyse (règles, `can be simplified`, clauses simplifiables) ; but équationnel clos qui se
  simplifie : essai 1 `simp.py`, puis les essais `equational_search.py` avec `--simp` ; but relationnel clos dont
  le but ou des clauses se simplifient : chaînages avec `--simp`. `axioms_combinateurs.prf` `f a` : essai 1 au lieu
  de 3. Changements d'attendus de `prove.py` : ligne des règles dans l'analyse (`groupe`, `seulement_eqs`,
  `commutatif`, `melange`), `run_melange`, `run_ordonne` (essai 1 `simp.py` puis `--ordered --simp` à l'essai 3),
  `lem pv_lu`/`pv_plan` (`inv_mul` de la bibliothèque : `simp.py` à l'essai 1, même preuve). Script
  `tests/scripts/axioms_simp_mixte.prf` ; 11 cas `sp` (attendus `tests/expected/simp/`, dont `ecrit.prf`), 3 `eqs`,
  4 `bc`, 2 `fc`, 4 `pv`/`pvr` `simp*`. Guide : `docs/simp.md`, `docs/simp_fr.md`.
  Ordre supérieur (demande de l'auteur : unification de Miller, bêta-réduction, compteur) : `backward_chaining.py
  --higher-order` (`ORDRE_SUP`, remis à faux après chaque `recherche_preuve`) : `unifie` → `unifie_os` (motifs de
  Miller sous k lieurs : `?F x1 … xn`, xi indices locaux distincts, solution `^x1 … ^xn t` ; autre indice local :
  pas de solution ; êta-dilatation lambda contre non-lambda ; élagage `?F x… = ?F y…` et intersection pour deux
  variables, variables fraîches `FRAIS_OS` ≥ 10⁹), `resout` → `resout_os` (forme normale βη, `nf_os`, borne
  `PAS_OS`) ; hors motif (`?F a`, `?f ?t`, `?F x x`) : unification structurelle comme sans l'option (MP de
  `safe_logic.prf`), marquée `INCOMPLET` (« non » et liste de réponses non définitifs, message « higher-order
  unification incomplete (non-pattern case) ») ; conclusion `?f t…` permise ; clause ignorée seulement pour `[*]` sous
  une application (`contient_ident`) ; `--term-depth` : sous un lieur, sous-terme à indices locaux généralisé en motif
  `?G x…`. Incompatible avec `--simp` (code 2) ; pas dans `forward_chaining.py`. Sans l'option, `Comp ^t ^f (f t (in t
  (set f)) = [*])` donne un « non » définitif faux pour `in a R` (prémisse non réduite ; mode du premier ordre
  inchangé). `scripts/axioms_seq_ho.prf` : calcul de `axioms_seq_quant.prf` en syntaxe d'ordre supérieur
  (`all (^x (p x))`, instance `f t`), variables propres `par n` par compteur (`sq n G D`, comme Peano), candidates
  `cand` (termes clos des atomes, quantificateur ouvert par la constante `o`, `cl` sans `o`) ; plus de `sub`, `v z`,
  `ce f` ; mêmes verdicts que `axioms_seq_quant.prf` sans `--term-depth` (0,07 à 1 s ; `deux` 1 s) ; sans l'option,
  `distr` : « non » définitif faux. `prove.py` : axiomes d'ordre supérieur (`bc.clause_ordre_superieur` : variable
  appliquée dans un argument, prémisse par prémisse, ou lambda contenant une variable ; lambda close = constante)
  → essais du chaînage arrière avec `--higher-order`, chaînage avant retiré ; seuls `axioms_seq_ho.prf` et
  `axioms_ordre_sup.prf` détectés. Tests : `tests/scripts/axioms_ordre_sup.prf` (10 cas `bc os_*`), 11 cas `bc seqho_*`,
  `tests/scripts/ordre_sup.py` (12 paires, attendu `tests/expected/backward_chaining/ordre_sup_unification.txt`), `pv
  ordre_sup`, `pvr run_ordre_sup` (essai 4 : l'exclusion de `a` gêne), `pvr run_ordre_sup_os` ; `prove axioms` : ligne
  de `axioms_seq_ho.prf` ajoutée. Preuves vérifiées par pl-v12 à pl-v15. Guide : `docs/higher_order.md`,
  `docs/higher_order_fr.md`.
  `prove_eval.py` : les affectations du fichier de tests (`Q=…`, `PZ="…"; PT="…"`, `SG=…`) sont maintenant suivies
  (`affecte` ; avant, `$Q` des scripts de séquents restait tel quel : 53 buts illisibles comptés « 0 → 1 ») ; valeurs
  fixes de `VARIABLES` (`T`, `ROOT`, `TMP`…) gardées. 176 buts : 0 → 0 : 118, 0 → 1 : 4 (séquents testés à
  `--term-depth 12` ou 14 : `pa_2fois2`, `ensq_russell_thm`, `ensq_x`, `ensq_coupe_libre`, hors de portée du plan
  N…N+2), 1 → 0 : 1, 1 → 1 : 44, 2 → 0 : 2, 2 → 1 : 2, 2 → 2 : 5 ; 1033 s. Les 14 buts où simp intervient : tous
  démontrés (≤ 1,6 s).
  `scripts/axioms_seq.prf` (demande de l'auteur : logique classique avec des règles seulement, sans schéma
  d'axiome) : calcul des séquents G3c à plusieurs conclusions, `seq G D` (listes `nil`/`cons`), règles Ax,
  BotL, ImpR, ImpL (formule décomposée retirée par `sel` : prémisses plus petites, la recherche termine ;
  pas de coupure = pas de MP, sous-formules du but) et règle de Löb GL (`bx G E` : les `nec B` de G suivis
  de B) ; théorème = `seq nil (cons F nil)`. `backward_chaining.py` : AK, AS (`--term-depth 6`, 0,14 s), double
  négation, Peirce, `imp (imp p q) (imp (imp (imp p bot) q) q)`, axiome de Löb, A2, K (profondeur 7),
  `nec (imp p p)` démontrés ; `imp (imp p q) q`, `p`, `imp (nec p) p` : « non » définitif ; `HYP, nec HYP |- C`
  démontré, `HYP |- C` non. Première version à une conclusion (Id, ImpL sans retrait, réduction à
  l'absurde) : AS sans réponse après 300 s (contextes qui grandissent, « A pas déjà dans G » inexprimable
  en Horn). Limite : théorie de `lob.prf` en hypothèses (LS1, LS2, HYP et leurs `nec`, 6 formules) : rien
  en 300 s à la profondeur 8 (les listes augmentent la profondeur des termes, et leurs permutations
  multiplient les appels). `prove.py` : Peirce essai 1, K essai 3. 6 cas `bc seq_*`.
  `scripts/axioms_seq_classical.prf` (demande de l'auteur) : même calcul pour la logique classique seule,
  avec `and`, `or`, `not` (règles AndL/R, OrL/R, NotL/R), atomes quelconques (pas de `bx`). Tiers exclu,
  double négation, Peirce, De Morgan (trois sens essayés), distributivité, contraposée, AS, `p et non p
  -> q` démontrés (0,05 à 0,13 s) ; `or p q`, `(p -> q) -> (q -> p)`, `(p ou q) -> (p et q)`, `not (imp p q)` :
  « non » définitif. `--term-depth` trop petit = lent, pas un échec rapide (appels généralisés) : De Morgan
  profondeur 5 plus de 120 s, 6 : 0,08 s ; `prove.py` : essai 4 (`--term-depth 6`, après 30 s de limites).
  4 cas `bc seqc_*`. Paradoxe de Curry : `c = (^x (imp (x x) bot)) (^x (imp (x x) bot))` ; `seq nil (cons c nil)`
  lisait le but sans fin (`nf` à 200000 étapes sur un terme qui grandit) ; maintenant `bc.lire_but` borne la
  normalisation du but (`bc.PAS_BUT` = 500 étapes, comme les axiomes) : `ErreurLecture` « has no normal form
  within 500 steps », interceptée dans `recherche_preuve` des cinq programmes (`error: …`, code 2 ; avant,
  `backward_chaining.py`, `forward_chaining.py` et `equational_search.py` finissaient par une trace Python, code 1,
  aussi pour un but aux parenthèses déséquilibrées). Cas `bc seqc_curry`, `bc but_illisible`, et
  `but_sans_forme_normale` pour `fc`, `eqs`, `pv`, `hb`.
  Définition illisible (parenthèses déséquilibrées) : `bc.ErreurLecture` de `lire_axiomes` interceptée aussi dans
  `recherche_preuve` des trois programmes (avant : trace Python, code 1) ; cas `def_illisible` pour `bc`, `fc`, `eqs`.
  Coupure (demande de l'auteur) : `scripts/axioms_seq_cut_curry.prf` : calcul de `axioms_seq_classical.prf`,
  phrase de Curry `c = (c -> bot)` en constante avec règles de dépliage UnfL/UnfR (le terme lambda n'a pas de
  forme normale), coupure NON gardée sur `c`, imbrication bornée par niveaux (`seq` sans coupure, `seq1`, `seq2` ;
  coupure essayée à chaque appel : recherche sans fin) ; `seq2 nil (cons bot nil)` démontré (0,2 s, la coupure
  remplace la contraction : `c, c |- bot` dérivable, `c |- bot` non sans coupure). `scripts/axioms_seq_cut.prf` :
  coupure gardée par `prop A` (formule bien fondée : `p`, `q`, `bot`, `imp`) et déclarée par `coupe A` (coupure
  analytique : avec une formule de coupure variable, `|- q` de `|- p`, `p |- q` : rien en 100 s) ; axiomes de
  théorie `Hp`, `Hpq` : `seq1 nil (cons q nil)` démontré, `seq` sans coupure : non ; `coupe c` déclarée mais
  `prop c` : non, donc `seq2 nil (cons bot nil)` : non définitif. Élimination des coupures gardées (récurrence sur la
  formule de coupure) : esquisse, non vérifiée. 5 cas `bc cut_*`.
  `scripts/axioms_seq_intuitionistic.prf` (demande de l'auteur) : logique intuitionniste, G4ip de Dyckhoff (LJT,
  1992) ; `seq G C` à UNE conclusion (formule, pas liste), `|- F` = `seq nil F` ; `imp`, `and`, `or`, `bot` (non A =
  `imp A bot`) ; implication à gauche selon l'antécédent (ImpLMp : modus ponens, A quelconque dans le contexte, Dyckhoff
  le veut atomique ; ImpLBot, ImpLAnd, ImpLOr, ImpLImp) ; formule décomposée retirée, pas de contraction ni de contrôle
  de boucle. `--term-depth 6` : AK, AS, `p -> non non p`, non non (tiers exclu), contraposée, triple négation, De
  Morgan (non (p ou q) -> …), distributivité, non non Peirce, hypothèses démontrés (≤ 0,08 s) ; tiers exclu,
  double négation, Peirce, contraposée inverse, De Morgan (non (p et q) -> non p ou non q), Dummett : « non »
  définitif (tous démontrés par `axioms_seq_classical.prf`). `prove.py` : De Morgan essai 2 (10 s), Dummett « non »
  à l'essai 1. 7 cas `bc ipc_*`.
  `scripts/axioms_seq_quant.prf` (demande de l'auteur : logique classique avec quantificateurs) : G3c plus `all f`,
  `ex f` ; termes `a`, `b`, `c`, `f t`, prédicats `p t`, `q t`, `r t u`, atomes `P`, `Q` ; indices de De Bruijn,
  substitution explicite `sub n t F F'` ; AllR/ExL : termes témoins `ce f`, `wi f` ; AllL/ExR : candidates `cand`
  (termes clos sous-termes d'arguments d'atomes du séquent, ou `elem a`). Contraction : garder la formule (G3c de
  Kleene) ne termine pas, même à `--term-depth 4` (la liste grandit : `p a`, `p a`, ...) ; une multiplicité globale
  de 2 fait passer `distr` de 0,2 s à 10 s. D'où la multiplicité écrite dans le but : `all`/`ex` servent une fois,
  `allm n f`/`exm n f` n + 1 fois (par branche). Démontrés (≤ 0,7 s) : instanciation, distribution, `ex all -> all
  ex`, lois classiques (non all -> ex non, domaine constant, déplacement de quantificateur, all -> ex), buveur avec
  `exm (s z)`, deux instances avec `allm (s z)` ; « non » définitif : `all ex -> ex all`, buveur avec `ex`, deux
  instances avec `all`. 12 cas `bc seqq_*`.
  `scripts/axioms_seq_peano.prf` (demande de l'auteur : arithmétique de Peano avec quantificateurs) : G3c avec `zero`,
  `succ`, `plus`, `times`, `eq`, quantificateurs de `axioms_seq_quant.prf` ; variables propres `par n` numérotées
  par un compteur (`sq n G D`, le but `seq G D` le part de `z`) : les témoins `ce f` contiennent leur formule et
  deviennent très profonds avec des quantificateurs imbriqués (injectivité : profondeur 17 au lieu de 9,
  associativité hors d'atteinte). Égalité : Refl, InjL, ZsL/SzL ; calcul DefR/DefL (un pas des équations de
  `plus`/`times`, `rd`) ; réécriture RwR1/RwR2 avec une hypothèse `eq u w` dans les deux sens, seulement vers un
  terme de taille inférieure ou égale (`sz`) : sinon `0 + c = c` réécrit `c` en `0 + c`, ... (0 + x = x : 10 à
  40 s au lieu de 0,1 s) ; strictement inférieure bloque l'hypothèse d'induction de `S x + y = S (x + y)`.
  Induction Ind sur `alli f` seulement (`all` : AllR, sans induction) : sinon essayée sur chaque `all`
  (injectivité 6 s au lieu de 0,1 s). Démontrés (≤ 0,5 s) : 2 + 2 = 4, 2 * 2 = 4, S x <> 0, injectivité,
  0 + x = x, S x + y = S (x + y), associativité, 0 * x = 0, 1 * x = x, S x <> x, x = 0 ou successeur ;
  « non » définitif : 2 + 2 = 2, 0 + x = x sans induction, pour tout x x = 0. Limites : réécriture seulement à
  droite, pas de lemme trouvé ; commutativité avec les deux lemmes en hypothèses : étape seule 15 s, but complet
  rien en 5 min. Axiome `^n (leq z n = [*])` ignoré par la lecture (variable seulement en dernière position) : écrit
  `leq n n` et `leq m n -> leq m (s n)`. 12 cas `bc pa_*`.
  `scripts/axioms_seq_peano_thm.prf` (demande de l'auteur : règle « utiliser un théorème ») : calcul de
  `axioms_seq_peano.prf` copié sans changement, plus le but `seqt L G D` (L : liste de théorèmes) ; Thm :
  `seq nil (cons A nil)` et `seqt L (cons A G) D` donnent `seqt (cons A L) G D` (coupure à prémisse gauche de
  contexte vide, seulement à la racine, formule de coupure donnée dans le but) ; ThmEnd : `seqt nil G D` si
  `seq G D`. Chaque théorème sert une fois. `(0 + x) + 0 = x` (`all`, sans induction) : avec 0 + x = x 0,2 s,
  sans : « non » définitif ; `0 + 0 * x = 0` avec deux théorèmes 1 s ; `x = 0` donné comme théorème : « non »
  définitif ; prémisse lue dans une bibliothèque (`--lemma zero_plus`, puis `--library` : preuve deux fois plus
  courte) ; `1 + x = S x` avec 0 + x = x et S x + y = S (x + y) : démontré en 30 s environ (hors tests).
  4 cas `bc pth_*`, 2 cas `lem pth_*` (bibliothèque `tests/expected/lemma/lib_peano.prf`).
  `scripts/axioms_sets.prf` (demande de l'auteur : théorie naïve des ensembles gardée, version limitée sans
  quantificateurs) : calcul G3c de `axioms_seq_classical.prf`, appartenance `in t S`, compréhension au premier ordre
  `def (in t S) F` par constructeur (`inter`, `union`, `compl`, `diff`, `empty`, ensemble de Russell `R` :
  `def (in t R) (not (in t t))`), dépliage UnfL/UnfR ; `prop` (ensembles de base `A`, `B`, connecteurs, dépliage
  `Pdef`) ; coupure déclarée (`coupe (in R R)`) à niveaux, gardée par `prop` (`seq1`, `seq2`) ou NON gardée
  (`useq1`, `useq2`). Compréhension avec lambdas (`in t (set p)` ssi `p t`) impossible : la recherche ne
  bêta-réduit pas les appels après unification (`prop (p t)` reste une application). Démontrés : inclusions
  (`imp (in a S) (in a T)`, `a` élément quelconque) commutativité de `inter`, De Morgan (profondeur 7 ; 6 : rien en
  40 s), distributivité, `diff`, vide, tiers exclu ; « non » définitif : `union` inclus dans `inter`, `|- R dans R`,
  `|- non (R dans R)`, `prop (in R R)`, `|- bot` avec coupure gardée ; coupure non gardée : `|- bot` (paradoxe de
  Russell, preuve vérifiée par faith, pl-v15, pl-v12). 8 cas `bc ens_*`.
  `scripts/axioms_types.prf` (demande de l'auteur) : lambda-calcul simplement typé (`arr`, `prod`, `sum`, `top`,
  `bot`, `nat`) ; termes objets au premier ordre avec indices de De Bruijn (`var z`, `var (s z)`, `lam m`, `app m n`,
  `pair`, `fst`, `snd`, `inl`, `inr`, `case`, `unit`, `abort`, `zero`, `succ`, `iter`) : avec des noms, la recherche
  unifierait deux noms liés différents ; contexte = liste de types (`nth`). `type G M A` (tous les termes, à la
  Curry) : vérification et inférence (`?T` : type principal, `_1`, `_2`), `lam x. x x` et `succ (lam x. x)` sans type
  (liste complète). `chk`/`syn` (typage bidirectionnel des termes normaux) : recherche de terme = recherche de preuve
  (Curry-Howard) ; K, `p et q -> q et p`, les 2 termes normaux de `p -> p -> p` trouvés (≤ 0,5 s) ; Peirce : 0
  réponse, liste complète. Avec `type`, la recherche d'un terme explose (rien en 40 s pour `p -> p`). Limites :
  un terme de type S demande la profondeur 9 et atteint la limite (2 000 000 appels, 110 s ; `--magic` : 100 000) ;
  `p ou q -> q ou p` 5,3 s, `non p -> p -> q` profondeur 7 13 s ; le terme S est vérifié aussitôt par `chk`.
  11 cas `bc typ_*`, `hab_*`, `chk_s`.
  `scripts/axioms_sets_quant.prf` (demande de l'auteur : théorie des ensembles gardée avec quantificateurs) : G3c
  plus `all f`, `ex f` et la compréhension sur toute formule (`set f`, Russell `R = set (not (in (v z) (v z)))`) ;
  variables liées en indices de De Bruijn, instanciation par la substitution explicite `sub n t F F'` (`Dset`).
  AllR/ExL : variable propre = terme témoin à la epsilon de Hilbert (`ce f`, `wi f`) ; AllL/ExR : instance parmi les
  candidates `cand` (termes clos du séquent arguments de `in`, filtrés par `cl z t`, ou `elem a`, `elem b`) : appels
  toujours clos, un `t` libre faisait exploser la recherche. Formule décomposée retirée : chaque quantificateur sert
  une fois (pas de contraction). `pr` (ensembles sûrs `pset`) ; l'appartenance à un ensemble variable n'est jamais
  une proposition. Coupure déclarée `coupe X` (X = compréhension pour R), gardée par `pr` ou NON gardée. Démontrés
  (≤ 0,8 s) : inclusions, compréhension, `all` sur `and`, `non ex -> all non` (profondeur 10 ; 8 : rien en 60 s),
  vide, théorème de Russell (profondeur 14), et `|- X` ET `|- non X` sans coupure ; transitivité de l'inclusion
  8,5 s (hors tests) ; « non » définitif : `ex -> all`, `pr X`, `|- bot` avec coupure gardée ; coupure non gardée :
  `|- bot` (paradoxe de Russell). 12 cas `bc ensq_*`.
- `scripts/id.prf`, `id.mm`, `id.dk`, `id_shallow.dk` (demande de l'auteur : comparaison avec Metamath et Dedukti) :
  `p -> p` en système de Hilbert (K, S, MP sans gardes `prop`) dans les trois langages ; `id.prf` vérifié par pl-v15 et
  faith (assertion vraie ; copie `axioms_id.prf`), `id.mm` vérifié à la main, `id.dk` et `id_shallow.dk` (implication
  par réécriture, preuve `p => x => x`) non vérifiés (pas de dkcheck). `scripts/hyp.mm` (demande de l'auteur) : hypothèses
  `$e` de Metamath, règles `a1i` et `syl` démontrées puis `syl` utilisée deux fois (`chain`), vérifié à la main ; pendant `scripts/hyp.prf` (vérifié par pl-v15 et faith,
  copie `axioms_hyp.prf`) : `a1i` en schéma de clause scellé `A1I` ; `syl` pas démontrable comme clause (enchaînement
  sous hypothèses ouvertes : raisonnement par cas sur `thm x`), démontrée pour H1, H2 axiomes sur p, q, r, réécrite pour `chain`. `scripts/hyp_schema.prf` (auteur) : schémas
  à hypothèses `^H1 ^H2 ^p … (…)` instanciés par `@` (RED : conclusion de la preuve réduite, vérifiée avec les vraies
  hypothèses ; mauvaises hypothèses : terme bloqué ; `$` : bloqué), copie `axioms_hyp_schema.prf`. `@` ajouté à
  `faith.py` (demande de l'auteur : nœud `('red', P)`, `concl(nf(P))`) ; test `tests/scripts/assert_red.prf` (pl-v15
  et faith, code 2), section 5 de `docs/assertions*.md`. faith lit `^v b` comme pl (demande de l'auteur :
  `abstraction`, `abstrait`) : v expression quelconque (symbole, nom défini, terme), occurrences remplacées aussi dans
  les noms définis avant (capture), êta à la lecture ; avant, portée lexicale (pl et faith divergeaient) ; affichage
  sous une lambda maintenant `k x` comme pl (attendus faith `assert`, `assert_scelle`). Test
  `tests/scripts/abstraction.prf` (pl-v15 et faith, code 0). Guide de `@` et de `^v b` : `docs/red.md`, `docs/red_fr.md`. Export vers Dedukti (demande de l'auteur : interopérabilité) :
  `python/dedukti_export.py FICHIER.prf [-o SORTIE.dk] [--check DK] [--fuel N]` : théorie du noyau (`tm`, `app`, `lam` en
  HOAS, `equ` `semi` `dol` `red`, jugement `eq L R`, `refl` `sym` `trans`, congruences, `beta`, `eta`), un axiome-schéma par
  nœud axiome (sur ses indices libres), un théorème par définition et expression (type = conclusion de faith ; `$` = étapes
  β/η, `;` = cas d'appariement) ; `@` : nœuds axiomes remplacés par des marques avant la réduction, instance = schéma
  appliqué ; lemme scellé démontré par sa preuve (aussi sous lambda et sous `@` : `abstrait` de faith enveloppé) ; refusés
  (code 2) : opérateurs que faith ne lit pas (`/ \ ? ~ ` ! % +`, `_`), pas de forme normale en N étapes. 80 des 102 scripts
  acceptés par Dedukti (`dk check`, compilé depuis les sources GitHub avec le dune 3.14 d'Ubuntu). 15 cas `dedukti_export`
  (attendus `tests/expected/dedukti_export/`, script `tests/scripts/export_scelle.prf`) ; `DK=…/dk sh tests/run_tests.sh`
  vérifie aussi chaque fichier par Dedukti. Guide : `docs/dedukti_export.md`, `docs/dedukti_export_fr.md`. Import du calcul propositionnel
  de set.mm (demande de l'auteur) : `python/metamath_import.py FICHIER.mm [-o SORTIE.prf | --split RÉP [--part-size N]]
  [--max N] [--upto ÉTIQUETTE] [--no-seal]` : lecture jusqu'à la première variable qui n'est pas une `wff` (set.mm : `vx.wal`),
  preuves vérifiées comme Metamath (portées, hypothèses obligatoires, preuves compressées, substitutions) ; formules =
  termes (`wi ph ps`), `|- F` = `thm F = [*]`, axiome = schéma, `ax-mp` = clause de `hyp.prf`, théorème à hypothèses en forme
  déduction (hypothèses déchargées par le théorème de la déduction ; n ≥ 2 : toutes à la fois avec les schémas scellés
  `dd_Kn`, `dd_Sn`, `dd_Pn_i`, chacun démontré à partir du rang n − 1), assertion scellée `& nom ^ph … (|| (thm F = [*]) ((thm F)
  ; P))`, sous-preuves partagées `& nom__N`, axiomes en tête ; énoncé déjà défini (même clé, variables dans l'ordre des
  lambdas) : pas de définition (défaut d'alias de pl : `a1i` = `ax_1` renommerait le nœud), preuve vérifiée par `| …`, nom
  renvoyé au premier. set.mm : 1545 théorèmes (100 en double), 3 s, 8,2 Mo en 31 parties de 50 (`--split` : axiomes, énoncés
  des parties précédentes comme axiomes, théorèmes de la partie), toutes vraies pour faith (≤ 2 s par partie ; fichier unique
  6,3 Mo : 18 s) et pl-v15 (4 à 218 s par partie, 19 min) ; pl-v15 en un seul fichier : `Memory overflow` après environ 340 théorèmes (`MAXPROOFS`
  100000, recherche linéaire ; `src/` non modifié). 11 cas `metamath_import` (attendus `tests/expected/metamath_import/`,
  scripts `tests/scripts/setmm_syl.mm` (début de set.mm), `mm_hyp3.mm`, `mm_bad.mm`) ; set.mm (52 Mo) pas dans le dépôt.
  Guide : `docs/metamath_import.md`, `docs/metamath_import_fr.md`. Comparaison des trois systèmes (points forts et
  faibles) : `docs/comparison.md`, `docs/comparison_fr.md`. Schémas : typage `wff` de Metamath et gardes
  de Proof Logic (avantages de chacun, gardes contrôlées conjecturées équivalentes) : `docs/wff_vs_guards.md`, `docs/wff_vs_guards_fr.md`.
- `scripts/*.prf` : scripts pour `pl-v12`. `tests/run_tests.sh` : non-régression, `sh tests/run_tests.sh`
  (`pl-v12`) ou `sh tests/run_tests.sh pl-v13` / `pl-v14` / `pl-v15` (ajoute un test de `-p`). Sorties
  attendues dans `tests/expected/`, remplacées par `tests/expected/<version>/` quand il existe (`pl-v15`
  utilise aussi `tests/expected/pl-v14/`). `pl-v14` : `neg1` (défaut et `-f`) a une ligne de liaison d'inconnue en moins, conséquence de la suppression de `sides`.
  `pl-v14` teste aussi `tests/scripts/order.prf` : les côtés de `;` sont calculés dans un ordre fixe
  (`sp1` puis `sp2`) ; avant, avec une inconnue partagée, le résultat dépendait du compilateur.
  Et `tests/scripts/reduce_unknown.prf` : `reduce1step` (réduction par défaut) compare désormais les
  pointeurs au lieu d'appeler `eq`, qui liait des inconnues et bloquait la réduction (`$([*] u b = c)`).

## Options de pl-v12 (à passer en UN seul argument : `-Qf`, pas `-Q -f`)
- `-Q` lit le fichier sans écho ; `-r` affiche la réduction ; `-c` conclusion seule ; `-q` silencieux.
- `-f` (full_red) : n'affecte QUE `contsp` (détection de boucle par ressemblance de forme).
  `eval_preuves.prf` exige `-f` ; `contrad_sans_barres.prf` conclut `false = [*]` par défaut mais ne
  termine pas avec `-f` ; `deriv32.prf` marche dans les deux modes.
- `-pN` (depuis `pl-v13`, variable `persist`) : critère d'arrêt intermédiaire dans `reduce2`. L'inclusion
  exacte (`cont`) arrête toujours ; une ressemblance (`contsp`) n'arrête que si elle se répète N étapes
  consécutives. N = chiffres collés au `p` (plusieurs chiffres possibles : `-Qp12`, `-p12Q`) ; sans chiffre
  ou N = 0 → 5 ; `-pQ3` donne 5 (le 3 est ignoré). `-p1` ≡ défaut. Sans effet avec `-f`. Indépendant
  de `-R`, `-s` (et des coroutines dans `pl-v13`). `-p` (N = 5) donne les résultats de `-f` sur
  `eval_preuves`, `rep`, `fact` sans risque de non-terminaison, mais casse le paradoxe de Curry
  (`contrad_sans_barres`, `contrad-v12` : plus de `false = [*]`, qui exige l'arrêt précoce du défaut). Le défaut reste inchangé.
- `-s` (`pl-v12`/`pl-v13` seulement) choisit `side1` (un côté à la fois, chaque sous-preuve passant
  par le cache de `side`) ; par défaut `sides` (deux côtés ensemble, mais les sous-termes sont recalculés
  sans le cache). Sans coroutines, différences : avec inconnues `_`, `sides` recalcule les sous-preuves
  partagées et peut lier d'autres inconnues (`neg1` : une liaison affichée en plus) ; RET (`` ` ``) a deux
  sémantiques différentes et peut exploser avec `sides` ; affichage de `%`. `pl-v14` ne garde que `side1`.
- Les coroutines (`-a -g -U`, `pl-v12`/`pl-v13` seulement) manipulent la pile en bas niveau et plantent
  sur certaines machines ; supprimées dans `pl-v14`.

## Décisions de l'auteur
- Pas de retour sur trace (backtracking) pour les inconnues `_` pour l'instant.
- Le rapport est publié en l'état (« relue à la main, non mécanisée »), scripts sur Zenodo, rapport sur HAL.
- Pistes d'évolution : instruction de niveau supérieur du type `assert e proves a = b`, traitement des
  inconnues, hypothèses, recherche automatique de preuve (`left(d)=l`, `right(d)=r` donnés) :
  recherche extérieure au noyau, résultat toujours revérifié par le noyau.

## Règles de travail
- Toute modification de `src/` doit laisser `sh tests/run_tests.sh` entièrement vert (ou mettre à jour
  `tests/expected/` en expliquant pourquoi) ; pour `pl-v15`, `sh tests/run_tests.sh pl-v15`.
- Ne pas modifier les chiffres du rapport (32 définitions, 26 `;`, 472/926/370, 203 lignes) sans les revérifier.
- Ne pas committer ni pousser sans demande de l'auteur.
