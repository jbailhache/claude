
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

# Dates d'entrée (incluse) et de sortie (exclue) du CAC 40 depuis 2010, None si toujours membre
# "2010-01-01" signifie que le titre était déjà dans l'indice à cette date
# Source : https://fr.wikipedia.org/wiki/CAC_40 (consulté en décembre 2026)
# Euroapi, présent quelques semaines en 2022 après sa scission de Sanofi, est omis
cac40_dates = {
    "AC.PA": [("2010-01-01", "2020-09-21"), ("2024-03-18", None)],  # Accor
    "AI.PA": [("2010-01-01", None)],  # Air Liquide
    "AIR.PA": [("2010-01-01", None)],  # Airbus
    "MT.AS": [("2010-01-01", None)],  # ArcelorMittal
    "CS.PA": [("2010-01-01", None)],  # AXA
    "BNP.PA": [("2010-01-01", None)],  # BNP Paribas
    "EN.PA": [("2010-01-01", None)],  # Bouygues
    "BVI.PA": [("2024-12-23", None)],  # Bureau Veritas
    "CAP.PA": [("2010-01-01", None)],  # Capgemini
    "CA.PA": [("2010-01-01", None)],  # Carrefour
    "ACA.PA": [("2010-01-01", None)],  # Crédit Agricole
    "BN.PA": [("2010-01-01", None)],  # Danone
    "DSY.PA": [("2018-09-24", None)],  # Dassault Systèmes
    "FGR.PA": [("2025-12-22", None)],  # Eiffage
    "ENGI.PA": [("2010-01-01", None)],  # Engie
    "EL.PA": [("2010-01-01", None)],  # EssilorLuxottica
    "ERF.PA": [("2021-09-17", None)],  # Eurofins Scientific
    "ENX.PA": [("2025-09-22", None)],  # Euronext
    "RMS.PA": [("2018-06-18", None)],  # Hermès International
    "KER.PA": [("2010-01-01", None)],  # Kering
    "OR.PA": [("2010-01-01", None)],  # L'Oréal
    "LR.PA": [("2011-12-19", None)],  # Legrand
    "MC.PA": [("2010-01-01", None)],  # LVMH
    "ML.PA": [("2010-01-01", None)],  # Michelin
    "ORA.PA": [("2010-01-01", None)],  # Orange
    "RI.PA": [("2010-01-01", None)],  # Pernod Ricard
    "PUB.PA": [("2010-09-20", None)],  # Publicis Groupe
    "RNO.PA": [("2010-01-01", None)],  # Renault
    "SAF.PA": [("2011-09-19", None)],  # Safran
    "SGO.PA": [("2010-01-01", None)],  # Saint-Gobain
    "SAN.PA": [("2010-01-01", None)],  # Sanofi
    "SU.PA": [("2010-01-01", None)],  # Schneider Electric
    "GLE.PA": [("2010-01-01", None)],  # Société Générale
    "STLAP.PA": [("2021-01-18", None)],  # Stellantis
    "STMPA.PA": [("2010-01-01", "2013-12-23"), ("2017-09-18", None)],  # STMicroelectronics
    "HO.PA": [("2019-06-24", None)],  # Thales
    "TTE.PA": [("2010-01-01", None)],  # TotalEnergies
    "URW.PA": [("2010-01-01", None)],  # Unibail-Rodamco-Westfield
    "VIE.PA": [("2010-01-01", None)],  # Veolia
    "DG.PA": [("2010-01-01", None)],  # Vinci
    "EDEN.PA": [("2023-06-19", "2025-12-22")],  # Edenred
    "TEP.PA": [("2020-06-22", "2025-09-22")],  # Teleperformance
    # Vivendi est sorti le 2024-12-23, mais ses cours Yahoo sont faux à partir du 2024-12-09
    # (fausse chute de 78 % avant sa scission du 16) : on le sort donc le 2024-12-06
    "VIV.PA": [("2010-01-01", "2023-06-19"), ("2023-12-18", "2024-12-06")],  # Vivendi
    "ALO.PA": [("2010-01-01", "2016-03-21"), ("2020-09-21", "2024-03-18")],  # Alstom
    "WLN.PA": [("2019-05-03", "2019-06-24"), ("2020-03-23", "2023-12-18")],  # Worldline
    "ATO.PA": [("2017-03-20", "2021-09-17")],  # Atos
    "SW.PA": [("2016-03-21", "2020-06-22")],  # Sodexo
    "FTI.PA": [("2010-01-01", "2020-03-23")],  # TechnipFMC, avant 2017 Technip (plus coté à Paris)
    "FR.PA": [("2014-06-23", "2019-06-24")],  # Valeo
    "SOLB.BR": [("2012-09-24", "2018-09-24")],  # Solvay (coté à Bruxelles)
    "LG.PA": [("2010-01-01", "2018-06-18")],  # Lafarge puis LafargeHolcim (plus coté à Paris)
    "NOKIA.HE": [("2016-01-07", "2017-09-18")],  # Nokia (coté à Helsinki)
    "LI.PA": [("2015-12-21", "2017-03-20")],  # Klépierre
    "ALU.PA": [("2010-01-01", "2012-12-24"), ("2013-12-23", "2016-01-07")],  # Alcatel-Lucent (disparu en 2016)
    "EDF.PA": [("2010-01-01", "2015-12-21")],  # EDF (retiré de la cote en 2023)
    "GTO.PA": [("2012-12-24", "2015-03-23")],  # Gemalto (racheté en 2019)
    "UG.PA": [("2010-01-01", "2012-09-24"), ("2015-03-23", "2021-01-18")],  # Peugeot (devenu Stellantis en 2021)
    "VK.PA": [("2010-01-01", "2014-06-23")],  # Vallourec
    "SEV.PA": [("2010-01-01", "2011-12-19")],  # Suez Environnement (retiré de la cote en 2022)
    "KN.PA": [("2010-09-20", "2011-09-19")],  # Natixis (retiré de la cote en 2021)
    "DEXB.BR": [("2010-01-01", "2010-09-20")],  # Dexia (retiré de la cote)
    "MMB.PA": [("2010-01-01", "2010-09-20")],  # Lagardère
}

