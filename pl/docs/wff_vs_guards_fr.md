# Schémas : typage `wff` de Metamath et gardes de Proof Logic

Version anglaise : [wff_vs_guards.md](wff_vs_guards.md). Voir aussi [comparison_fr.md](comparison_fr.md).

## 1. Schémas et hypothèses dans Metamath

Dans Metamath, `ph`, `ps`, `ch` sont des **métavariables** : elles désignent n'importe quelle formule, et le
seul mécanisme est la substitution. Tout énoncé est donc un schéma :
- `ax-1` est un schéma d'axiome ;
- `ax-mp` est un schéma de règle admis (un `$a` avec des `$e`) ;
- `a1i` et `syl` (`scripts/hyp.mm`) sont des schémas de règle démontrés (un `$p` avec des `$e`) ;
- `id` (`scripts/id.mm`) est un schéma de théorème.

`$f` (hypothèse « flottante » : `wph $f wff ph $.`, `ph` est une formule) et `$e` (hypothèse « essentielle » :
`a1i.1 $e |- ph $.`) sont tous deux des hypothèses. Les hypothèses obligatoires d'un énoncé sont les `$f` de
ses variables, puis ses `$e`, dans l'ordre du fichier. Une même substitution est appliquée aux hypothèses et
à la conclusion.

En Proof Logic, un schéma est une abstraction (`& AK ^a ^b (thm (imp a (imp b a)) = [*])`), instanciée par
application et β (`$(AK p q)`) ; `^a ^b (|| S P)` est un schéma démontré.

## 2. Ce qui est en jeu

Dans les deux systèmes, **instancier un schéma est toujours correct**. La différence est dans ce qu'affirme
l'axiome :
- `ax-1` affirme « pour toutes **formules** A et B » ;
- `AK` sans garde affirme « pour tous **λ-termes** a et b », y compris les points fixes comme
  `c ≡ imp c bot`.

Avec K, S et MP sans gardes, cette affirmation plus forte suffit au paradoxe de Curry (`c → c`, contraction,
modus ponens : `bot`). Le risque n'est pas qu'un schéma s'applique mal, mais qu'un axiome sur tous les termes
rende la théorie incohérente. `scripts/id.prf` (K, S et MP sans gardes, pour coller à Metamath et Dedukti)
est dans ce cas.

Les gardes de D⁺ᵀ sont l'équivalent du typage `wff` :

| | Metamath | Proof Logic (D⁺ᵀ) |
|---|---|---|
| Domaine d'une variable | `wph $f wff ph $.` | prémisse `prop a` |
| Formation d'une formule | `wi $a wff ( ph -> ps ) $.` | `PIMP` : `prop a`, `prop b` ⇒ `prop (imp a b)` |
| Coût dans les preuves | preuves de syntaxe `wph wph wi` | preuves de garde (`P1`, `PIMP` dans `deriv32.prf`) |

**Metamath impose le typage, Proof Logic le laisse au script.** Le typage de Metamath garantit seulement que
les instances sont des formules bien formées : les axiomes peuvent être incohérents, et il faut une grammaire
non ambiguë et des `$d` justes.

## 3. Les avantages du typage `wff`

1. **Il est imposé.** Le vérificateur exige une preuve de `wff X` pour chaque variable, à chaque usage de chaque
   énoncé. Une garde doit être écrite dans chaque clause, et son absence ne se voit pas.
2. **Il est décidable, donc automatisable.** Savoir si une chaîne est une `wff` est une analyse grammaticale.
   Avec une grammaire non ambiguë, la preuve de syntaxe est déterminée par la formule : les outils (mmj2, la
   notation compressée) la produisent seuls. En Proof Logic, `prop t = [*]` est une question de démontrabilité
   dans le λ-calcul sans types (`t` peut être un radical, ou sans forme normale), pas décidable en général.
3. **La syntaxe est séparée de la logique.** `wff X` et `|- X` sont deux jugements distincts ; les axiomes de
   syntaxe ne se mélangent pas aux axiomes logiques, et des outils peuvent contrôler la grammaire à part. En
   Proof Logic, `prop` est un prédicat comme `thm` : une seule clause qui conclurait `prop` d'un point fixe
   ruinerait la protection.
4. **La sûreté se voit directement.** Une instance est une chaîne finie construite par la grammaire : aucune
   `wff` ne vérifie `c ≡ ( c -> bot )`. En Proof Logic, que `prop c` ne soit pas démontrable demande un argument
   extérieur (le modèle D∞), parce que le noyau calcule.
5. **Il s'applique aussi aux théorèmes.** Tout `$p` hérite du typage de ses variables ; en Proof Logic, un
   théorème dérivé doit répéter les gardes dans son énoncé.

## 4. Ce que les gardes permettent en plus

1. **Une bonne formation sémantique**, pas seulement grammaticale : `pset` dans `axioms_sets_quant.prf`
   n'admet que certains ensembles par compréhension et exclut l'ensemble de Russell. En Metamath, ce serait une
   hypothèse logique, pas un type.
2. **Plusieurs gardes, combinables** (`prop`, `term`, `pset`…). Metamath a aussi plusieurs types (`wff`,
   `class`, `setvar` dans `set.mm`), fixés par la grammaire.
3. **Pas de coût là où elles ne servent pas** : les calculs des séquents sans coupure s'en passent.
4. **L'ordre supérieur** : une garde peut porter sur un terme qui contient des lambdas ; le typage `wff` exclut
   les fonctions comme valeurs.

## 5. En résumé

| | Typage `wff` (Metamath) | Gardes (Proof Logic) |
|---|---|---|
| Oubli possible | non, imposé | oui |
| Bonne formation décidable | oui (analyse grammaticale) | pas en général (démontrabilité) |
| Preuves de syntaxe | produites par les outils | à chercher ou à écrire |
| Syntaxe et logique séparées | oui (`wff` et `|-`) | non (`prop` est un prédicat comme `thm`) |
| Sûreté | évidente (chaînes finies) | argument extérieur (modèle) |
| Expressivité | grammaire hors contexte | tout prédicat (`pset`, ordre supérieur) |

Les schémas de Metamath sont sécurisés d'office par le typage `wff` ; ceux de Proof Logic ne le sont que si le
script les garde, et rien ne vérifie qu'il l'a fait.

## 6. Ce que Proof Logic pourrait reprendre

Restreindre les gardes à une forme contrôlée redonnerait l'essentiel des avantages 1 à 3 :
- chaque variable de clause est gardée (vérifiable syntaxiquement) ;
- les gardes sont définies seulement par des clauses sur des constructeurs, comme `PIMP`.

Avec ces contraintes, `prop t` serait démontrable exactement quand la forme normale de `t` est construite par
ces clauses. C'est une **conjecture** : le méta-théorème de conservativité reste à établir. Ce serait alors
aussi décidable qu'une analyse grammaticale, et les preuves de garde pourraient être produites
automatiquement. On garderait la possibilité d'écrire des gardes sémantiques comme `pset`, en sachant qu'elles
sortent de la classe certifiée.
