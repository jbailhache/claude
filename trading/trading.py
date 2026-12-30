
import yfinance as yf
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import math
import os
from dataclasses import dataclass
from typing import Callable

selection = [
    "AC.PA",       # Accor
    "AI.PA",       # Air Liquide
    "AIR.PA",      # Airbus
    "MT.AS",       # ArcelorMittal
    "CS.PA",       # AXA
    "BNP.PA",      # BNP Paribas
    "EN.PA",       # Bouygues
]

cac40 = [
    "AC.PA",       # Accor
    "AI.PA",       # Air Liquide
    "AIR.PA",      # Airbus
    "MT.AS",       # ArcelorMittal
    "CS.PA",       # AXA
    "BNP.PA",      # BNP Paribas
    "EN.PA",       # Bouygues
    "BVI.PA",      # Bureau Veritas
    "CAP.PA",      # Capgemini
    "CA.PA",       # Carrefour
    "ACA.PA",      # Crédit Agricole
    "BN.PA",       # Danone
    "DSY.PA",      # Dassault Systèmes
    "FGR.PA",      # Eiffage
    "ENGI.PA",     # Engie
    "EL.PA",       # EssilorLuxottica
    "ERF.PA",      # Eurofins Scientific
    "ENX.PA",      # Euronext
    "RMS.PA",      # Hermès International
    "KER.PA",      # Kering
    "OR.PA",       # L'Oréal
    "LR.PA",       # Legrand
    "MC.PA",       # LVMH
    "ML.PA",       # Michelin
    "ORA.PA",      # Orange
    "RI.PA",       # Pernod Ricard
    "PUB.PA",      # Publicis Groupe
    "RNO.PA",      # Renault
    "SAF.PA",      # Safran
    "SGO.PA",      # Saint-Gobain
    "SAN.PA",      # Sanofi
    "SU.PA",       # Schneider Electric
    "GLE.PA",      # Société Générale
    "STLAP.PA",    # Stellantis
    "STMPA.PA",    # STMicroelectronics
    "HO.PA",       # Thales
    "TTE.PA",      # TotalEnergies
    "URW.PA",      # Unibail-Rodamco-Westfield
    "VIE.PA",      # Veolia
    "DG.PA"        # Vinci
]

# Titres restés dans le CAC 40 sans interruption de 2010 à 2026
# Liste déduite des entrées et sorties connues de l'indice, à vérifier
cac40_permanents = [
    "AI.PA",       # Air Liquide
    "AIR.PA",      # Airbus
    "MT.AS",       # ArcelorMittal
    "CS.PA",       # AXA
    "BNP.PA",      # BNP Paribas
    "EN.PA",       # Bouygues
    "CAP.PA",      # Capgemini
    "CA.PA",       # Carrefour
    "ACA.PA",      # Crédit Agricole
    "BN.PA",       # Danone
    "ENGI.PA",     # Engie
    "EL.PA",       # EssilorLuxottica
    "KER.PA",      # Kering
    "OR.PA",       # L'Oréal
    "MC.PA",       # LVMH
    "ML.PA",       # Michelin
    "ORA.PA",      # Orange
    "RI.PA",       # Pernod Ricard
    "RNO.PA",      # Renault
    "SGO.PA",      # Saint-Gobain
    "SAN.PA",      # Sanofi
    "SU.PA",       # Schneider Electric
    "GLE.PA",      # Société Générale
    "TTE.PA",      # TotalEnergies
    "URW.PA",      # Unibail-Rodamco-Westfield
    "VIE.PA",      # Veolia
    "DG.PA"        # Vinci
]

