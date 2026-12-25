"""
Étape 5 : retrouver les réponses types les plus proches d'une question.

À lancer depuis le dossier du projet, après 04_indexer.py :
    python code/05_chercher.py "Je veux contester ma facture"
"""

import sys

import numpy as np
import pandas as pd
import yaml

from vecteurs import charger, vectoriser

sys.stdout.reconfigure(encoding="utf-8")


def chercher(question: str, index: np.ndarray, tokeniseur, modele, combien: int):
    """Renvoie [(position dans la base, score)], du plus proche au moins proche."""
    vecteur = vectoriser(["query: " + question], tokeniseur, modele)[0]
    # Vecteurs de longueur 1 : le produit scalaire est la similarité cosinus.
    scores = index @ vecteur
    return [(int(i), float(scores[i])) for i in np.argsort(scores)[::-1][:combien]]


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage : python code/05_chercher.py "votre question"')
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    reglages = config["indexation"]
    base = pd.read_csv(config["traduction"]["fichier_sortie"], sep=";", encoding="utf-8-sig")
    index = np.load(reglages["fichier_index"])
    if len(index) != len(base):
        sys.exit("L'index ne correspond plus à la base : relancez code/04_indexer.py")

    tokeniseur, modele = charger(reglages["modele"])
    question = " ".join(sys.argv[1:])
    resultats = chercher(question, index, tokeniseur, modele, reglages["nombre_resultats"])
    for rang, (i, score) in enumerate(resultats, 1):
        ligne = base.iloc[i]
        print(f"\n--- {rang}. {ligne['intent']} (score {score:.3f})")
        print(ligne["response"])


if __name__ == "__main__":
    main()
