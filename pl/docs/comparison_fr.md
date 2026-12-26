# Proof Logic, Metamath et Dedukti : points forts et points faibles

Version anglaise : [comparison.md](comparison.md).

Les trois systèmes ont un noyau réduit et laissent la logique objet à l'utilisateur. Ils diffèrent par ce que le
noyau sait faire : **Metamath** substitue, **Dedukti** type et réécrit, **Proof Logic** calcule des égalités.

Le même théorème, `p → p` dans le système de Hilbert (axiomes K et S, modus ponens), est écrit dans les trois
langages :
- `scripts/id.prf` (Proof Logic, vérifié par pl-v15 et faith) ;
- `scripts/id.mm` (Metamath, vérifié à la main) ;
- `scripts/id.dk` (Dedukti, non vérifié par dkcheck) ;
- `scripts/id_shallow.dk` (Dedukti, implication par réécriture, non vérifié).

`scripts/hyp.mm` montre les hypothèses de Metamath (`$e` dans un bloc `${ $}`) : les règles `a1i` et `syl`
sont démontrées, puis `syl` est utilisée deux fois (vérifié à la main). Il a deux pendants en Proof Logic, tous
deux vérifiés par pl-v15 et faith :
- `scripts/hyp.prf` écrit une règle comme une clause, comme le modus ponens (`thm H (thm C) = [*]`). `a1i` est
  démontrée comme schéma de clause scellé `A1I`, parce que K décharge son hypothèse. `syl` ne se démontre pas
  comme une clause : enchaîner des règles sous des hypothèses ouvertes demande un raisonnement par cas sur
  `thm x`, que la logique équationnelle ne dérive pas. `syl` est donc démontrée pour des hypothèses données en
  axiomes sur des constantes, et réécrite pour `chain`.
