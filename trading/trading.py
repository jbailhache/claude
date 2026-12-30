
import yfinance as yf
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import math
import os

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
init_rows = 5
buy_threshold = 0.01
sell_threshold = -0.04

if False:
    bfees = 0.0
    bfees_rate = 0.0
    sfees = 0.0
    sfees_rate = 0.0
              
def mt_mme(p):
    a = 2.0 / (p + 1.0)
    return np.array([[0.0, a-1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0-a], 
                     [0.0, 1.0-a, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, a],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                     ])          
          
def calcul_ind(mt, newind, ohlc):
    # p = 20
    if newind is None:
        # initial value
        return np.array([0.0, ohlc[3], 0.0, 0.0, 0.0, 0.0])
    else:
        # next value
        return mt @ np.hstack((newind, ohlc)).reshape(-1,1).flatten()        
    
def cours_valide(cours):
    return not np.isnan(cours) and cours > 0.0

def ohlc_valide(ohlc):
    # vrai si les 4 cours open, high, low, close sont valides
    return all(cours_valide(cours) for cours in ohlc)

def trade(mt, data):
    # data doit contenir au moins une ligne avec 4 cours valides
    indicateurs = None
    newind = None
    k = k0
    n = 0
    dates = []
    actions_detenues = []
    valeur_portefeuille = []
    rownum = 0
    for date, row in data.iterrows():
      ohlc = row[["Open", "High", "Low", "Close"]].to_list()
      if display_debug:
        print(ohlc, end="")
      # Si un des 4 cours est manquant, on ignore la ligne
      if ohlc_valide(ohlc):
        rownum = rownum + 1
        ohlc_log = [np.log(cours) for cours in ohlc]
        #if display_debug:
        #    print(ohlc_log, end="")
        newind = calcul_ind(mt, newind, ohlc_log)
        if display_debug:
            print(newind, end="")
        if rownum > init_rows and newind[0] >= buy_threshold: 
            # buy            
            if display_debug:
                print("*** BUY ***", end="")
            b = int((k - bfees) / (ohlc[3] * (1 + bfees_rate)))
            if (b > 0.0):
                n = n + b
                k = k - bfees - b * ohlc[3] * (1 + bfees_rate)
        elif rownum > init_rows and newind[0] <= sell_threshold:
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
        dates.append(date)
        actions_detenues.append(n)
        valeur_portefeuille.append(k + n * ohlc[3])
        if indicateurs is None:
            indicateurs = [[] for _ in newind]
        for i, valeur in enumerate(newind):
            indicateurs[i].append(valeur)
    resultats = pd.DataFrame(
        {f"Indicateur{i+1}": ind for i, ind in enumerate(indicateurs)},
        index=dates
    )       
    resultats["Actions détenues"] = actions_detenues
    resultats["Valeur portefeuille"] = valeur_portefeuille
    return resultats, total
                   
def trade_ticker(ticker, debut, fin):
    # Renvoie la valeur finale du portefeuille, ou None s'il n'y a pas de cours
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
    if display_debug:
        print(data)
    # Calcul de tous les indicateurs
    mt = mt_mme(20)
    resultats, total = trade(mt, data)    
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
        
        # Graphique supérieur : indicateurs sauf Indicateur1
        for colonne in resultats.columns:
            if colonne != "Indicateur1" and colonne != "Actions détenues" and colonne != "Valeur portefeuille":
                fig.add_trace(go.Scatter(
                    x=resultats.index,
                    y=resultats[colonne],
                    name=colonne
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
    
        # Mise en forme
        fig.update_layout(
            title=f"{ticker} - Cours, indicateurs et portefeuille",
            template="plotly_white",
            hovermode="x unified",
            height=800
        )
        
        fig.update_yaxes(title_text="Logarithme du cours", row=1, col=1)
        fig.update_yaxes(title_text="Nombre d'actions", row=2, col=1)
        fig.update_yaxes(title_text="Capital (€)", row=3, col=1)
        
        fig.update_xaxes(title_text="Date", row=3, col=1)
        
        fig.show()    
        
    return total
        
def trade_list(lt, debut, fin):
    n = 0
    total = 0.0
    for ticker in lt:
        final = trade_ticker(ticker, debut, fin)
        if final is None:
            print(f"{'---':>9} {ticker} (aucun cours, ignoré)")
            continue
        n = n + 1
        total = total + final
        print(f"{final:9.2f} {ticker}")
    if n == 0:
        print("moyenne: aucun ticker avec des cours")
        return
    moyenne = total / n
    print(f"moyenne: {moyenne:9.2f}")
           
