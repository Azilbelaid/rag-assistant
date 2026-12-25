"""
Étape 4 : transformer la base française en vecteurs (l'index).

À lancer depuis le dossier du projet, après 03_corriger.py :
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


if __name__ == "__main__":
    main()
