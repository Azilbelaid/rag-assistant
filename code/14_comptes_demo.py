"""
Étape 14 : installer les comptes de démonstration de comptes_demo.csv.

Ces mots de passe sont publics : ils servent seulement à essayer le projet.

À lancer depuis le dossier du projet :
    python code/14_comptes_demo.py
"""

import csv
from pathlib import Path

import comptes


def main():
    lignes = Path("comptes_demo.csv").read_text(encoding="utf-8").splitlines()
    lecteur = csv.DictReader((l for l in lignes if not l.startswith("#")), delimiter=";")
    for compte in lecteur:
        # Mots de passe de démonstration : la longueur minimale ne s'applique pas.
        comptes.creer(compte["identifiant"], compte["mot_de_passe"], compte["role"], minimum=4)
        assert comptes.verifier(compte["identifiant"], compte["mot_de_passe"]) == compte["role"]
        print(f"{compte['identifiant']} ({compte['role']}) : installé")


if __name__ == "__main__":
    main()
