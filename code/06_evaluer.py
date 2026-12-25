"""
Étape 6 : mesurer la recherche sur les questions de evaluation/questions.csv.

Compare la recherche directe dans les réponses (avant) et la recherche par
les exemples de questions (après).

À lancer depuis le dossier du projet, après 04_indexer.py :
    python code/06_evaluer.py
"""

import importlib

import numpy as np
import pandas as pd
import yaml

from vecteurs import vectoriser

chercher = importlib.import_module("05_chercher")


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    recherche = chercher.Recherche(config)
    tests = pd.read_csv("evaluation/questions.csv", sep=";", encoding="utf-8-sig")
    intents = recherche.base["intent"].to_numpy()

    def avant(question):
        vecteur = vectoriser(["query: " + question], recherche.tokeniseur, recherche.modele)[0]
        return intents[np.argsort(recherche.index @ vecteur)[::-1][:3]]

    def apres(question):
        return [intents[i] for i, _ in recherche.chercher(question, 3)]

    for nom, methode in [("avant", avant), ("après", apres)]:
        resultats = [(attendu, list(methode(q))) for attendu, q in zip(tests["intent"], tests["question"])]
        premier = sum(trouves[0] == attendu for attendu, trouves in resultats)
        trois = sum(attendu in trouves for attendu, trouves in resultats)
        print(f"{nom} : {premier}/{len(tests)} en tête, {trois}/{len(tests)} dans les 3")
    # Les erreurs de la dernière méthode.
    for (attendu, trouves), question in zip(resultats, tests["question"]):
        if attendu not in trouves:
            print(f"  raté : {question} (attendu {attendu}, trouvé {trouves[0]})")


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    main()
