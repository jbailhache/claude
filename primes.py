#!/usr/bin/env python3
"""Affiche les 100 premiers nombres premiers."""


def premiers(n):
    """Renvoie la liste des n premiers nombres premiers."""
    resultat = []
    candidat = 2
    while len(resultat) < n:
        if all(candidat % p for p in resultat if p * p <= candidat):
            resultat.append(candidat)
        candidat += 1
    return resultat


if __name__ == "__main__":
    for p in premiers(100):
        print(p)