# Composition du DAX depuis le 22 juin 2026 (entrée de Hochtief)
dax = [
    "ADS.DE",      # adidas
    "AIR.DE",      # Airbus (aussi dans cac40, coté à Paris)
    "ALV.DE",      # Allianz
    "BAS.DE",      # BASF
    "BAYN.DE",     # Bayer
    "BEI.DE",      # Beiersdorf
    "BMW.DE",      # BMW
    "BNR.DE",      # Brenntag
    "CBK.DE",      # Commerzbank
    "CON.DE",      # Continental
    "DTG.DE",      # Daimler Truck
    "DBK.DE",      # Deutsche Bank
    "DB1.DE",      # Deutsche Börse
    "DHL.DE",      # DHL Group (Deutsche Post)
    "DTE.DE",      # Deutsche Telekom
    "EOAN.DE",     # E.ON
    "FRE.DE",      # Fresenius
    "FME.DE",      # Fresenius Medical Care
    "G1A.DE",      # GEA Group
    "HNR1.DE",     # Hannover Rück
    "HEI.DE",      # Heidelberg Materials
    "HEN3.DE",     # Henkel
    "HOT.DE",      # Hochtief
    "IFX.DE",      # Infineon
    "MBG.DE",      # Mercedes-Benz Group
    "MRK.DE",      # Merck
    "MTX.DE",      # MTU Aero Engines
    "MUV2.DE",     # Munich Re
    "QIA.DE",      # Qiagen
    "RHM.DE",      # Rheinmetall
    "RWE.DE",      # RWE
    "SAP.DE",      # SAP
    "G24.DE",      # Scout24
    "SIE.DE",      # Siemens
    "ENR.DE",      # Siemens Energy
    "SHL.DE",      # Siemens Healthineers
    "SY1.DE",      # Symrise
    "VOW3.DE",     # Volkswagen
    "VNA.DE",      # Vonovia
    "ZAL.DE"       # Zalando
]

cryptos = [
    "BTC-USD",       # Bitcoin
    "ETH-USD",       # Ethereum
    "USDT-USD",      # Tether (USD₮)
    "BNB-USD",       # BNB (Binance Coin)
    "XRP-USD",       # XRP (Ripple)
    "SOL-USD",       # Solana
    "USDC-USD",      # USD Coin
    "DOGE-USD",      # Dogecoin
    "ADA-USD",       # Cardano
    "TRX-USD",       # TRON
    "AVAX-USD",      # Avalanche
    "LINK-USD",      # Chainlink
    #"TON11419-USD",  # Toncoin
    "SHIB-USD",      # Shiba Inu
    "DOT-USD",       # Polkadot
    "BCH-USD",       # Bitcoin Cash
    "LTC-USD",       # Litecoin
    "NEAR-USD",      # NEAR Protocol
    "UNI7083-USD",   # Uniswap
    "XLM-USD",       # Stellar Lumens
    "ETC-USD",       # Ethereum Classic
    "ATOM-USD",      # Cosmos (ATOM)
    "ICP-USD",       # Internet Computer
    "FIL-USD",       # Filecoin
    "APT21794-USD",  # Aptos
    "ARB-USD",       # Arbitrum
    "OP-USD",        # Optimism
    "INJ-USD",       # Injective
    "AAVE-USD",      # Aave
    "SUI20947-USD"   # Sui
]

display_traces = False
display_debug = False
display_graph = False     

def enregistrer_ticker(ticker, debut, fin):
    data = yf.download(ticker,
        start=debut,
        end=fin,
        interval="1d",
        auto_adjust=False,
        progress=False
    )
    if data.empty:
        # ne pas écraser un fichier existant par un fichier vide
        print(f"{ticker}: aucun cours téléchargé, rien n'est enregistré")
        return
    os.makedirs("cours", exist_ok=True)
    data.to_pickle("cours/"+ticker+".pkl")
    
def enregistrer_liste(lt, debut, fin):
    for ticker in lt:
        print(ticker)
        enregistrer_ticker(ticker, debut, fin)
        
def enregistrer_cac40_2023_2026():
    enregistrer_liste(cac40, "2022-12-28", "2026-12-28")        
        
k0 = 1000000.0 

bfees = 5.0
bfees_rate = 0.001
sfees = 5.0
sfees_rate = 0.001

if False:
    bfees = 0.0
    bfees_rate = 0.0
    sfees = 0.0
    sfees_rate = 0.0
              
