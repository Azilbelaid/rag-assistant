"""
Étape 3 : corriger les erreurs de traduction repérées à la relecture.

Les corrections sont dans config.yaml : pas besoin de relancer la
traduction, qui est longue. Le script peut être relancé sans risque.

À lancer depuis le dossier du projet, après 02_traduire.py :
    python code/03_corriger.py
"""

import re

import pandas as pd
import yaml


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    fichier = config["traduction"]["fichier_sortie"]
    base = pd.read_csv(fichier, sep=";", encoding="utf-8-sig")

    for faux, juste in config["corrections"]:
        total = 0
        for colonne in ["instruction", "response"]:
            total += int(base[colonne].str.count(re.escape(faux)).sum())
            base[colonne] = base[colonne].str.replace(faux, juste, regex=False)
        print(f"{total:3d} fois : {faux}")

    base.to_csv(fichier, index=False, sep=";", encoding="utf-8-sig")


if __name__ == "__main__":
    main()