- `scripts/hyp_schema.prf` (de l'auteur) écrit `syl` comme un **schéma de démonstration**, une lambda sur les
  preuves de ses hypothèses et sur ses formules, `& schemaSYL ^H1 ^H2 ^p ^q ^r (…)`, et l'instancie avec `@` :
  `@(schemaSYL Hyp1 Hyp2 P Q R)`. `@` réduit la preuve avant d'en calculer la conclusion, donc chaque instance
  est vérifiée avec les vraies hypothèses. La preuve de `syl` est écrite une fois et réutilisée : `chain` est
  `@(schemaSYL ImpPR Hyp3 P R S)`, avec `ImpPR` la première instance. De mauvaises hypothèses donnent un terme
  bloqué, pas un théorème faux. Avec `$` au lieu de `@`, l'instance est bloquée elle aussi, parce que la
  conclusion de l'abstraction a été calculée une seule fois, sur les indices de De Bruijn.
Schémas, typage `wff` et gardes sont comparés dans [wff_vs_guards_fr.md](wff_vs_guards_fr.md).

## Metamath

**Points forts**
- **Le noyau le plus simple** : une substitution syntaxique, une pile et la comparaison de chaînes de symboles. Il
  existe des dizaines de vérificateurs indépendants, dans de nombreux langages, et quelques centaines de lignes
  suffisent. La confiance est très élevée.
- **Aucune logique imposée** : ZFC, logique intuitionniste, logiques modales, NF… sont toutes de simples fichiers
  d'axiomes.
- **Énoncés déclarés, hypothèses `$e`, opacité totale** : chaque théorème est vérifié une seule fois, puis utilisé
  comme un schéma. La vérification est très rapide (`set.mm` se vérifie en quelques secondes).
- **Une bibliothèque considérable** (`set.mm`, plusieurs dizaines de milliers de théorèmes), lisible pas à pas.

**Points faibles**
- **Aucun calcul** : chaque étape est écrite, même `2 + 2 = 4`. Les preuves sont longues, et les preuves de syntaxe
  (`wph wph wi`) les alourdissent encore.
- **Pas de lieurs natifs** : les variables liées sont gérées par les conditions `$d`, que l'auteur doit placer
  correctement.
- **La correction dépend du fichier** : il faut une grammaire non ambiguë, et des `$d` justes dans les axiomes.
- Le langage n'est pas fait pour écrire des preuves à la main : il faut des outils comme mmj2.

## Dedukti

**Points forts**
- **Un cadre logique (λΠ modulo réécriture)** : les lieurs sont représentés par ceux du métalangage (HOAS), et
  l'instanciation est une application. On peut y encoder HOL, le calcul des constructions, Matita…
- **Le calcul dans la vérification** : les règles de réécriture font du calcul une partie de la conversion.
  L'implication peut même devenir le type des fonctions (`p => x => x` dans `id_shallow.dk`).
- **L'interopérabilité** : il sert de langage cible commun à plusieurs assistants (projet Logipedia).
- **Le typage** empêche les termes mal formés sans preuves de syntaxe, et le choix entre `def` et `thm` donne la
  transparence ou l'opacité.

**Points faibles**
- **La correction dépend des règles de réécriture** : confluence, terminaison et préservation du typage ne sont pas
  garanties par le vérificateur. Il faut des outils externes ou une preuve sur papier.
- **Un noyau plus gros** (typage dépendant, filtrage, conversion) que celui de Metamath ou de Proof Logic.
- **Un langage cible plutôt que de saisie** : on écrit plutôt en Lambdapi, ou on exporte depuis un autre assistant.
  La bibliothèque propre à Dedukti est mince ; les grandes bibliothèques sont des traductions.

## Proof Logic

**Points forts**
- **Un noyau minuscule et un seul jugement**, l'égalité `gauche = droite`. Le cœur tient en 203 lignes de C, et
  faith en 72 lignes de Python. Il y a deux implémentations indépendantes (pl et faith), qui ont toujours été
  d'accord dans les tests.
- **Le calcul intégré** (β, η, `$`) **et la transitivité généralisée** : une étape de raisonnement est une instance
  d'axiome qu'on recolle. Les preuves sont compactes (5 définitions pour `p → p`, contre 25 étiquettes en Metamath).
- **Sans types, avec lambdas** : comme Dedukti, les quantificateurs s'écrivent en HOAS (`all (^x (p x))`), et la
  compréhension `set f` est directe. C'est maintenant aussi exploitable par la recherche (`--higher-order`).
- **Une logique libre** : propositionnelle, séquents, Peano, ensembles, types simples, toutes écrites comme des
  clauses.
- **Des règles dérivées comme des fonctions**, à la manière de LCF : un schéma de démonstration à hypothèses,
  instancié avec `@`, produit une preuve que le noyau vérifie. Quels que soient les arguments, on obtient un
  théorème des axiomes passés, ou un terme bloqué (`hyp_schema.prf`).
- **Une recherche de preuve outillée et extérieure au noyau** : chaînages arrière et avant, réécriture, complétion,
  clôture par congruence, simp, ordre supérieur, `prove.py`. Chaque preuve trouvée est revérifiée par faith et pl.
  Metamath et Dedukti ont des outils externes, mais pas d'ensemble intégré comparable.

**Points faibles**
- **La cohérence n'est pas garantie par la syntaxe.** Le λ-calcul sans types permet `Y` et le paradoxe de Curry
  (`contrad*.prf`). La sûreté repose sur la discipline des gardes de D⁺ᵀ et sur un modèle de Scott D∞ relu à la
  main, pas mécanisé. Dans Metamath, la sûreté repose sur les axiomes ; dans Dedukti, sur le typage et les règles.
- **La vérification peut ne pas terminer**, et son résultat dépend d'heuristiques d'arrêt (`-f`, `-p`, détection
  de boucle). `contrad_sans_barres.prf` conclut par défaut mais ne termine pas avec `-f`. Ni Metamath ni Dedukti
  n'ont ce défaut (pour Dedukti, sous réserve que les règles terminent).
- **Des hypothèses sans énoncé.** Les règles à hypothèses peuvent s'écrire comme des schémas de démonstration
  utilisés avec `@`, mais elles diffèrent des `$e` de Metamath sur trois points :
  - Le schéma n'a pas d'énoncé propre : ce qu'il démontre n'est connu que pour une instance. Sa conclusion est
    calculée sur les indices de De Bruijn, et les noms des variables liées n'existent que pour la lecture :
    `^h ^k (h ; k)` est donc lu `[['* ; *]]`, le `;` est bloqué, et il conclut `[['* ; *]] = [['* ; *]]`.
  - Chaque instance revérifie toute la preuve développée, schémas imbriqués compris, alors que Metamath vérifie
    `syl` une seule fois.
  - Un mauvais usage passe inaperçu : il donne un terme bloqué, pas une erreur, sauf si une assertion énonce le
    résultat attendu.

  L'opacité existe pour une preuve sans hypothèses : `|| S P` vérifie P, puis se lit comme l'axiome S. Une
  instance vérifiée peut être scellée (`& ImpPR (|| ([*] = thm (imp P R)) @(schemaSYL Hyp1 Hyp2 P Q R)).`), mais
  pas un schéma à hypothèses. Par ailleurs, `^x N`, où N est un nom déjà défini qui contient le symbole x,
  abstrait x à l'intérieur de N, axiomes compris, ce qui change un axiome sur x en schéma (pl et faith, voir
  [red_fr.md](red_fr.md)) : `hyp_schema.prf` l'évite en utilisant des symboles distincts pour les variables et
  pour les valeurs.
