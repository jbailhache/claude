# Le chauffeur homicide

Deux programmes C pour le jeu différentiel du chauffeur homicide de Rufus Isaacs.

Une voiture rapide mais peu maniable poursuit un piéton lent qui change de
direction à volonté. La voiture veut le capturer le plus vite possible, le
piéton veut retarder la capture, ou l'éviter.

- Voiture : vitesse 1, rayon de braquage minimal 1.
- Piéton : vitesse `v2` < 1.
- Capture : quand la distance est inférieure ou égale à `l`.

Si `l` < √(1 − v2²) + v2·arcsin(v2) − 1, le piéton peut s'échapper, sauf s'il
est déjà presque devant la voiture. Sinon, il finit toujours par être capturé.

## Les deux programmes

| | `chauffeur` | `chauffeur_isaacs` |
|---|---|---|
| Ce qui est calculé | La trajectoire optimale depuis une position | Le temps de capture V en tout point d'une grille |
| Méthode | Adjoints intégrés en remontant le temps depuis la capture, puis méthode de Newton | Équation de Hamilton-Jacobi-Bellman-Isaacs, par itérations |
| Précision | Très bonne | Limitée par la grille |
| Durée | Une fraction de seconde | De quelques secondes à plus de 30 |
| Jeu de poursuite à durée fixe | Non | Oui (`-p`) |

`chauffeur` est le plus adapté pour étudier le chauffeur homicide.
`chauffeur_isaacs` ne suppose rien sur la forme de la solution : il permet de
vérifier `chauffeur`, et s'adapte plus facilement à d'autres règles.

## Compilation

Il faut un compilateur C et les fichiers de développement de X11
(`libx11-dev` sous Debian et Ubuntu, `libX11-devel` sous Fedora).

```bash
sh build.sh
```

Sans écran X11, utiliser l'option `-n` : les résultats s'affichent en texte.

## Options communes

| Option | Effet | Défaut |
|---|---|---|
| `-w v2` | Vitesse du piéton | 0.3 |
| `-l l` | Rayon de capture | 0.5 |
| `-x x`, `-y y` | Position initiale du piéton, la voiture étant en (0,0) | -3, 1 |
| `-a angle` | Cap initial de la voiture en degrés (0 = axe des x) | 0 |
| `-n` | Sans affichage graphique | |
| `-t` | Lance les vérifications | |
| `-v vitesse` | Vitesse de l'animation : 1 = temps réel, 2 = deux fois plus vite, 0 = pas d'animation | 1 |
| `-j v` ou `-j p` | Jouer contre l'ordinateur : conduire la voiture, ou être le piéton | |

Dans les deux programmes, la touche Entrée (dans le terminal) ou un clic dans la
fenêtre fait passer à l'écran suivant.

Sur la carte, la position initiale du piéton est marquée d'un cercle blanc. Un
**clic** en choisit une autre, Entrée garde celle qui est marquée. On revient
ensuite à la carte, pour cliquer sur une autre position ou terminer avec Entrée.
La carte est dans le repère de la voiture, qui est au centre et dirigée vers la
droite.

Avec l'option `-s` de `chauffeur_isaacs`, la position est demandée avant le
calcul, sur un plan où ne figurent que la voiture et son cercle de capture.

Après la trajectoire finale, une animation montre le déplacement de la voiture
(triangle rose, entouré de son cercle de capture) et du piéton (disque vert), à
raison d'une unité de temps du jeu par seconde. Entrée ou un clic l'interrompt ;
à la fin, `r` puis Entrée la rejoue. Si le rayon de capture est petit, la vue est
agrandie et suit les deux joueurs, pour que le cercle reste visible.

## Jouer contre l'ordinateur

```bash
./chauffeur -j p
```

Choisissez la position de départ sur la carte, puis cliquez pour commencer. Votre
joueur va vers le pointeur de la souris (le piéton s'arrête quand il l'atteint).
L'ordinateur joue l'autre de façon optimale, en recalculant sa commande à chaque
instant d'après la position réelle.

En haut de la fenêtre, « capture prévue » est l'instant de la capture si les deux
jouaient parfaitement à partir de maintenant : quand vous êtes le piéton, chaque
erreur l'avance ; quand vous conduisez, elle le retarde. Si la partie est trop
rapide, `-v 0.5` la ralentit de moitié.