@dataclass
class Indicateur:
    # Regroupe tous les paramètres liés à un indicateur
    nom: str
    mt: np.ndarray          # matrice de calcul des indicateurs
    buy_threshold: float    # on achète si le signal est supérieur ou égal à ce seuil
    sell_threshold: float   # on vend si le signal est inférieur ou égal à ce seuil
    init_rows: int = 5      # nombre de lignes au début sans achat ni vente
    proches_cours: tuple = ()   # indices dans newind des indicateurs proches du log du cours,
                                # les seuls affichés dans le graphique avec le cours
    noms: tuple = ()        # noms des éléments de newind, dans l'ordre, pour la légende
    init: Callable = None   # reçoit les log des cours ohlc, renvoie les valeurs initiales
                            # si None, on part de l'état d'équilibre (voir init_equilibre)

    def __post_init__(self):
        if self.init is None:
            # L'équilibre n'a de sens que si les anciennes valeurs s'oublient avec le temps
            m = self.mt.shape[0]
            rayon = np.abs(np.linalg.eigvals(self.mt[:, :m])).max()
            if rayon >= 1.0 - 1e-9:
                raise ValueError(f"{self.nom}: pas d'état d'équilibre stable "
                                 f"(valeur propre de module {rayon:.6f}), il faut fournir init")

    def nom_element(self, i):
        # Nom de newind[i], ou à défaut le nom de sa colonne dans les résultats
        if i < len(self.noms):
            return self.noms[i]
        return f"Indicateur{i+1}"

def init_equilibre(mt, ohlc):
    # Valeurs des indicateurs si les cours avaient toujours été égaux à ohlc
    # Avec mt = [A | B], c'est la solution x de x = A x + B ohlc
    m = mt.shape[0]
    A = mt[:, :m]
    B = mt[:, m:]
    return np.linalg.solve(np.eye(m) - A, B @ np.array(ohlc))

def mt_mme(p):
    a = 2.0 / (p + 1.0)
    return np.array([[0.0, a-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0-a], 
                     [0.0, 1.0-a, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, a],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     ])                                                  
          
def mme(p, buy_threshold=0.01, sell_threshold=-0.04, init_rows=5):
    # Moyenne mobile exponentielle sur p jours
    return Indicateur(f"MME {p}", mt_mme(p), buy_threshold, sell_threshold, init_rows,
                      proches_cours=(1,), noms=("Signal", f"MME {p}"))

def mt_macd(p_court, p_long, p_signal):
    # indicateur 0 : signal = MACD - ligne de signal
    # indicateur 1 : MME courte
    # indicateur 2 : MME longue
    # indicateur 3 : ligne de signal = MME du MACD
    a = 2.0 / (p_court + 1.0)
    b = 2.0 / (p_long + 1.0)
    c = 2.0 / (p_signal + 1.0)
    mt = np.zeros((6, 10))
    mt[1, 1] = 1.0 - a
    mt[1, 9] = a
    mt[2, 2] = 1.0 - b
    mt[2, 9] = b
    macd = mt[1] - mt[2]    # MACD = MME courte - MME longue
    mt[3] = c * macd
    mt[3, 3] = 1.0 - c
    mt[0] = macd - mt[3]
    return mt

def macd(p_court=12, p_long=26, p_signal=9, buy_threshold=0.0, sell_threshold=0.0, init_rows=26):
    # Croisement du MACD (calculé sur le log des cours) et de sa ligne de signal
    return Indicateur(f"MACD {p_court} {p_long} {p_signal}", mt_macd(p_court, p_long, p_signal),
                      buy_threshold, sell_threshold, init_rows, proches_cours=(1, 2),
                      noms=("Signal", f"MME {p_court}", f"MME {p_long}", "Ligne de signal"))

def calcul_ind(indicateur, newind, ohlc):
    # p = 20
    if newind is None:
        # initial value
        # return np.array([0.0, ohlc[3], 0.0, 0.0, 0.0, 0.0])
        if indicateur.init is None:
            return init_equilibre(indicateur.mt, ohlc)
        return indicateur.init(ohlc)
    else:
        # next value
        return indicateur.mt @ np.hstack((newind, ohlc)).reshape(-1,1).flatten()        
    