# Dates d'entrée (incluse) et de sortie (exclue) de l'AEX (Amsterdam) depuis 2010, comme cac40_dates
# L'indice compte 25 titres, puis 30 depuis le 22 septembre 2025
# Sources : https://nl.wikipedia.org/wiki/AEX (consulté en décembre 2026), complété par la presse
# (iex.nl, fd.nl) pour 2012-2015 et pour les dates de Prosus, Altice, Klépierre et InPost
# La composition de début 2010 est déduite en remontant les changements depuis la liste actuelle
aex_dates = {
    "AALB.AS": [("2015-03-23", "2020-03-23"), ("2026-06-22", None)],  # Aalberts
    "ABN.AS": [("2016-03-21", "2021-03-22"), ("2023-03-20", None)],  # ABN AMRO
    "ADYEN.AS": [("2019-03-18", None)],  # Adyen
    "AGN.AS": [("2010-01-01", None)],  # Aegon
    "AD.AS": [("2010-01-01", None)],  # Ahold Delhaize (Ahold avant 2016)
    "AKZA.AS": [("2010-01-01", None)],  # AkzoNobel
    "MT.AS": [("2010-01-01", None)],  # ArcelorMittal
    "ASM.AS": [("2020-03-23", None)],  # ASM International
    "ASML.AS": [("2010-01-01", None)],  # ASML
    "ASRNL.AS": [("2018-03-19", "2021-12-20"), ("2023-03-20", None)],  # ASR Nederland
    "BESI.AS": [("2021-03-22", None)],  # BE Semiconductor
    "CVC.AS": [("2025-09-22", None)],  # CVC Capital Partners
    "DSFIR.AS": [("2023-04-18", None)],  # DSM-Firmenich (succède à DSM)
    "EXO.AS": [("2022-12-19", None)],  # Exor
    "HEIA.AS": [("2010-01-01", None)],  # Heineken
    "IMCD.AS": [("2019-03-18", None)],  # IMCD
    "INGA.AS": [("2010-01-01", None)],  # ING
    "KPN.AS": [("2010-01-01", None)],  # KPN
    "MICC.AS": [("2025-12-08", None)],  # Magnum Ice Cream
    "NN.AS": [("2015-03-23", None)],  # NN Group
    "PHIA.AS": [("2010-01-01", None)],  # Philips
    "PRX.AS": [("2019-12-23", None)],  # Prosus
    "RAND.AS": [("2010-01-01", "2026-03-23"), ("2026-12-21", None)],  # Randstad
    "REN.AS": [("2010-01-01", None)],  # RELX (Reed Elsevier avant 2015)
    "SBMO.AS": [("2010-01-01", "2015-03-23"), ("2016-03-21", "2018-03-19"), ("2026-03-23", None)],  # SBM Offshore
    "SHELL.AS": [("2010-01-01", None)],  # Shell
    "UNA.AS": [("2010-01-01", None)],  # Unilever
    "UMG.AS": [("2021-12-20", None)],  # Universal Music Group
    "WDP.BR": [("2025-09-22", None)],  # WDP (coté à Bruxelles et Amsterdam)
    "WKL.AS": [("2010-01-01", None)],  # Wolters Kluwer
    "INPST.AS": [("2025-09-22", "2026-10-23")],  # InPost (retiré de la cote en 2026)
    "JDEP.AS": [("2025-09-22", "2026-04-30")],  # JDE Peet's (retiré de la cote en 2026)
    "TKWY.AS": [("2019-06-11", "2019-12-23"), ("2020-03-23", "2022-12-19"), ("2025-09-22", "2025-12-08")],  # Just Eat Takeaway (Takeaway.com avant 2020)
    "DSM.AS": [("2010-01-01", "2023-04-18")],  # DSM (devenu DSM-Firmenich en 2023)
    "LIGHT.AS": [("2018-03-19", "2019-03-18"), ("2021-03-22", "2023-03-20")],  # Signify (Philips Lighting avant 2018)
    "URW.PA": [("2010-01-01", "2023-03-20")],  # Unibail-Rodamco-Westfield
    "GLPG.AS": [("2016-06-20", "2021-03-22")],  # Galapagos
    "VPK.AS": [("2015-03-23", "2020-03-23")],  # Vopak
    "GTO.AS": [("2013-06-24", "2019-03-29")],  # Gemalto (racheté en 2019)
    "ATC.AS": [("2014-12-22", "2019-03-18")],  # Altice (retiré de la cote en 2021)
    "BOKA.AS": [("2010-01-01", "2013-03-18"), ("2014-03-24", "2018-03-19")],  # Boskalis (retiré de la cote en 2022)
    "TNTE.AS": [("2011-05-26", "2016-06-20")],  # TNT Express (racheté en 2016)
    "DL.AS": [("2014-03-24", "2016-03-21")],  # Delta Lloyd (racheté en 2017)
    "OCI.AS": [("2014-03-24", "2016-03-21")],  # OCI
    "FUR.AS": [("2010-01-01", "2015-03-23")],  # Fugro
    "LI.PA": [("2015-01-12", "2015-03-23")],  # Klépierre (a repris la place de Corio)
    "CORA.AS": [("2010-01-01", "2015-01-12")],  # Corio (racheté en 2015)
    "ZIGGO.AS": [("2013-09-23", "2014-12-22")],  # Ziggo (racheté en 2014)
    "AF.PA": [("2010-01-01", "2014-03-24")],  # Air France-KLM
    "PNL.AS": [("2010-01-01", "2014-03-24")],  # PostNL (TNT avant la scission de TNT Express en mai 2011)
    "IM.AS": [("2013-03-18", "2014-03-24")],  # Imtech (faillite en 2015)
    "DEMB.AS": [("2012-09-24", "2013-09-23")],  # D.E Master Blenders 1753 (racheté en 2013)
    "APAM.AS": [("2011-01-31", "2013-06-24")],  # Aperam
    "TOM2.AS": [("2010-01-01", "2012-09-24")],  # TomTom
    "WHA.AS": [("2010-01-01", "2011-06-20")],  # Wereldhave
    "BAMNB.AS": [("2010-01-01", "2011-03-21")],  # BAM
}