L'option `-j` existe dans les deux programmes. L'adversaire de `chauffeur` est le
plus fort : il connaît la barrière exacte. Celui de `chauffeur_isaacs` se sert de
la grille ; comme piéton, il peut se faire prendre trop tôt s'il part tout près de
la barrière. `-j` ne s'utilise pas avec le jeu de poursuite (`-p`).

## `chauffeur`

```bash
./chauffeur -w 0.5 -l 0.3 -x 0 -y 3
```

Le premier écran montre les trajectoires optimales vues de la voiture, qui est
au centre et dirigée vers la droite :

- bleu clair : virage à fond, puis poursuite en ligne droite ;
- jaune : capture pendant le virage ;
- rouge : la **barrière**. Un piéton situé au-delà est trop près du côté de la
  voiture pour être poursuivi directement ;
- vert : la **manœuvre d'éloignement**. La voiture braque à l'opposé du piéton,
  s'éloigne, puis se retourne ;
- rose : la même manœuvre quand le piéton est collé au côté du cercle de
  capture, qu'il doit d'abord longer ;
- violet : la ligne où l'éloignement fait place à la poursuite (**ligne
  équivoque**, précédée d'une ligne de commutation si le piéton est lent ou le
  rayon de capture grand).

Viennent ensuite les trajectoires successives de la méthode de Newton, voiture en
rose et piéton en vert. Elles sont calculées en remontant le temps depuis la
capture : chacune est optimale, mais pour son propre point de départ. Une croix
blanche marque la position demandée, que le départ du piéton finit par
rejoindre. Entrée ou un clic passe directement à la dernière.

Si le piéton peut s'échapper, il n'y a pas de capture d'où remonter le temps. Le
programme montre alors une esquive, simulée pas à pas pendant 30 unités de temps :
la voiture va vers le piéton, qui s'écarte juste assez pour ne pas être pris.

Si `l` ≥ √(1 − v2²) + v2·(π/2 + arcsin v2), la voiture n'a jamais besoin de
s'éloigner : la poursuite directe est toujours optimale.

## `chauffeur_isaacs`

```bash
./chauffeur_isaacs -b 1 -w 0.5 -l 0.3
```

Le programme affiche la carte de V vue de la voiture (une couleur par intervalle
de temps, gris si le piéton s'échappe), puis les trajectoires qui s'en déduisent.

| Option | Effet |
|---|---|
| `-g n` | Nombre de points de la grille par côté (241 par défaut, 161 avec `-p`) |
| `-b k` | Affiche la carte pendant le calcul, tous les `k` balayages |
| `-s k` | Affiche la trajectoire obtenue avec la V provisoire, tous les `k` balayages |
| `-p` | Jeu de poursuite à durée fixe ; `-l` désigne alors L |

Avec `-p`, le jeu est celui des premières versions et de `optim.pdf` : durée
T = 3, vitesses 5 et 3, L = 2, coût ∫(u² + x² + y²) dt. `-b` et `-s` comptent
alors des pas de temps en partant de la fin, et non des balayages.

Si le piéton peut s'échapper, V ne dit pas quoi faire : le programme montre, comme
`chauffeur`, une esquive simulée pendant 30 unités de temps. Les trajectoires
provisoires de l'option `-s` ne suivent pas cette règle : tant que V vaut « pas de
capture », les deux joueurs y tournent en rond.

Limites :

- au-delà de la barrière, V est trop grande, d'environ 0.5 avec la grille par
  défaut, et affiner la grille réduit lentement cette erreur ;
- près de la barrière, la trajectoire simulée peut être fausse. Un
  avertissement s'affiche si elle s'écarte de V de plus de 5 % ;
- près du seuil d'évasion (par exemple v2 = 0.7 et l = 0.4), V est imprécise.

## Autres fichiers

- `optim.pdf` : la théorie (optimisation, commande optimale, jeux différentiels).
- `animation.c`, `animation.h` : l'animation finale, commune aux deux programmes.
- `game.c`, `game.h` : partie contre l'ordinateur.
- `input.c`, `input.h` : clavier et souris.
- `graphics.c`, `graphics.h`, `bibx.c` : affichage X11, compatible avec
  l'interface graphique de Borland.
- `tar.sh` : crée une archive des deux programmes.
- `chauffeur_orig.c`, `chauffeur_new.c`, `chauffeur_new_without_pa2.c`,
  `chauffeur_new_without_pa2_rot.c` : premières versions, pour le jeu de
  poursuite. Elles cherchent les adjoints à l'instant initial et **ne donnent
  pas de véritable équilibre** ; elles sont conservées pour mémoire.