def cours_valide(cours):
    return not np.isnan(cours) and cours > 0.0

def ohlc_valide(ohlc):
    # vrai si les 4 cours open, high, low, close sont valides
    return all(cours_valide(cours) for cours in ohlc)

def calculer_indicateurs(indicateur, data):
    # Renvoie les cours et les indicateurs des lignes valides de data
    # Si un des 4 cours est manquant, on ignore la ligne
    cours = data[["Open", "High", "Low", "Close"]]
    cours = cours[[ohlc_valide(ohlc) for ohlc in cours.to_numpy()]]
    newind = None
    lignes = []
    for ohlc in cours.to_numpy():
        ohlc_log = [np.log(c) for c in ohlc]
        newind = calcul_ind(indicateur, newind, ohlc_log)
        lignes.append(newind)
    colonnes = [f"Indicateur{i+1}" for i in range(indicateur.mt.shape[0])]
    return cours, pd.DataFrame(lignes, index=cours.index, columns=colonnes)

def trade(indicateur, data):
    # data doit contenir au moins une ligne avec 4 cours valides
    cours, resultats = calculer_indicateurs(indicateur, data)
    k = k0
    n = 0
    actions_detenues = []
    valeur_portefeuille = []
    rownum = 0
    for ohlc, newind in zip(cours.to_numpy().tolist(), resultats.to_numpy()):
        rownum = rownum + 1
        if display_debug:
            print(ohlc, end="")
            print(newind, end="")
        if rownum > indicateur.init_rows and newind[0] >= indicateur.buy_threshold: 
            # buy            
            if display_debug:
                print("*** BUY ***", end="")
            b = int((k - bfees) / (ohlc[3] * (1 + bfees_rate)))
            if (b > 0.0):
                n = n + b
                k = k - bfees - b * ohlc[3] * (1 + bfees_rate)
        elif rownum > indicateur.init_rows and newind[0] <= indicateur.sell_threshold:
        #elif newind[0] <= -1:
            # sell
            if display_debug:
                print("*** SELL ***", end="")
            if n > 0:
                k = k - sfees + n * ohlc[3] * (1 - sfees_rate)
                n = 0            
        total = k + n * ohlc[3]
        if display_traces or display_debug:
            print(f" k={k:.2f} n={n} total:{total:.2f}")
        actions_detenues.append(n)
        valeur_portefeuille.append(k + n * ohlc[3])
    resultats["Actions détenues"] = actions_detenues
    resultats["Valeur portefeuille"] = valeur_portefeuille
    return resultats, total
                   
def acheter_conserver(data):
    # Valeur du portefeuille si on achète le maximum d'actions à la clôture de la
    # première ligne valide, avec les mêmes frais que trade, et qu'on ne vend jamais
    # data doit contenir au moins une ligne avec 4 cours valides
    valides = [ohlc_valide(ohlc) for ohlc in data[["Open", "High", "Low", "Close"]].to_numpy()]
    close = data["Close"][valides]
    n = max(0, int((k0 - bfees) / (close.iloc[0] * (1 + bfees_rate))))
    k = k0
    if n > 0:
        k = k0 - bfees - n * close.iloc[0] * (1 + bfees_rate)
    return k + n * close

def rendement_annualise(valeurs):
    # valeurs : valeur du portefeuille indexée par date, avec k0 comme capital initial
    annees = (valeurs.index[-1] - valeurs.index[0]).days / 365.25
    if annees <= 0:
        return np.nan
    return (valeurs.iloc[-1] / k0) ** (1 / annees) - 1

def perte_maximale(valeurs):
    # plus forte baisse depuis un plus haut (nombre négatif ou nul)
    return (valeurs / valeurs.cummax() - 1).min()

def trade_ticker(indicateur, ticker, debut, fin):
    # Renvoie la valeur finale du portefeuille, ou None s'il n'y a pas de cours
    resultats = simuler_ticker(indicateur, ticker, debut, fin)
    if resultats is None:
        return None
    return resultats["Valeur portefeuille"].iloc[-1]

