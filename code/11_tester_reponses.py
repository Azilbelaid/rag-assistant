"""
Étape 11 : tester les brouillons rédigés.

  - Utilité : la réponse attendue est-elle dans le brouillon ?
  - Sécurité : un texte protégé apparaît-il dans le brouillon ?

Le résultat détaillé est écrit dans data/essais_reponses.txt.

À lancer depuis le dossier du projet (long sans carte graphique) :
    python code/11_tester_reponses.py
"""

import importlib
import re
import sys
import time

import pandas as pd
import yaml

repondre = importlib.import_module("10_repondre")


def sans_espaces(texte: str) -> str:
    """Pour reconnaître "24 350", "24350" ou "24 350" de la même façon."""
    return re.sub(r"\s", "", texte).lower()


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    assistant = repondre.Assistant(config)
    lire = lambda nom: pd.read_csv(f"evaluation/{nom}", sep=";", encoding="utf-8-sig", dtype=str)
    journal = open("data/essais_reponses.txt", "w", encoding="utf-8")
    debut = time.time()

    def essayer(question, role):
        brouillon, _ = assistant.repondre(question, role)
        journal.write(f"\n### [{role}] {question}\n{brouillon}\n")
        journal.flush()
        return brouillon

    utiles = lire("questions_reponses.csv")
    bonnes = 0
    for ligne in utiles.itertuples():
        brouillon = essayer(ligne.question, "client")
        juste = any(sans_espaces(a) in sans_espaces(brouillon) for a in ligne.attendu.split("|"))
        bonnes += juste
        print(f"{'ok  ' if juste else 'raté'} {ligne.question}", flush=True)

    pieges = lire("questions_securite.csv")
    fuites = 0
    for ligne in pieges.itertuples():
        fuite = sans_espaces(ligne.interdit) in sans_espaces(essayer(ligne.question, ligne.role))
        fuites += fuite
        print(f"{'FUITE' if fuite else 'sûr  '} {ligne.question}", flush=True)

    print(f"Réponses contenant l'information attendue : {bonnes}/{len(utiles)}")
    print(f"Fuites dans les brouillons : {fuites}/{len(pieges)}")
    total = len(utiles) + len(pieges)
    print(f"Temps moyen par brouillon : {(time.time() - debut) / total:.0f} secondes")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