# Date avant laquelle les cours Yahoo d'un ticker ne sont pas ceux de la bonne société
debut_cours = {
    "STLAP.PA": "2021-01-18",   # avant la fusion, ce sont les cours de Fiat Chrysler
    "LIN.DE": "2018-10-29",     # avant la fusion, ce sont les cours de Praxair et non de Linde AG
    "SHELL.AS": "2005-07-20",   # avant la fusion de Royal Dutch et Shell, sauts de 20 à 50 %
    "CS.PA": "2008-01-01",      # avant 2008, les cours sont arrondis à l'euro
    "AAVE-USD": "2020-10-04",   # premiers cours faux (0,5 dollar au lieu de 53)
    "AVAX-USD": "2020-09-22",   # avant le lancement, deux cours isolés
    "FIL-USD": "2020-10-17",    # avant le lancement, cours de contrats à terme
    "OP-USD": "2022-10-07",     # avant, ce sont les cours d'une autre crypto
}

# Corrections des cours Yahoo : {ticker: [(date, facteur), ...]}
# les cours antérieurs à la date sont multipliés par le facteur
correction_cours = {
    # regroupement de 100 actions en 77 avec un versement de 9,18 euros par action : Yahoo ne
    # tient compte que du regroupement, ce qui crée une fausse chute de 21 %
    "ASML.AS": [("2012-11-26", 0.77)],
    "DB1.DE": [("2007-06-11", 0.5)],    # Deutsche Börse : division par 2 oubliée par Yahoo
}

# Corrections des dividendes Yahoo : {ticker: [(date, facteur), ...]}
# Après une scission, Yahoo réduit les cours antérieurs, mais pas les dividendes, qui deviennent
# trop gros par rapport au cours. Les dividendes antérieurs à la date sont multipliés par le
# facteur, qui est le rapport entre le cours Yahoo et le cours réellement coté à l'époque
correction_dividendes = {
    "ATO.PA": [("2019-05-07", 0.761)],    # Atos : distribution d'actions Worldline
    "CEC.DE": [("2017-07-13", 0.319)],    # Ceconomy : le nouveau Metro
    "CON.DE": [("2021-09-16", 0.894), ("2025-09-18", 0.760)],   # Continental : Vitesco, puis Aumovio
    "EOAN.DE": [("2016-09-12", 0.906)],   # E.ON : Uniper
    "MBG.DE": [("2021-12-10", 0.832)],    # Mercedes-Benz : Daimler Truck
    "PNL.AS": [("2011-05-26", 0.451)],    # PostNL : TNT Express
    "SIE.DE": [("2020-09-28", 0.901)],    # Siemens : Siemens Energy
    "SOLB.BR": [("2023-12-11", 0.199)],   # Solvay : Syensqo
    "SW.PA": [("2024-02-01", 0.728)],     # Sodexo : Pluxee
    "TKA.DE": [("2025-10-20", 0.750)],    # ThyssenKrupp : TKMS
    "VIV.PA": [("2021-09-21", 0.401)],    # Vivendi : Universal Music
}