def lire_cours(ticker, debut, fin):
    # Renvoie les cours enregistrés, ou None s'il n'y a aucune ligne valide
    # data = yf.Ticker(ticker).history(start=debut, end=fin)
    #data = yf.download(ticker,
    #    start=debut,
    #    end=fin,
    #    interval="1d",
    #    auto_adjust=False,
    #    progress=False
    #)
    fichier = "cours/"+ticker+".pkl"
    if not os.path.exists(fichier):
        return None
    all_data = pd.read_pickle(fichier)
    if all_data.empty:
        return None
    data = all_data.loc[debut:fin]
    # Aplatir les colonnes si elles sont sur deux niveaux
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.droplevel(1)
    if not any(ohlc_valide(ohlc) for ohlc in data[["Open", "High", "Low", "Close"]].to_numpy()):
        return None
    return data

def simuler_ticker(indicateur, ticker, debut, fin):
    # Renvoie les résultats jour par jour, ou None s'il n'y a pas de cours
    data = lire_cours(ticker, debut, fin)
    if data is None:
        return None
    if display_debug:
        print(data)
    # Calcul de tous les indicateurs
    resultats, total = trade(indicateur, data)    
    resultats["Acheter et conserver"] = acheter_conserver(data)
    # Ajout de toutes les colonnes au DataFrame initial
    data = pd.concat([data, resultats], axis=1)                     
    
    if display_graph:

        fig = make_subplots(
            rows=3,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.06,
            row_heights=[0.5, 0.25, 0.25],
            subplot_titles=(
                f"Cours {ticker} et indicateurs",
                "Nombre d'actions détenues",
                "Valeur totale du portefeuille"
            )
        )
        
        # Graphique supérieur : cours de clôture
        fig.add_trace(go.Scatter(
            x=data.index,
            y=np.log(data["Close"]),
            name="Log(Close)"
        ), row=1, col=1)
        
        # Graphique supérieur : indicateurs proches du cours
        for i in indicateur.proches_cours:
            fig.add_trace(go.Scatter(
                x=resultats.index,
                y=resultats[f"Indicateur{i+1}"],
                name=indicateur.nom_element(i)
            ), row=1, col=1)
        
        # Graphique inférieur : nombre d'actions détenues
        fig.add_trace(go.Scatter(
            x=resultats.index,
            y=resultats["Actions détenues"],
            name="Actions détenues",
            mode="lines",
            line_shape="hv"
        ), row=2, col=1)
        
        # Troisième graphique : valeur totale du portefeuille
        fig.add_trace(go.Scatter(
            x=resultats.index,
            y=resultats["Valeur portefeuille"],
            name="Valeur portefeuille",
            mode="lines"
        ), row=3, col=1)
        fig.add_trace(go.Scatter(
            x=resultats.index,
            y=resultats["Acheter et conserver"],
            name="Acheter et conserver",
            mode="lines"
        ), row=3, col=1)
    
        # Mise en forme
        fig.update_layout(
            title=f"{ticker} - {indicateur.nom} - Cours, indicateurs et portefeuille",
            template="plotly_white",
            hovermode="x unified",
            height=800
        )
        
        fig.update_yaxes(title_text="Logarithme du cours", row=1, col=1)
        fig.update_yaxes(title_text="Nombre d'actions", row=2, col=1)
        fig.update_yaxes(title_text="Capital (€)", row=3, col=1)
        
        fig.update_xaxes(title_text="Date", row=3, col=1)
        
        fig.show()    
        
    return resultats
        
def valeur_moyenne(valeurs):
    # Valeur moyenne des portefeuilles, jour par jour. Un ticker sans cours un jour
    # donné garde sa dernière valeur, ou k0 si sa cotation n'a pas encore commencé
    return pd.DataFrame(valeurs).sort_index().ffill().fillna(k0).mean(axis=1)

