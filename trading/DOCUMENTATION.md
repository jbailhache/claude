# Documentation de `trading.py`

`trading.py` simule des stratégies d'achat et de vente sur des cours enregistrés, et les compare avec
« acheter et conserver ». Il ne passe aucun ordre réel.

- [Démarrage rapide](#démarrage-rapide)
- [Réglages généraux](#réglages-généraux)
- [Télécharger les cours](#télécharger-les-cours)
- [Choisir une stratégie : `mme`, `macd`](#choisir-une-stratégie)
- [Lancer un test : `trade_portefeuille`, `trade_list`, `trade_ticker`](#lancer-un-test)
- [Récupérer les résultats détaillés](#récupérer-les-résultats-détaillés)
- [Répartir le capital entre plusieurs durées](#répartir-le-capital-entre-plusieurs-durées)
- [Listes de titres fournies](#listes-de-titres-fournies)
- [Cours intraday](#cours-intraday)
- [Période 2000-2009](#période-2000-2009)
- [Créer un indicateur](#créer-un-indicateur)
- [Autres fonctions](#autres-fonctions)
- [Limites de la simulation](#limites-de-la-simulation)

## Démarrage rapide

Bibliothèques nécessaires :

```bash
pip install yfinance pandas numpy matplotlib plotly
```

Lancer Python **dans le répertoire `trading`**, car les cours sont lus dans des sous-répertoires.

**Tous les exemples de cette page supposent que ces lignes ont été exécutées avant :**

```python
import trading as t

t.k0 = 1000.0                          # capital de départ
t.bfees = t.sfees = 0.0                # pas de frais fixes
t.bfees_rate = t.sfees_rate = 0.001    # 0,1 % de frais par ordre
t.fractions = True                     # autoriser les fractions d'actions
```

Premier test, sur le Bitcoin :

```python
t.trade_portefeuille(t.mme(100, 0, 0), ["BTC-USD"], "2022-01-01", "2026-12-29", max_positions=1)
```

```text
MME 100, du 2022-01-01 au 2026-12-29, capital commun, 1 positions maximum, fractions d'actions
   stratégie    conserver
     2611.25      1006.25 valeur finale
      21.20%        0.13% rendement annualisé
     -28.75%      -66.89% perte maximale
70 ordres, capital investi à 53% en moyenne
```

- **stratégie** : résultat de la stratégie testée.
- **conserver** : résultat si on achète au début et qu'on ne vend jamais.
- **perte maximale** : plus forte baisse depuis un plus haut.
- **capital investi** : part moyenne du capital placée en titres, le reste étant en liquidités.

## Réglages généraux

Ce sont des variables du module. Il faut les modifier avec le préfixe `t.` : après un
`from trading import *`, écrire `k0 = 5000` ne changerait rien pour les fonctions.

| Variable | Défaut | Rôle |
|---|---|---|
| `k0` | `1000.0` | Capital de départ |
| `bfees`, `sfees` | `5.0` | Frais fixes par achat, par vente |
| `bfees_rate`, `sfees_rate` | `0.001` | Frais proportionnels par achat, par vente (0,001 = 0,1 %) |
| `fractions` | `False` | Si vrai, on peut acheter des fractions (au millionième, 1 € minimum par achat) |
| `dividendes` | `True` | Compter les dividendes bruts |
| `prefixe_cours` | `"cours/"` | Répertoire où sont lus les cours |
| `display_graph` | `False` | Afficher un graphique dans le navigateur |
| `display_traces` | `False` | Afficher la valeur du portefeuille à chaque ligne de cours |
| `display_debug` | `False` | Afficher aussi les cours et les indicateurs (`trade_ticker` et `trade_list`) |

- **Écart entre prix d'achat et prix de vente :** ajouter la moitié de cet écart à `bfees_rate` et à
  `sfees_rate`.
- **`fractions = True` est indispensable pour le Bitcoin** avec un petit capital : sinon aucun ordre
  n'est passé, car un bitcoin entier est trop cher.

## Télécharger les cours

Les cours viennent de Yahoo et sont enregistrés dans un fichier `.pkl` par titre.

| Fonction | Effet |
|---|---|
| `enregistrer_ticker(ticker, debut, fin)` | Cours quotidiens d'un titre, dans `cours/` |
| `enregistrer_liste(lt, debut, fin)` | La même chose pour une liste de titres |
| `enregistrer_ticker_intraday(ticker, debut, fin, intervalle="1m")` | Cours intraday d'un titre |
| `enregistrer_liste_intraday(lt, debut, fin, intervalle="1m")` | La même chose pour une liste de titres |

- `debut` est inclus, **`fin` est exclue**.
- **Les fonctions quotidiennes remplacent le fichier existant.** Il faut donc redemander toute la
  période, et pas seulement les derniers jours.
- **Les fonctions intraday complètent le fichier existant.**
- Si Yahoo ne renvoie rien, le fichier existant n'est pas modifié.

```python
t.enregistrer_ticker("BTC-USD", "2014-01-01", "2026-12-31")
t.enregistrer_liste(["AIR.PA", "MC.PA"], "2010-01-01", "2026-12-31")
```

## Choisir une stratégie

Une stratégie calcule un **signal** à chaque clôture. On achète si le signal est supérieur ou égal à
`buy_threshold`, et on vend s'il est inférieur ou égal à `sell_threshold`. Entre les deux, on ne fait rien.

### `mme(p, buy_threshold=0.01, sell_threshold=-0.04, init_rows=5, periode_vol=None)`

Signal = logarithme du cours − moyenne mobile exponentielle (MME) du logarithme du cours.
Le signal est donc positif quand le cours est au-dessus de sa moyenne.

| Paramètre | Rôle |
|---|---|
| `p` | Durée de la moyenne, en nombre de lignes de cours : des jours, ou des heures avec des cours horaires |
| `buy_threshold` | Seuil d'achat. `0.01` : cours environ 1 % au-dessus de la moyenne |
| `sell_threshold` | Seuil de vente. `-0.04` : cours environ 4 % en dessous de la moyenne |
| `init_rows` | Nombre de lignes sans aucun ordre au début |
| `periode_vol` | Si donné, le signal est divisé par la volatilité du titre, calculée sur cette durée |

Avec `periode_vol`, les seuils se comptent en nombre de volatilités et doivent être plus grands. Aucun
ordre n'est passé tant qu'il n'y a pas 20 variations (ou `periode_vol` si c'est moins).

```python
t.mme(100, 0, 0)                           # acheter au-dessus de la moyenne, vendre en dessous
t.mme(20)                                  # seuils par défaut : +0.01 et -0.04
t.mme(20, 0.64, -5.1, periode_vol=60)      # seuils en nombre de volatilités
```

### `macd(p_court=12, p_long=26, p_signal=9, buy_threshold=0.0, sell_threshold=0.0, init_rows=26, periode_vol=None)`

MACD = MME courte − MME longue. Signal = MACD − MME du MACD (la « ligne de signal »).

| Paramètre | Rôle |
|---|---|
| `p_court`, `p_long` | Durées des deux moyennes du cours |
| `p_signal` | Durée de la moyenne du MACD |
| les autres | Comme pour `mme` |

```python
t.trade_portefeuille(t.macd(), ["BTC-USD"], "2022-01-01", "2026-12-29", max_positions=1)
```

```text
MACD 12 26 9, du 2022-01-01 au 2026-12-29, capital commun, 1 positions maximum, fractions d'actions
   stratégie    conserver
     2023.59      1006.25 valeur finale
      15.17%        0.13% rendement annualisé
     -39.86%      -66.89% perte maximale
125 ordres, capital investi à 48% en moyenne
```

## Lancer un test

| Fonction | Usage |
|---|---|
| `trade_portefeuille` | **Un capital commun** à tous les titres : le cas le plus réaliste |
| `trade_list` | Chaque titre est testé séparément, avec son propre capital `k0` |
| `trade_ticker` | Un seul titre, renvoie la valeur finale sans rien afficher |

Pour ces fonctions, `debut` et `fin` sont **inclus**.

### `trade_portefeuille(indicateur, lt, debut, fin, max_positions=10, filtre_marche=None, composition=None)`

Chaque jour, on vend d'abord, puis on achète les titres au signal le plus fort. Chaque achat utilise au
plus `1/max_positions` de la valeur du portefeuille.

| Paramètre | Rôle |
|---|---|
| `indicateur` | La stratégie, par exemple `t.mme(100, 0, 0)` |
| `lt` | Liste de titres, **même s'il n'y en a qu'un** : `["BTC-USD"]` |
| `debut`, `fin` | Dates de la simulation |
| `max_positions` | Nombre maximum de titres détenus en même temps. Mettre `1` pour un seul titre, sinon seul un dixième du capital est investi |
| `filtre_marche` | Si donné, par exemple `200`, on n'achète que si l'ensemble des titres est au-dessus de sa moyenne sur cette durée |
| `composition` | Dates d'entrée et de sortie d'un indice, par exemple `t.cac40_dates` |

Avec `composition`, un titre n'est acheté que s'il fait partie de l'indice ce jour-là, et il est vendu
quand il en sort. Cela évite de favoriser les sociétés qui ont réussi depuis. « Conserver » est alors un
portefeuille à parts égales qui suit les mêmes entrées et sorties.

```python
t.trade_portefeuille(t.mme(20, 0.01, -0.08), list(t.cac40_dates), "2018-01-01", "2026-12-28",
                     max_positions=20, composition=t.cac40_dates)
```

```text
FTI.PA (aucun cours, ignoré)
LG.PA (aucun cours, ignoré)
ALU.PA (aucun cours, ignoré)
EDF.PA (aucun cours, ignoré)
GTO.PA (aucun cours, ignoré)
UG.PA (aucun cours, ignoré)
SEV.PA (aucun cours, ignoré)
KN.PA (aucun cours, ignoré)
MME 20, du 2018-01-01 au 2026-12-28, capital commun, 20 positions maximum, fractions d'actions, composition datée
   stratégie    conserver
     1847.48      1938.77 valeur finale
       7.08%        7.66% rendement annualisé
     -26.79%      -39.60% perte maximale
424 ordres, capital investi à 97% en moyenne
```

« Aucun cours, ignoré » signifie qu'il n'y a pas de fichier de cours pour ce titre sur la période. Il
s'agit souvent d'une société qui n'est plus cotée : son absence peut un peu embellir les résultats.

La fonction renvoie `(resultats, ordres)`, ou `None` s'il n'y a aucun cours :

- `resultats` : une ligne par date, avec les colonnes `Valeur portefeuille`, `Liquidités`, `Positions`
  et `Acheter et conserver` ;
- `ordres` : une ligne par ordre, avec les colonnes `Date`, `Ordre`, `Ticker`, `Actions` et `Cours`.

### `trade_list(indicateur, lt, debut, fin)`

Affiche un résultat par titre, puis la moyenne. Ne renvoie rien.

```python
t.trade_list(t.mme(100, 0, 0), ["BTC-USD", "ETH-USD", "SOL-USD"], "2022-01-01", "2026-12-29")
```

```text
MME 100, du 2022-01-01 au 2026-12-29
   stratégie    conserver        écart
     2611.25      1006.25     +1604.99 BTC-USD
      909.42       407.11      +502.30 ETH-USD
     2221.14       331.73     +1889.41 SOL-USD
     1913.93       581.70     +1332.23 moyenne
      13.89%      -10.29%              rendement annualisé
     -44.18%      -76.95%              perte maximale
stratégie meilleure sur 3 tickers sur 3
```

### `trade_ticker(indicateur, ticker, debut, fin)`

Renvoie la valeur finale, ou `None` s'il n'y a pas de cours. Pratique pour comparer des réglages :

```python
for p in (20, 50, 100, 200):
    print(p, round(t.trade_ticker(t.mme(p, 0, 0), "BTC-USD", "2022-01-01", "2026-12-29"), 2))
```

```text
20 1258.94
50 2910.34
100 2611.25
200 2449.37
```

Le meilleur réglage du passé n'est en général pas le meilleur ensuite : il faut le vérifier sur une
autre période que celle qui a servi à le choisir.

## Récupérer les résultats détaillés

`simuler_portefeuille` a les mêmes paramètres et les mêmes résultats que `trade_portefeuille`, mais
n'affiche pas de bilan ni de graphique. `simuler_ticker(indicateur, ticker, debut, fin)` renvoie les
résultats ligne par ligne d'un seul titre.

```python
resultats, ordres = t.simuler_portefeuille(t.mme(100, 0, 0), ["BTC-USD"],
                                           "2022-01-01", "2026-12-29", max_positions=1)
valeurs = resultats["Valeur portefeuille"]
print(f"rendement annualisé : {t.rendement_annualise(valeurs):.1%}")
print(f"perte maximale : {t.perte_maximale(valeurs):.1%}")
print(ordres.tail(3).to_string())
resultats.to_csv("resultats.csv")      # pour ouvrir les résultats dans un tableur
```

```text
rendement annualisé : 21.2%
perte maximale : -28.7%
         Date  Ordre   Ticker   Actions         Cours
67 2026-11-02  vente  BTC-USD  0.036164  76677.296875
68 2026-11-04  achat  BTC-USD  0.034419  80405.289062
69 2026-11-05  vente  BTC-USD  0.034419  75942.125000
```

Pour afficher un graphique, dans le navigateur :

```python
t.display_graph = True
t.trade_ticker(t.mme(100, 0, 0), "BTC-USD", "2022-01-01", "2026-12-29")
```

## Répartir le capital entre plusieurs durées

On ne sait pas à l'avance quelle durée de moyenne marchera le mieux. On peut partager le capital en
comptes égaux, un par durée, sans transfert entre eux. Il suffit d'additionner les simulations :

```python
durees = (30, 50, 100)
total = 0
for p in durees:
    resultats, ordres = t.simuler_portefeuille(t.mme(p, 0, 0), ["BTC-USD"],
                                               "2022-01-01", "2026-12-29", max_positions=1)
    total = total + resultats["Valeur portefeuille"] / len(durees)

print(f"valeur finale : {total.iloc[-1]:.2f}")
print(f"rendement annualisé : {t.rendement_annualise(total):.1%}")
print(f"perte maximale : {t.perte_maximale(total):.1%}")
```

```text
valeur finale : 2563.23
rendement annualisé : 20.8%
perte maximale : -33.4%
```

- Cela réduit le risque d'avoir choisi une mauvaise durée, mais ne fait pas mieux que la meilleure.
- **À éviter avec des frais fixes** : il y a plus d'ordres, et chacun est plus petit. De plus, chaque
  simulation part ici du capital `k0` entier, puis est divisée par trois : les frais fixes seraient donc
  sous-estimés. Avec des frais fixes, mettre `t.k0` au capital d'un seul compte et additionner sans diviser,
  puis remettre `t.k0` au capital total avant d'appeler `rendement_annualise`, qui s'en sert.

## Listes de titres fournies

| Nom | Contenu |
|---|---|
| `selection` | Sept actions, pour un essai rapide |
| `cac40`, `dax` | Composition récente de l'indice |
| `cac40_permanents` | Titres restés dans le CAC 40 sans interruption de 2010 à 2026 |
| `cac40_dates`, `aex_dates`, `dax_dates` | Dates d'entrée et de sortie depuis 2010 |
| `cryptos` | Liste de cryptos |
| `cryptos_utilisables` | Les cryptos de cette liste dont les cours sont fiables |
| `cryptos_dates` | Les mêmes, sous la forme attendue par `composition` |

Les noms en `_dates` sont des dictionnaires : écrire `list(t.cac40_dates)` pour obtenir la liste des
titres.

**Pour tester une longue période, préférer `cac40_dates` à `cac40`** : tester en 2010 les sociétés
présentes aujourd'hui embellit les résultats. Le même défaut existe pour les cryptos, car les listes ne
contiennent que des cryptos qui existent encore.

## Cours intraday

`repertoire_intraday(intervalle="1m")` donne le répertoire des cours : `cours_intraday/` pour `"1m"`,
`cours_intraday_1h/` pour `"1h"`, etc.

Télécharger, par exemple, des cours horaires. Yahoo limite l'ancienneté : environ deux ans pour `"1h"`,
et 30 jours pour `"1m"`, avec environ 7 jours par demande.

```python
t.enregistrer_liste_intraday(t.cryptos_utilisables, "2025-01-05", "2026-12-31", "1h")
```

Les utiliser :

```python
t.prefixe_cours = t.repertoire_intraday("1h")
t.trade_portefeuille(t.mme(2400, 0, 0), ["BTC-USD"], "2025-01-05", "2026-12-31", max_positions=1)
t.prefixe_cours = "cours/"             # revenir aux cours quotidiens
```

```text
MME 2400, du 2025-01-05 au 2026-12-31, capital commun, 1 positions maximum, fractions d'actions
   stratégie    conserver
      916.86       508.05 valeur finale
      -4.28%      -28.94% rendement annualisé
     -28.30%      -67.29% perte maximale
120 ordres, capital investi à 42% en moyenne
```

- **Les durées se comptent en lignes** : avec des cours horaires de cryptos, 100 jours = `2400`.
- Les heures sont en temps universel (UTC).
- Le rendement annualisé n'a pas de sens sur quelques jours.

## Période 2000-2009

`periode_2000_2009.py` contient les compositions du CAC 40, de l'AEX et du DAX à cette époque. Les
cours sont dans `avant2010/cours`. `preparer()` ne doit être appelée qu'une fois ; elle change de
répertoire, il faut donc relancer Python pour revenir aux cours habituels.

```python
import periode_2000_2009 as p
p.preparer()
t.trade_portefeuille(t.mme(20, 0.64, -5.1, periode_vol=60), list(p.cac40_dates),
                     "2000-01-01", "2009-12-31", max_positions=20, composition=p.cac40_dates)
```

```text
LG.PA (aucun cours, ignoré)
ALU.PA (aucun cours, ignoré)
UG.PA (aucun cours, ignoré)
DEXB.BR (aucun cours, ignoré)
URW.PA (aucun cours, ignoré)
EDF.PA (aucun cours, ignoré)
SEV.PA (aucun cours, ignoré)
FTI.PA (aucun cours, ignoré)
VANTI.PA (aucun cours, ignoré)
Suez (aucun cours, ignoré)
AGF (aucun cours, ignoré)
Arcelor (aucun cours, ignoré)
Aventis (aucun cours, ignoré)
Orange SA (aucun cours, ignoré)
Crédit lyonnais (aucun cours, ignoré)
Equant (aucun cours, ignoré)
Canal+ (aucun cours, ignoré)
CCF (aucun cours, ignoré)
Aerospatiale-Matra (aucun cours, ignoré)
Legrand (aucun cours, ignoré)
MME 20 / volatilité 60, du 2000-01-01 au 2009-12-31, capital commun, 20 positions maximum, fractions d'actions, composition datée
   stratégie    conserver
      804.12      1002.41 valeur finale
      -2.16%        0.02% rendement annualisé
     -62.19%      -58.92% perte maximale
304 ordres, capital investi à 95% en moyenne
```

## Créer un indicateur

Un indicateur est un objet `Indicateur(nom, mt, buy_threshold, sell_threshold, init_rows=5,
proches_cours=(), noms=(), init=None, periode_vol=None)`.

| Paramètre | Rôle |
|---|---|
| `nom` | Nom affiché |
| `mt` | Matrice de calcul, voir ci-dessous |
| `proches_cours` | Numéros des éléments à tracer avec le cours dans le graphique |
| `noms` | Noms des éléments, pour la légende |
| `init` | Fonction qui donne les valeurs de départ à partir des logarithmes des quatre cours. Sans elle, on part de l'équilibre, comme si le cours avait toujours été le même |
| les autres | Comme pour `mme` |

À chaque ligne de cours, les nouvelles valeurs se calculent ainsi :

> nouvelles valeurs = `mt` × (anciennes valeurs, puis log de l'ouverture, du plus haut, du plus bas et de la clôture)

Avec `m` éléments, `mt` a donc `m` lignes et `m + 4` colonnes. **L'élément 0 est le signal.**

Exemple : acheter quand une moyenne courte passe au-dessus d'une moyenne longue.

```python
import numpy as np

def croisement(p_court, p_long, buy_threshold=0.0, sell_threshold=0.0):
    a = 2 / (p_court + 1)
    b = 2 / (p_long + 1)
    mt = np.zeros((3, 7))
    mt[1, 1], mt[1, 6] = 1 - a, a      # élément 1 : moyenne courte (colonne 6 = clôture)
    mt[2, 2], mt[2, 6] = 1 - b, b      # élément 2 : moyenne longue
    mt[0] = mt[1] - mt[2]              # élément 0 : signal = courte - longue
    return t.Indicateur(f"Croisement {p_court}/{p_long}", mt, buy_threshold, sell_threshold,
                        proches_cours=(1, 2), noms=("Signal", "MME courte", "MME longue"))

t.trade_portefeuille(croisement(20, 100), ["BTC-USD"], "2022-01-01", "2026-12-29", max_positions=1)
```

```text
Croisement 20/100, du 2022-01-01 au 2026-12-29, capital commun, 1 positions maximum, fractions d'actions
   stratégie    conserver
     2348.60      1006.25 valeur finale
      18.66%        0.13% rendement annualisé
     -39.10%      -66.89% perte maximale
16 ordres, capital investi à 53% en moyenne
```

## Autres fonctions

| Fonction | Résultat |
|---|---|
| `lire_cours(ticker, debut, fin)` | Cours enregistrés, avec les corrections connues, ou `None` |
| `calculer_indicateurs(indicateur, data)` | Cours valides et valeurs des indicateurs. Le signal est la colonne `Indicateur1` |
| `volatilite(close, periode)` | Volatilité utilisée par `periode_vol` |
| `taux_dividendes(ticker, data)` | Dividendes, en proportion du cours de la veille |
| `rendement_annualise(valeurs)` | Rendement annuel, à partir du capital `k0` |
| `perte_maximale(valeurs)` | Plus forte baisse depuis un plus haut (nombre négatif) |

Exemple : connaître le dernier signal d'une stratégie.

```python
data = t.lire_cours("BTC-USD", "2020-01-01", "2026-12-31")
cours, indicateurs = t.calculer_indicateurs(t.mme(100, 0, 0), data)
print(indicateurs["Indicateur1"].tail(3))
```

```text
Date
2026-12-27   -0.207871
2026-12-28   -0.209184
2026-12-29   -0.223877
Name: Indicateur1, dtype: float64
```

Les anomalies connues des cours de Yahoo sont corrigées par `debut_cours`, `correction_cours`,
`correction_dividendes` et `dividendes_exacts`, au début de `trading.py`.

## Limites de la simulation

- Les ordres sont exécutés au cours de clôture qui a servi à calculer le signal.
- Les impôts ne sont pas comptés, et les liquidités ne rapportent rien.
- Les taux de change sont ignorés : les cryptos sont cotées en dollars, et les montants sont donc en
  dollars même si les messages parlent d'euros.
- Les frais sont constants, même quand le marché est agité.
- Une ligne de cours est ignorée si l'un des quatre cours manque.
- La moyenne démarre au premier cours de la période : avec une longue durée, les premiers résultats
  dépendent de ce départ.
- De bons résultats passés ne garantissent rien pour l'avenir, surtout si le réglage a été choisi parce
  qu'il marchait sur ces mêmes cours.