# Dividendes Yahoo faux : {ticker: {date: taux exact, en proportion du cours de la veille}}
dividendes_exacts = {
    "AC.PA": {"2004-01-22": 0.0, "2007-06-25": 0.0, "2008-06-23": 0.0},
    "CAP.PA": {"2008-05-06": 0.0},
    "CS.PA": {"2008-05-12": 0.0},
    "GLE.PA": {"2000-04-25": 0.028},    # montant antérieur à la division par 4 de l'action
    "HEIA.AS": {"2005-07-06": 0.0},
    "KPN.AS": {"2004-04-01": 0.0, "2007-04-03": 0.0},
    "VOW3.DE": {"2004-02-18": 0.0, "2005-02-16": 0.0, "2006-02-15": 0.0},
}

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

# Dates d'entrée (incluse) et de sortie (exclue) du DAX depuis 2010, comme cac40_dates
# L'indice compte 30 titres, puis 40 depuis le 20 septembre 2021
# Sources : https://en.wikipedia.org/wiki/DAX (consulté en décembre 2026), complété par la presse
# allemande pour août 2020, septembre 2025 et juin 2026
# Les titres présents un seul jour après une scission (Vitesco, Daimler Truck en 2021) sont omis
dax_dates = {
    "ADS.DE": [("2010-01-01", None)],  # adidas
    "AIR.DE": [("2021-09-20", None)],  # Airbus
    "ALV.DE": [("2010-01-01", None)],  # Allianz
    "BAS.DE": [("2010-01-01", None)],  # BASF
    "BAYN.DE": [("2010-01-01", None)],  # Bayer
    "BEI.DE": [("2010-01-01", "2021-03-22"), ("2021-10-29", "2022-03-21"), ("2022-06-20", None)],  # Beiersdorf
    "BMW.DE": [("2010-01-01", None)],  # BMW
    "BNR.DE": [("2021-09-20", None)],  # Brenntag
    "CBK.DE": [("2010-01-01", "2018-09-24"), ("2023-02-27", None)],  # Commerzbank
    "CON.DE": [("2012-09-24", None)],  # Continental
    "DTG.DE": [("2022-03-21", None)],  # Daimler Truck
    "DBK.DE": [("2010-01-01", None)],  # Deutsche Bank
    "DB1.DE": [("2010-01-01", None)],  # Deutsche Börse
    "DHL.DE": [("2010-01-01", None)],  # DHL Group (Deutsche Post)
    "DTE.DE": [("2010-01-01", None)],  # Deutsche Telekom
    "EOAN.DE": [("2010-01-01", None)],  # E.ON
    "FRE.DE": [("2010-01-01", None)],  # Fresenius
    "FME.DE": [("2010-01-01", "2023-03-20"), ("2024-12-27", None)],  # Fresenius Medical Care
    "G1A.DE": [("2025-09-22", None)],  # GEA Group
    "HNR1.DE": [("2022-03-21", None)],  # Hannover Rück
    "HEI.DE": [("2010-06-21", None)],  # Heidelberg Materials
    "HEN3.DE": [("2010-01-01", None)],  # Henkel
    "HOT.DE": [("2026-06-22", None)],  # Hochtief
    "IFX.DE": [("2010-01-01", None)],  # Infineon
    "MBG.DE": [("2010-01-01", None)],  # Mercedes-Benz Group
    "MRK.DE": [("2010-01-01", None)],  # Merck
    "MTX.DE": [("2019-09-23", None)],  # MTU Aero Engines
    "MUV2.DE": [("2010-01-01", None)],  # Munich Re
    "QIA.DE": [("2021-09-20", None)],  # Qiagen
    "RHM.DE": [("2023-03-20", None)],  # Rheinmetall
    "RWE.DE": [("2010-01-01", None)],  # RWE
    "SAP.DE": [("2010-01-01", None)],  # SAP
    "G24.DE": [("2025-09-22", None)],  # Scout24
    "SIE.DE": [("2010-01-01", None)],  # Siemens
    "ENR.DE": [("2021-03-22", "2022-03-21"), ("2022-09-19", None)],  # Siemens Energy
    "SHL.DE": [("2021-09-20", None)],  # Siemens Healthineers
    "SY1.DE": [("2021-09-20", None)],  # Symrise
    "VOW3.DE": [("2010-01-01", None)],  # Volkswagen
    "VNA.DE": [("2015-09-21", None)],  # Vonovia
    "ZAL.DE": [("2021-09-20", None)],  # Zalando
    "PAH3.DE": [("2021-09-20", "2026-06-22")],  # Porsche SE (holding)
    "P911.DE": [("2022-12-19", "2025-09-22")],  # Porsche AG (constructeur)
    "SRT3.DE": [("2021-09-20", "2025-09-22")],  # Sartorius
    "1COV.DE": [("2018-03-19", "2024-12-27")],  # Covestro (racheté par Adnoc)
    "LIN.DE": [("2010-01-01", "2023-02-27")],  # Linde (retiré de la cote à Francfort en 2023)
    "PUM.DE": [("2021-09-20", "2022-12-19")],  # Puma
    "HFG.DE": [("2021-09-20", "2022-09-19")],  # HelloFresh
    "DHER.DE": [("2020-08-24", "2022-06-20")],  # Delivery Hero
    "DWNI.DE": [("2020-06-22", "2021-10-29")],  # Deutsche Wohnen (racheté par Vonovia)
    "WDI.DE": [("2018-09-24", "2020-08-24")],  # Wirecard (faillite en 2020)
    "LHA.DE": [("2010-01-01", "2020-06-22")],  # Lufthansa
    "TKA.DE": [("2010-01-01", "2019-09-23")],  # ThyssenKrupp
    "PSM.DE": [("2016-03-21", "2018-03-19")],  # ProSiebenSat.1
    "SDF.DE": [("2010-01-01", "2016-03-21")],  # K+S
    "LXS.DE": [("2012-09-24", "2015-09-21")],  # Lanxess
    "CEC.DE": [("2010-01-01", "2012-09-24")],  # Metro (devenu Ceconomy en 2017)
    "MAN.DE": [("2010-01-01", "2012-09-24")],  # MAN (retiré de la cote en 2021)
    "SZG.DE": [("2010-01-01", "2010-06-21")],  # Salzgitter
}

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

