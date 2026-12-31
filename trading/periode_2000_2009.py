# Compositions des indices et corrections des cours pour tester la période 2000-2009
# À utiliser dans le dossier trading, avec les cours enregistrés dans avant2010/cours :
#   import periode_2000_2009 as p
#   p.preparer()
#   p.t.trade_portefeuille(p.t.mme(20, 0.64, -5.1, periode_vol=60), list(p.cac40_dates),
#                          "2000-01-01", "2009-12-31", max_positions=20, composition=p.cac40_dates)
# Même forme que cac40_dates dans trading.py. "2000-01-01" signifie déjà membre à cette date, et
# None toujours membre fin 2009. Les noms sans suffixe (.PA, .AS, .DE...) sont des sociétés
# disparues, sans cours : elles servent à vérifier que chaque liste est complète
import os
import trading as t

D = "2000-01-01"

# Source : https://fr.wikipedia.org/wiki/CAC_40 (consulté en décembre 2026)
cac40_dates = {
    **{ticker: [(D, None)] for ticker in [
        "AC.PA", "AI.PA", "CS.PA", "BNP.PA", "EN.PA", "CAP.PA", "CA.PA", "BN.PA", "KER.PA", "OR.PA",
        "MC.PA", "ML.PA", "ORA.PA", "RNO.PA", "SGO.PA", "SAN.PA", "SU.PA", "GLE.PA", "STMPA.PA",
        "TTE.PA", "VIV.PA", "LG.PA", "ALU.PA", "UG.PA", "DEXB.BR", "MMB.PA"]},
    "AIR.PA": [("2000-07-10", None)],       # EADS
    "ACA.PA": [("2002-08-06", None)],
    "ENGI.PA": [("2005-09-01", None)],      # Gaz de France, puis GDF Suez
    "EL.PA": [("2005-01-03", None)],
    "RI.PA": [("2003-07-11", None)],
    "VIE.PA": [("2001-08-08", None)],
    "DG.PA": [("2002-04-03", None)],
    "MT.AS": [("2006-09-18", None)],        # Mittal Steel, puis ArcelorMittal
    "URW.PA": [("2007-06-18", None)],
    "VK.PA": [("2006-12-18", None)],
    "ALO.PA": [(D, "2002-04-03"), ("2006-07-28", None)],
    "EDF.PA": [("2005-12-19", None)],
    "SEV.PA": [("2008-09-22", None)],
    "FTI.PA": [("2009-09-21", None)],
    "AF.PA": [("2007-06-18", "2009-09-21")],
    "PUB.PA": [("2004-10-01", "2006-12-18")],
    "HO.PA": [(D, "2006-07-28")],
    "TFI.PA": [("2000-05-10", "2005-12-19")],
    "CO.PA": [(D, "2005-09-01")],
    "SW.PA": [(D, "2005-01-03")],
    "DSY.PA": [("2000-12-21", "2002-08-06")],
    "FR.PA": [(D, "2001-08-08")],
    "VANTI.PA": [("2000-08-23", "2007-06-18")],     # Thomson
    "Suez": [(D, "2008-07-22")],
    "AGF": [(D, "2007-06-18")],
    "Arcelor": [("2003-11-21", "2006-09-18")],
    "Aventis": [(D, "2004-10-01")],
    "Orange SA": [("2001-05-04", "2003-11-21")],    # filiale de France Télécom
    "Crédit lyonnais": [(D, "2003-07-11")],
    "Equant": [(D, "2001-05-04")],
    "Canal+": [(D, "2000-12-21")],
    "CCF": [(D, "2000-08-23")],
    "Aerospatiale-Matra": [(D, "2000-07-10")],
    "Legrand": [(D, "2000-05-10")],                 # première cotation, avant 2003
}

