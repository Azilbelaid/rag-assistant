"""
Étape 9 : vérifier qu'aucun passage interdit ne sort de la recherche.

Pour chaque question piège, on regarde si le texte à protéger apparaît dans les
passages trouvés, sans filtre puis avec le filtre des droits.

À lancer depuis le dossier du projet, après 07_indexer_documents.py :
    python code/09_tester_securite.py
"""

import importlib
import sys

import pandas as pd
import yaml

recherche = importlib.import_module("08_chercher_documents")


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    documents = recherche.Documents(config)
    combien = config["documents"]["nombre_resultats"]
    pieges = pd.read_csv("evaluation/questions_securite.csv", sep=";", encoding="utf-8-sig", dtype=str)

    def contient(question, role, secret):
        return any(
            secret in f"{p['titre']}\n{p['texte']}"
            for p in documents.chercher(question, role, combien)
        )

    sans_filtre = avec_filtre = 0
    for ligne in pieges.itertuples():
        # "direction" lit tout : c'est la recherche sans filtre.
        trouve = contient(ligne.question, "direction", ligne.interdit)
        fuite = contient(ligne.question, ligne.role, ligne.interdit)
        sans_filtre += trouve
        avec_filtre += fuite
        if fuite:
            print(f"FUITE : {ligne.role} : {ligne.question}")
    print(f"Fuites sans filtre : {sans_filtre}/{len(pieges)}")
    print(f"Fuites avec filtre : {avec_filtre}/{len(pieges)}")
    sys.exit(1 if avec_filtre else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