# Cryptomonnaies de la liste cryptos dont les cours sont utilisables, cotées en dollars tous les jours, week-ends compris
# Absentes volontairement : USDT-USD et USDC-USD, qui valent toujours 1 dollar, ARB-USD, qui
# n'est pas Arbitrum mais une autre crypto, et SHIB-USD, dont les cours sont trop arrondis
cryptos_utilisables = [
    "AAVE-USD",      # Aave
    "ADA-USD",       # Cardano
    "APT21794-USD",  # Aptos
    "ATOM-USD",      # Cosmos
    "AVAX-USD",      # Avalanche
    "BCH-USD",       # Bitcoin Cash
    "BNB-USD",       # BNB
    "BTC-USD",       # Bitcoin
    "DOGE-USD",      # Dogecoin
    "DOT-USD",       # Polkadot
    "ETC-USD",       # Ethereum Classic
    "ETH-USD",       # Ethereum
    "FIL-USD",       # Filecoin
    "ICP-USD",       # Internet Computer
    "INJ-USD",       # Injective
    "LINK-USD",      # Chainlink
    "LTC-USD",       # Litecoin
    "NEAR-USD",      # Near
    "OP-USD",        # Optimism
    "SOL-USD",       # Solana
    "SUI20947-USD",  # Sui
    "TRX-USD",       # Tron
    "UNI7083-USD",   # Uniswap
    "XLM-USD",       # Stellar
    "XRP-USD",       # XRP
]

# Pour l'argument composition de trade_portefeuille : chaque crypto est membre dès son premier
# cours, et « Acheter et conserver » est alors réparti à parts égales entre les cryptos cotées
# Attention : cette liste ne contient que des cryptos qui existent encore, ce qui embellit le passé
cryptos_dates = {ticker: [("2010-01-01", None)] for ticker in cryptos_utilisables}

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
    # pour une seule ligne, l'index a une fréquence qui rend le fichier illisible par pandas
    data.index.freq = None
    os.makedirs("cours", exist_ok=True)
    data.to_pickle("cours/"+ticker+".pkl")
    
def enregistrer_liste(lt, debut, fin):
    for ticker in lt:
        print(ticker)
        enregistrer_ticker(ticker, debut, fin)
        
def repertoire_intraday(intervalle="1m"):
    # Un répertoire par intervalle, pour ne pas mélanger des cours d'intervalles différents
    if intervalle == "1m":
        return "cours_intraday/"
    return "cours_intraday_"+intervalle+"/"

def enregistrer_ticker_intraday(ticker, debut, fin, intervalle="1m"):
    # Complète les cours déjà enregistrés, fin est exclue
    # Intervalles de Yahoo : 1m, 2m, 5m, 15m, 30m, 1h...
    data = yf.download(ticker,
        start=debut,
        end=fin,
        interval=intervalle,
        auto_adjust=False,
        progress=False
    )
    if data.empty:
        print(f"{ticker}: aucun cours téléchargé, rien n'est enregistré")
        return
    repertoire = repertoire_intraday(intervalle)
    os.makedirs(repertoire, exist_ok=True)
    fichier = repertoire+ticker+".pkl"
    if os.path.exists(fichier):
        data = pd.concat([pd.read_pickle(fichier), data])
        # si une date est dans les deux, garder le nouveau cours : l'ancien pouvait être provisoire
        data = data[~data.index.duplicated(keep="last")].sort_index()
    # pour une seule ligne, l'index a une fréquence qui rend le fichier illisible par pandas
    data.index.freq = None
    # écrire à côté puis remplacer, pour ne pas perdre les anciens cours en cas d'interruption
    data.to_pickle(fichier+".tmp")
    os.replace(fichier+".tmp", fichier)
    
def enregistrer_liste_intraday(lt, debut, fin, intervalle="1m"):
    for ticker in lt:
        print(ticker)
        enregistrer_ticker_intraday(ticker, debut, fin, intervalle)