- **L'orientation implicite de `;`** : les quatre cas d'appariement sont commodes, mais le sens d'une égalité n'est
  pas visible à la lecture (l'assertion de `id.prf` est `[*] = thm (imp p p)`).
- **Pas de bibliothèque**, une seule famille d'implémentations, et des extensions de pl-v12 non décrites dans le
  rapport (inconnues `_`, coroutines…).

## En résumé

| Critère | Metamath | Dedukti | Proof Logic |
|---|---|---|---|
| Taille et simplicité du noyau | ★★★ | ★ | ★★★ |
| Garantie de cohérence | portée par les axiomes | portée par le typage et les règles (à vérifier à part) | portée par les gardes et un modèle relu à la main |
| Terminaison de la vérification | toujours | si les règles terminent | non garantie, heuristiques |
| Calcul | aucun | réécriture | β/η et transitivité |
| Lieurs | `$d` | HOAS typé | HOAS sans types |
| Énoncés, hypothèses, opacité | oui, oui, oui | oui, oui (λ), `thm` | par assertion (`\| S P`), schémas de démonstration avec `@` (sans énoncé, vérifiés à chaque usage), scellement `\|\| S P` (sans hypothèses) |
| Concision des preuves | faible | bonne | bonne |
| Bibliothèque | très grande | traductions | aucune |
| Recherche de preuve intégrée | outils externes | outils externes | prototypes intégrés, revérifiés |

**Ce que Proof Logic pourrait emprunter** :
- À Metamath, les énoncés déclarés pour les règles à hypothèses : un énoncé fait d'hypothèses et d'une conclusion,
  vérifié une fois pour le schéma, puis utilisé à chaque instance sans revérifier la preuve. Le scellement existe
  déjà pour les preuves sans hypothèses (`|| S P`), et les schémas de démonstration avec `@` permettent déjà de
  réutiliser des règles. Ce qui manque, c'est un énoncé pour un schéma, vérifié une seule fois.
- À Dedukti, l'idée que le calcul autorisé doit être justifié à part. Pour Proof Logic, cela voudrait dire
  mécaniser l'argument de cohérence, ou donner une condition syntaxique suffisante sur les scripts. C'est son point
  le plus faible.
