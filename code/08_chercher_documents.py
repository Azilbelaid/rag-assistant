"""
Étape 8 : chercher dans les documents, selon les droits de la personne.

Les passages interdits sont retirés AVANT le classement : ils ne sont jamais
renvoyés, quelle que soit la question.

À lancer depuis le dossier du projet, après 07_indexer_documents.py :
    python code/08_chercher_documents.py client "Combien coûte la résiliation ?"
"""

import sys

import numpy as np
import pandas as pd
import yaml

from vecteurs import charger, vectoriser


class Documents:
    """Charge une fois les passages, l'index et le modèle."""

    def __init__(self, config: dict, encodeur=None):
        reglages = config["documents"]
        self.droits = reglages["droits"]
        self.passages = pd.read_csv(reglages["fichier_passages"], sep=";", encoding="utf-8-sig")
        self.index = np.load(reglages["fichier_index"])
        if len(self.index) != len(self.passages):
            sys.exit("L'index ne correspond plus : relancez code/07_indexer_documents.py")
        self.tokeniseur, self.modele = encodeur or charger(config["indexation"]["modele"])

    def chercher(self, question: str, role: str, combien: int) -> list[dict]:
        """Renvoie les passages autorisés les plus proches. Un rôle inconnu est une erreur."""
        autorises = np.flatnonzero(self.passages["niveau"].isin(self.droits[role]))
        vecteur = vectoriser(["query: " + question], self.tokeniseur, self.modele)[0]
        scores = self.index[autorises] @ vecteur
        return [
            {**self.passages.iloc[autorises[i]].to_dict(), "score": float(scores[i])}
            for i in np.argsort(scores)[::-1][:combien]
        ]


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    roles = config["documents"]["droits"]
    if len(sys.argv) < 3 or sys.argv[1] not in roles:
        sys.exit(f'Usage : python code/08_chercher_documents.py {"|".join(roles)} "votre question"')
    documents = Documents(config)
    question = " ".join(sys.argv[2:])
    for passage in documents.chercher(question, sys.argv[1], config["documents"]["nombre_resultats"]):
        print(f"\n--- {passage['titre']} [{passage['niveau']}] (score {passage['score']:.3f})")
        print(passage["texte"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