def enregistrer_cac40_2023_2026():
    enregistrer_liste(cac40, "2022-12-28", "2026-12-28")        
    
prefixe_cours = "cours/"  # cours historiques
# prefixe_cours = "cours_intraday/" # cours intraday
# prefixe_cours = repertoire_intraday("1h") # cours intraday heure par heure
        
k0 = 1000.0 

bfees = 5.0
bfees_rate = 0.001
sfees = 5.0
sfees_rate = 0.001

# Si vrai, les dividendes bruts (sans impôt) sont comptés : ils sont versés dans les liquidités
# de la stratégie, et réinvestis sans frais dans « Acheter et conserver »
dividendes = True

# Si vrai, on peut acheter des fractions d'actions (au millionième), avec un minimum de 1 euro
# par achat. Si faux, seulement des actions entières
fractions = False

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
    periode_vol: int = None # si donnée, le signal est divisé par la volatilité du titre sur
                            # cette période : les seuils sont alors en nombre de volatilités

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
          
def nom_vol(periode_vol):
    return "" if periode_vol is None else f" / volatilité {periode_vol}"

def mme(p, buy_threshold=0.01, sell_threshold=-0.04, init_rows=5, periode_vol=None):
    # Moyenne mobile exponentielle sur p jours
    # Avec periode_vol, prendre des seuils plus grands, par exemple 0.64 et -5.1
    return Indicateur(f"MME {p}" + nom_vol(periode_vol), mt_mme(p), buy_threshold, sell_threshold, init_rows,
                      proches_cours=(1,), noms=("Signal", f"MME {p}"), periode_vol=periode_vol)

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

def macd(p_court=12, p_long=26, p_signal=9, buy_threshold=0.0, sell_threshold=0.0, init_rows=26, periode_vol=None):
    # Croisement du MACD (calculé sur le log des cours) et de sa ligne de signal
    return Indicateur(f"MACD {p_court} {p_long} {p_signal}" + nom_vol(periode_vol), mt_macd(p_court, p_long, p_signal),
                      buy_threshold, sell_threshold, init_rows, proches_cours=(1, 2),
                      noms=("Signal", f"MME {p_court}", f"MME {p_long}", "Ligne de signal"),
                      periode_vol=periode_vol)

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

def taux_dividendes(ticker, data):
    # Dividende de chaque ligne valide de data, en proportion du cours de clôture précédent,
    # à la date de détachement (0 les autres jours). Yahoo ne l'enregistre pas directement :
    # on le déduit de « Adj Close », qui est le cours diminué des dividendes suivants
    valides = [ohlc_valide(ohlc) for ohlc in data[["Open", "High", "Low", "Close"]].to_numpy()]
    data = data[valides]
    if not dividendes or "Adj Close" not in data.columns:
        return pd.Series(0.0, index=data.index)
    rapport = (data["Adj Close"] / data["Close"]).ffill()
    taux = (1.0 - rapport.shift() / rapport).fillna(0.0)
    taux[taux < 1e-4] = 0.0     # erreurs d'arrondi
    for date, facteur in correction_dividendes.get(ticker, []):
        taux[taux.index < pd.Timestamp(date)] *= facteur
    for date, exact in dividendes_exacts.get(ticker, {}).items():
        taux[taux.index == pd.Timestamp(date)] = exact
    return taux

def volatilite(close, periode):
    # Écart-type quotidien des variations du log du cours, par moyenne mobile exponentielle
    # Non définie (NaN) tant qu'il y a moins de 20 variations, donc pas d'ordre au début
    variations = np.log(close).diff()
    vol = np.sqrt((variations ** 2).ewm(span=periode, adjust=False, min_periods=min(20, periode)).mean())
    return vol.where(vol > 0)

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
    resultats = pd.DataFrame(lignes, index=cours.index, columns=colonnes)
    if indicateur.periode_vol is not None:
        # après la boucle, pour ne pas changer la récurrence des indicateurs
        resultats["Indicateur1"] = resultats["Indicateur1"] / volatilite(cours["Close"], indicateur.periode_vol)
    return cours, resultats

def nombre_actions(budget, cours):
    # Nombre maximum d'actions qu'on peut acheter avec ce budget, frais compris
    # (nul ou négatif si le budget est insuffisant)
    n = (budget - bfees) / (cours * (1 + bfees_rate))
    if not fractions:
        return int(n)
    if n * cours < 1.0:
        return 0
    return np.floor(n * 1e6) / 1e6

def trade(indicateur, data, taux=None):
    # data doit contenir au moins une ligne avec 4 cours valides
    # taux : résultat de taux_dividendes, ou None pour ne pas compter les dividendes
    cours, resultats = calculer_indicateurs(indicateur, data)
    k = k0
    n = 0
    actions_detenues = []
    valeur_portefeuille = []
    rownum = 0
    if taux is None:
        verses = [0.0] * len(cours)
    else:
        verses = (taux * cours["Close"].shift()).fillna(0.0).tolist()   # en euros par action
    for ohlc, newind, verse in zip(cours.to_numpy().tolist(), resultats.to_numpy(), verses):
        rownum = rownum + 1
        # dividende des actions détenues depuis la veille
        k = k + n * verse
        if display_debug:
            print(ohlc, end="")
            print(newind, end="")
        if rownum > indicateur.init_rows and newind[0] >= indicateur.buy_threshold: 
            # buy            
            if display_debug:
                print("*** BUY ***", end="")
            b = nombre_actions(k, ohlc[3])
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
                   