def trade_list(indicateur, lt, debut, fin):
    strategie = {}
    conserver = {}
    print(f"{indicateur.nom}, du {debut} au {fin}")
    print(f"{'stratégie':>12} {'conserver':>12} {'écart':>12}")
    for ticker in lt:
        resultats = simuler_ticker(indicateur, ticker, debut, fin)
        if resultats is None:
            print(f"{'---':>12} {'---':>12} {'---':>12} {ticker} (aucun cours, ignoré)")
            continue
        strategie[ticker] = resultats["Valeur portefeuille"]
        conserver[ticker] = resultats["Acheter et conserver"]
        fs = strategie[ticker].iloc[-1]
        fc = conserver[ticker].iloc[-1]
        print(f"{fs:12.2f} {fc:12.2f} {fs-fc:+12.2f} {ticker}")
    if len(strategie) == 0:
        print("moyenne: aucun ticker avec des cours")
        return
    ms = valeur_moyenne(strategie)
    mc = valeur_moyenne(conserver)
    print(f"{ms.iloc[-1]:12.2f} {mc.iloc[-1]:12.2f} {ms.iloc[-1]-mc.iloc[-1]:+12.2f} moyenne")
    print(f"{rendement_annualise(ms):12.2%} {rendement_annualise(mc):12.2%} {'':12} rendement annualisé")
    print(f"{perte_maximale(ms):12.2%} {perte_maximale(mc):12.2%} {'':12} perte maximale")
    gagnants = sum(strategie[t].iloc[-1] > conserver[t].iloc[-1] for t in strategie)
    print(f"stratégie meilleure sur {gagnants} tickers sur {len(strategie)}")
    
def marche_en_hausse(close, periode):
    # close : cours de clôture, une colonne par ticker, sans trou après le premier cours
    # Vrai les jours où l'indice du marché est au-dessus de sa MME sur periode jours
    # L'indice suit la moyenne des variations quotidiennes de tous les tickers
    variations = close.pct_change(fill_method=None).mean(axis=1).fillna(0.0)
    log_indice = np.log1p(variations).cumsum()
    return log_indice > log_indice.ewm(span=periode, adjust=False).mean()

def simuler_portefeuille(indicateur, lt, debut, fin, max_positions=10, filtre_marche=None):
    # Un seul capital k0 pour tous les tickers de lt, avec au plus max_positions titres
    # détenus en même temps. Chaque jour, on vend d'abord, puis on achète les titres au
    # signal le plus fort, chacun pour 1/max_positions de la valeur du portefeuille.
    # Si filtre_marche est donné (par exemple 200), on n'achète que les jours où le
    # marché est au-dessus de sa MME sur filtre_marche jours. Les ventes ne changent pas.
    # Renvoie les résultats jour par jour et la liste des ordres, ou None sans cours
    close = {}
    signal = {}
    conserver = {}
    for ticker in lt:
        data = lire_cours(ticker, debut, fin)
        if data is None:
            print(f"{ticker} (aucun cours, ignoré)")
            continue
        cours, indicateurs = calculer_indicateurs(indicateur, data)
        close[ticker] = cours["Close"]
        # pas d'ordre pendant les init_rows premières lignes de chaque ticker
        signal[ticker] = indicateurs["Indicateur1"].iloc[indicateur.init_rows:]
        conserver[ticker] = acheter_conserver(data)
    if len(close) == 0:
        return None
    close = pd.DataFrame(close).sort_index()
    signal = pd.DataFrame(signal).reindex(index=close.index, columns=close.columns)
    # un titre sans cours un jour donné est évalué à son dernier cours connu
    dernier = close.ffill()
    if filtre_marche is None:
        achat_permis = pd.Series(True, index=close.index)
    else:
        achat_permis = marche_en_hausse(dernier, filtre_marche)

    k = k0
    n = {}          # nombre d'actions de chaque titre détenu
    ordres = []
    lignes = []
    for date in close.index:
        cours = dernier.loc[date]
        # un titre sans cours ce jour-là n'a pas de signal et n'est donc pas échangé
        sig = signal.loc[date].dropna()
        # ventes
        for ticker in [t for t in n if t in sig.index and sig[t] <= indicateur.sell_threshold]:
            k = k - sfees + n[ticker] * cours[ticker] * (1 - sfees_rate)
            ordres.append((date, "vente", ticker, n.pop(ticker), cours[ticker]))
        # achats, du signal le plus fort au plus faible
        total = k + sum(n[t] * cours[t] for t in n)
        achats = sig[sig >= indicateur.buy_threshold].sort_values(ascending=False, kind="stable")
        for ticker in achats.index:
            if not achat_permis[date] or len(n) >= max_positions:
                break
            if ticker in n:
                continue
            budget = min(k, total / max_positions)
            b = int((budget - bfees) / (cours[ticker] * (1 + bfees_rate)))
            if b > 0:
                k = k - bfees - b * cours[ticker] * (1 + bfees_rate)
                n[ticker] = b
                ordres.append((date, "achat", ticker, b, cours[ticker]))
        total = k + sum(n[t] * cours[t] for t in n)
        if display_traces:
            print(f"{date:%Y-%m-%d} k={k:.2f} positions={len(n)} total:{total:.2f}")
        lignes.append((total, k, len(n)))
    resultats = pd.DataFrame(lignes, index=close.index,
                             columns=["Valeur portefeuille", "Liquidités", "Positions"])
    resultats["Acheter et conserver"] = valeur_moyenne(conserver)
    ordres = pd.DataFrame(ordres, columns=["Date", "Ordre", "Ticker", "Actions", "Cours"])
    return resultats, ordres

