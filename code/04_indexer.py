"""
Étape 4 : transformer la base française en vecteurs (l'index).

On indexe aussi les exemples de questions, qui servent à reconnaître la demande.

À lancer depuis le dossier du projet, après 03b_exemples.py :
    python code/04_indexer.py
"""

import numpy as np
import pandas as pd
import yaml

from vecteurs import charger, vectoriser


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    reglages = config["indexation"]
    base = pd.read_csv(config["traduction"]["fichier_sortie"], sep=";", encoding="utf-8-sig")

    textes = ("passage: " + base["instruction"] + "\n" + base["response"]).tolist()
    tokeniseur, modele = charger(reglages["modele"])
    index = vectoriser(textes, tokeniseur, modele)

    # La ligne n de l'index correspond à la ligne n de la base.
    np.save(reglages["fichier_index"], index)
    print(f"{len(index)} vecteurs de {index.shape[1]} nombres dans {reglages['fichier_index']}")

    # Les exemples sont des questions : même préfixe que la question du client.
    exemples = pd.read_csv(reglages["fichier_exemples"], sep=";", encoding="utf-8-sig")
    index = vectoriser(("query: " + exemples["instruction"]).tolist(), tokeniseur, modele)
    np.save(reglages["fichier_index_exemples"], index)
    print(f"{len(index)} exemples de questions dans {reglages['fichier_index_exemples']}")


if __name__ == "__main__":
    main()