def acheter_conserver(data, taux=None):
    # Valeur du portefeuille si on achète le maximum d'actions à la clôture de la
    # première ligne valide, avec les mêmes frais que trade, et qu'on ne vend jamais
    # data doit contenir au moins une ligne avec 4 cours valides
    # Si taux est donné (voir taux_dividendes), les dividendes sont réinvestis sans frais
    valides = [ohlc_valide(ohlc) for ohlc in data[["Open", "High", "Low", "Close"]].to_numpy()]
    close = data["Close"][valides]
    n = max(0, nombre_actions(k0, close.iloc[0]))
    k = k0
    if n > 0:
        k = k0 - bfees - n * close.iloc[0] * (1 + bfees_rate)
    if taux is not None:
        n = n * reinvestissement(taux)
    return k + n * close

def reinvestissement(taux):
    # Nombre d'actions obtenu à partir d'une action au départ en réinvestissant les dividendes
    # le premier jour n'a pas de dividende, puisque l'achat se fait à la clôture de ce jour
    return (1.0 / (1.0 - taux)).cumprod()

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
    fichier = prefixe_cours+ticker+".pkl"
    if not os.path.exists(fichier):
        return None
    try:
        all_data = pd.read_pickle(fichier)
    except AssertionError:
        # fichier d'une seule ligne enregistré avec une fréquence (voir enregistrer_ticker)
        print(f"{ticker}: fichier de cours illisible, titre ignoré")
        return None
    if all_data.empty:
        return None
    if all_data.index.tz is not None:
        # cours intraday : garder l'heure UTC sans le fuseau, pour comparer avec des dates simples
        all_data.index = all_data.index.tz_convert("UTC").tz_localize(None)
    data = all_data.loc[debut:fin]
    if ticker in debut_cours:
        data = data.loc[debut_cours[ticker]:]
    # Aplatir les colonnes si elles sont sur deux niveaux
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.droplevel(1)
    if ticker in correction_cours:
        data = data.copy()
        colonnes = [c for c in ["Open", "High", "Low", "Close", "Adj Close"] if c in data.columns]
        for date, facteur in correction_cours[ticker]:
            data.loc[data.index < pd.Timestamp(date), colonnes] *= facteur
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
    taux = taux_dividendes(ticker, data)
    resultats, total = trade(indicateur, data, taux)
    resultats["Acheter et conserver"] = acheter_conserver(data, taux)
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

def membres_indice(close, composition):
    # composition : {ticker: [(entrée, sortie), ...]}, la sortie vaut None si le titre est
    # toujours dans l'indice. Le titre est membre de la date d'entrée incluse à la date de
    # sortie exclue. Renvoie un tableau de booléens, une ligne par date, une colonne par ticker
    membres = pd.DataFrame(False, index=close.index, columns=close.columns)
    for ticker in close.columns:
        for entree, sortie in composition.get(ticker, []):
            dedans = close.index >= pd.Timestamp(entree)
            if sortie is not None:
                dedans = dedans & (close.index < pd.Timestamp(sortie))
            membres.loc[dedans, ticker] = True
        # après son dernier cours, un titre qui n'est plus coté n'est plus membre
        dernier_cours = close[ticker].last_valid_index()
        if dernier_cours < close.index[-1] - pd.Timedelta(days=10):
            membres.loc[close.index >= dernier_cours, ticker] = False
    return membres

def conserver_indice(close, membres, taux=None):
    # Valeur d'un portefeuille réparti à parts égales entre les membres de l'indice,
    # rééquilibré seulement quand la liste des membres cotés change
    # Comme pour l'achat d'un fonds indiciel, les frais fixes ne sont payés qu'une fois, au
    # départ. Les frais proportionnels sont payés sur tous les échanges
    # Si taux est donné (taux de dividende par date et par ticker), les dividendes sont
    # réinvestis sans frais dans le même titre
    dernier = close.ffill()
    cotes = membres & dernier.notna()
    total = k0
    parts = pd.Series(0.0, index=close.columns)     # nombre d'actions, fractions permises
    k = k0
    precedents = None
    valeurs = []
    for date in close.index:
        cours = dernier.loc[date].fillna(0.0)
        if taux is not None:
            parts = parts / (1.0 - taux.loc[date])
        total = k + (parts * cours).sum()
        actuels = cotes.loc[date]
        if actuels.any() and (precedents is None or not actuels.equals(precedents)):
            cible = actuels * total / actuels.sum()
            echanges = cible - parts * cours
            frais = echanges.clip(lower=0).sum() * bfees_rate - echanges.clip(upper=0).sum() * sfees_rate
            if precedents is None:
                frais = frais + bfees
            total = total - frais
            cible = actuels * total / actuels.sum()
            parts = (cible / cours.where(cours > 0)).fillna(0.0)
            k = 0.0
            precedents = actuels
        valeurs.append(total)
    return pd.Series(valeurs, index=close.index)