def trade_portefeuille(indicateur, lt, debut, fin, max_positions=10, filtre_marche=None):
    # Simule un capital commun, affiche le bilan et renvoie les résultats et les ordres
    simulation = simuler_portefeuille(indicateur, lt, debut, fin, max_positions, filtre_marche)
    if simulation is None:
        print("aucun ticker avec des cours")
        return None
    resultats, ordres = simulation
    vs = resultats["Valeur portefeuille"]
    vc = resultats["Acheter et conserver"]
    investi = (1 - resultats["Liquidités"] / vs).mean()
    description = f"{max_positions} positions maximum"
    if filtre_marche is not None:
        description += f", filtre de marché MME {filtre_marche}"
    print(f"{indicateur.nom}, du {debut} au {fin}, capital commun, {description}")
    print(f"{'stratégie':>12} {'conserver':>12}")
    print(f"{vs.iloc[-1]:12.2f} {vc.iloc[-1]:12.2f} valeur finale")
    print(f"{rendement_annualise(vs):12.2%} {rendement_annualise(vc):12.2%} rendement annualisé")
    print(f"{perte_maximale(vs):12.2%} {perte_maximale(vc):12.2%} perte maximale")
    print(f"{len(ordres)} ordres, capital investi à {investi:.0%} en moyenne")

    if display_graph:
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.08,
            row_heights=[0.7, 0.3],
            subplot_titles=("Valeur totale du portefeuille", "Nombre de titres détenus")
        )
        for colonne in ["Valeur portefeuille", "Acheter et conserver"]:
            fig.add_trace(go.Scatter(
                x=resultats.index,
                y=resultats[colonne],
                name=colonne,
                mode="lines"
            ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=resultats.index,
            y=resultats["Positions"],
            name="Titres détenus",
            mode="lines",
            line_shape="hv"
        ), row=2, col=1)
        fig.update_layout(
            title=f"{indicateur.nom} - Capital commun, {description}",
            template="plotly_white",
            hovermode="x unified",
            height=800
        )
        fig.update_yaxes(title_text="Capital (€)", row=1, col=1)
        fig.update_yaxes(title_text="Nombre de titres", row=2, col=1)
        fig.update_xaxes(title_text="Date", row=2, col=1)
        fig.show()

    return resultats, ordres

# Exemple :
# trade_list(mme(20), cac40, "2024-01-01", "2025-01-01")
# trade_list(macd(12, 26, 9), cac40, "2024-01-01", "2025-01-01")
# trade_portefeuille(mme(20), cac40, "2024-01-01", "2025-01-01", max_positions=10)
# trade_portefeuille(mme(20), cac40, "2024-01-01", "2025-01-01", max_positions=10, filtre_marche=200)
   
