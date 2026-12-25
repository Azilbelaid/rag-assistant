"""
Étape 5 : retrouver les réponses types les plus proches d'une question.

On cherche en deux temps :
  1. reconnaître l'intention, en comparant la question aux exemples de questions ;
  2. prendre, pour chacune des meilleures intentions, sa réponse la plus proche.

À lancer depuis le dossier du projet, après 04_indexer.py :
    python code/05_chercher.py "Je veux contester ma facture"
"""

import sys

import numpy as np
import pandas as pd
import yaml

from vecteurs import charger, vectoriser

sys.stdout.reconfigure(encoding="utf-8")

# Le score d'une intention est la moyenne de ses exemples les plus proches.
VOISINS = 3


class Recherche:
    """Charge une fois la base, les index et le modèle."""

    def __init__(self, config: dict, encodeur=None):
        """encodeur : (découpeur, modèle) déjà chargés, pour ne pas les charger deux fois."""
        reglages = config["indexation"]
        self.base = pd.read_csv(config["traduction"]["fichier_sortie"], sep=";", encoding="utf-8-sig")
        exemples = pd.read_csv(reglages["fichier_exemples"], sep=";", encoding="utf-8-sig")
        self.intents_exemples = exemples["intent"].to_numpy()
        self.index = np.load(reglages["fichier_index"])
        self.index_exemples = np.load(reglages["fichier_index_exemples"])
        if len(self.index) != len(self.base) or len(self.index_exemples) != len(exemples):
            sys.exit("L'index ne correspond plus aux données : relancez code/04_indexer.py")
        self.tokeniseur, self.modele = encodeur or charger(reglages["modele"])

    def chercher(self, question: str, combien: int) -> list[tuple[int, float]]:
        """Renvoie [(position dans la base, score de l'intention)], la meilleure en premier."""
        vecteur = vectoriser(["query: " + question], self.tokeniseur, self.modele)[0]
        # Vecteurs de longueur 1 : le produit scalaire est la similarité cosinus.
        proches = self.index_exemples @ vecteur
        scores = {
            intent: float(np.sort(proches[self.intents_exemples == intent])[-VOISINS:].mean())
            for intent in self.base["intent"].unique()
        }
        reponses = self.index @ vecteur
        resultats = []
        for intent in sorted(scores, key=scores.get, reverse=True)[:combien]:
            positions = np.flatnonzero(self.base["intent"] == intent)
            resultats.append((int(positions[reponses[positions].argmax()]), scores[intent]))
        return resultats


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage : python code/05_chercher.py "votre question"')
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    recherche = Recherche(config)
    question = " ".join(sys.argv[1:])
    resultats = recherche.chercher(question, config["indexation"]["nombre_resultats"])
    for rang, (i, score) in enumerate(resultats, 1):
        ligne = recherche.base.iloc[i]
        print(f"\n--- {rang}. {ligne['intent']} (score {score:.3f})")
        print(ligne["response"])


if __name__ == "__main__":
    main()