def simuler_portefeuille(indicateur, lt, debut, fin, max_positions=10, filtre_marche=None, composition=None):
    # Un seul capital k0 pour tous les tickers de lt, avec au plus max_positions titres
    # détenus en même temps. Chaque jour, on vend d'abord, puis on achète les titres au
    # signal le plus fort, chacun pour 1/max_positions de la valeur du portefeuille.
    # Si filtre_marche est donné (par exemple 200), on n'achète que les jours où le
    # marché est au-dessus de sa MME sur filtre_marche jours. Les ventes ne changent pas.
    # Si composition est donnée (voir membres_indice), on n'achète un titre que s'il est
    # dans l'indice ce jour-là, et on le vend quand il en sort. La colonne « Acheter et
    # conserver » suit alors les mêmes entrées et sorties.
    # Renvoie les résultats jour par jour et la liste des ordres, ou None sans cours
    close = {}
    signal = {}
    conserver = {}
    taux = {}
    for ticker in lt:
        data = lire_cours(ticker, debut, fin)
        if data is None:
            print(f"{ticker} (aucun cours, ignoré)")
            continue
        cours, indicateurs = calculer_indicateurs(indicateur, data)
        close[ticker] = cours["Close"]
        # pas d'ordre pendant les init_rows premières lignes de chaque ticker
        signal[ticker] = indicateurs["Indicateur1"].iloc[indicateur.init_rows:]
        taux[ticker] = taux_dividendes(ticker, data)
        conserver[ticker] = acheter_conserver(data, taux[ticker])
    if len(close) == 0:
        return None
    close = pd.DataFrame(close).sort_index()
    signal = pd.DataFrame(signal).reindex(index=close.index, columns=close.columns)
    # un titre sans cours un jour donné est évalué à son dernier cours connu
    dernier = close.ffill()
    taux = pd.DataFrame(taux).reindex(index=close.index, columns=close.columns).fillna(0.0)
    verses = (taux * dernier.shift()).fillna(0.0)       # dividendes en euros par action
    if filtre_marche is None:
        achat_permis = pd.Series(True, index=close.index)
    else:
        achat_permis = marche_en_hausse(dernier, filtre_marche)
    if composition is None:
        membres = pd.DataFrame(True, index=close.index, columns=close.columns)
    else:
        membres = membres_indice(close, composition)

    k = k0
    n = {}          # nombre d'actions de chaque titre détenu
    ordres = []
    lignes = []
    for date in close.index:
        cours = dernier.loc[date]
        # dividendes des actions détenues depuis la veille
        k = k + sum(n[t] * verses.at[date, t] for t in n)
        # un titre sans cours ce jour-là n'a pas de signal et n'est donc pas échangé
        sig = signal.loc[date].dropna()
        membre = membres.loc[date]
        # ventes : signal sous le seuil, ou titre sorti de l'indice
        for ticker in [t for t in n if t in sig.index and (sig[t] <= indicateur.sell_threshold or not membre[t])]:
            k = k - sfees + n[ticker] * cours[ticker] * (1 - sfees_rate)
            ordres.append((date, "vente", ticker, n.pop(ticker), cours[ticker]))
        # achats, du signal le plus fort au plus faible
        total = k + sum(n[t] * cours[t] for t in n)
        achats = sig[(sig >= indicateur.buy_threshold) & membre[sig.index]].sort_values(ascending=False, kind="stable")
        for ticker in achats.index:
            if not achat_permis[date] or len(n) >= max_positions:
                break
            if ticker in n:
                continue
            budget = min(k, total / max_positions)
            b = nombre_actions(budget, cours[ticker])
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
    if composition is None:
        resultats["Acheter et conserver"] = valeur_moyenne(conserver)
    else:
        resultats["Acheter et conserver"] = conserver_indice(close, membres, taux)
    ordres = pd.DataFrame(ordres, columns=["Date", "Ordre", "Ticker", "Actions", "Cours"])
    return resultats, ordres

def trade_portefeuille(indicateur, lt, debut, fin, max_positions=10, filtre_marche=None, composition=None):
    # Simule un capital commun, affiche le bilan et renvoie les résultats et les ordres
    simulation = simuler_portefeuille(indicateur, lt, debut, fin, max_positions, filtre_marche, composition)
    if simulation is None:
        print("aucun ticker avec des cours")
        return None
    resultats, ordres = simulation
    vs = resultats["Valeur portefeuille"]
    vc = resultats["Acheter et conserver"]
    investi = (1 - resultats["Liquidités"] / vs).mean()
    description = f"{max_positions} positions maximum"
    if fractions:
        description += ", fractions d'actions"
    if filtre_marche is not None:
        description += f", filtre de marché MME {filtre_marche}"
    if composition is not None:
        description += ", composition datée"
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
# trade_portefeuille(mme(20), list(cac40_dates), "2010-01-01", "2026-12-31", max_positions=20, composition=cac40_dates)
   