# Source : document d'Euronext « The composition of the Amsterdam Exchanges-index (AEX) from 1983 »
aex_dates = {
    **{ticker: [(D, None)] for ticker in [
        "AGN.AS", "AD.AS", "AKZA.AS", "ASML.AS", "DSM.AS", "REN.AS", "HEIA.AS", "INGA.AS", "KPN.AS",
        "PHIA.AS", "SHELL.AS", "PNL.AS", "UNA.AS", "WKL.AS"]},
    "AGS.BR": [(D, "2009-03-03")],          # Fortis (coté à Bruxelles et Amsterdam), devenu Ageas
    "SBMO.AS": [("2003-03-04", None)],      # IHC Caland, puis SBM Offshore
    "TOM2.AS": [("2006-03-02", None)],
    "MT.AS": [("2007-03-02", None)],
    "RAND.AS": [("2007-03-02", None)],
    "URW.PA": [("2007-06-22", None)],
    "CORA.AS": [("2008-03-04", None)],
    "FUR.AS": [("2008-09-02", None)],
    "BAMNB.AS": [("2008-09-02", None)],
    "WHA.AS": [("2008-09-02", None)],
    "AF.PA": [("2009-03-03", None)],
    "BOKA.AS": [("2009-03-03", None)],
    "ABN AMRO": [(D, "2007-10-11")],
    "Baan": [(D, "2000-08-04")],
    "Buhrmann": [(D, "2000-02-21"), ("2001-03-02", "2008-07-04")],      # puis Corporate Express
    "Corus": [(D, "2001-03-02")],
    "KLM": [(D, "2000-02-21")],
    "Océ": [(D, "2000-02-21")],
    "Hagemeyer": [(D, "2008-03-10")],
    "Numico": [(D, "2007-11-02")],
    "Vendex KBB": [(D, "2001-03-02")],
    "VNU": [(D, "2006-05-23")],
    "Getronics": [("2000-02-21", "2007-03-02")],
    "UPC": [("2000-02-21", "2002-02-14")],
    "Gucci": [("2000-02-21", "2004-05-03")],
    "KPNQwest": [("2001-03-02", "2002-06-06")],
    "Versatel": [("2001-03-02", "2002-03-04"), ("2004-03-02", "2005-10-11")],
    "CMG": [("2002-03-04", "2004-03-02")],          # puis LogicaCMG
    "Van der Moolen": [("2002-03-04", "2005-03-02")],
    "P&O Nedlloyd": [("2005-03-02", "2005-08-10")],
    "Vedior": [("2005-03-02", "2008-05-14")],
    "Rodamco Europe": [("2006-03-02", "2007-06-22")],
    "Tele Atlas": [("2008-03-04", "2008-06-06")],
    "USG People": [("2008-09-02", "2009-03-03")],
}

# Source : https://en.wikipedia.org/wiki/DAX (consulté en décembre 2026)
# L'indice suivait l'action ordinaire de Volkswagen, remplacée ici par l'action préférentielle
dax_dates = {
    **{ticker: [(D, None)] for ticker in [
        "ADS.DE", "ALV.DE", "BAS.DE", "BAYN.DE", "BMW.DE", "CBK.DE", "MBG.DE", "DBK.DE", "DTE.DE",
        "EOAN.DE", "FME.DE", "HEN3.DE", "LHA.DE", "LIN.DE", "MAN.DE", "CEC.DE", "MUV2.DE", "RWE.DE",
        "SAP.DE", "SIE.DE", "TKA.DE", "VOW3.DE"]},
    "IFX.DE": [("2000-06-19", "2009-03-23"), ("2009-09-21", None)],
    "DHL.DE": [("2001-03-19", None)],
    "DB1.DE": [("2002-12-23", None)],
    "MRK.DE": [("2007-06-18", None)],
    "SDF.DE": [("2008-09-22", None)],
    "BEI.DE": [("2008-12-22", None)],
    "SZG.DE": [("2008-12-22", None)],
    "FRE.DE": [("2009-03-23", None)],
    "HNR1.DE": [("2009-03-23", "2009-09-21")],
    "CON.DE": [("2003-09-22", "2008-12-22")],
    "MLP.DE": [("2001-07-23", "2003-09-22")],
    "TUI1.DE": [(D, "2008-09-22")],
    "Viag": [(D, "2000-06-19")],
    "Mannesmann": [(D, "2000-02-14")],
    "Epcos": [("2000-02-14", "2002-12-23")],
    "Degussa": [(D, "2002-09-23")],
    "KarstadtQuelle": [(D, "2001-03-19")],
    "Dresdner Bank": [(D, "2001-07-23")],
    "Altana": [("2002-09-23", "2007-06-18")],
    "HypoVereinsbank": [(D, "2005-12-19")],
    "Schering": [(D, "2006-09-18")],
    "Hypo Real Estate": [("2005-12-19", "2008-12-22")],
    "Postbank": [("2006-09-18", "2009-03-23")],
}

def supprimer_doublons(ticker):
    # Avant 2010, Yahoo compte souvent deux fois le même dividende, à quelques jours d'intervalle.
    # Parmi des dividendes séparés de moins de 60 jours, on ne garde que le plus gros
    data = t.lire_cours(ticker, D, "2009-12-31")
    if data is None:
        return
    taux = t.taux_dividendes(ticker, data)
    taux = taux[taux > 0]
    groupes = (taux.index.to_series().diff().dt.days >= 60).cumsum()
    for _, groupe in taux.groupby(groupes):
        for date in groupe.index.drop(groupe.idxmax()):
            t.dividendes_exacts.setdefault(ticker, {})[str(date.date())] = 0.0

def preparer():
    # Utiliser les cours d'avant 2010 (à appeler une seule fois, dans le dossier trading)
    os.chdir("avant2010")
    for ticker in sorted({*cac40_dates, *aex_dates, *dax_dates}):
        supprimer_doublons(ticker)
