"""
Étape 3 bis : préparer en français des exemples de questions pour chaque intention.

On prend des questions propres du jeu de données, et on les traduit avec le
même traducteur et les mêmes corrections que la base.

À lancer depuis le dossier du projet, après 03_corriger.py :
    python code/03b_exemples.py
"""

import importlib
import json
from pathlib import Path

import pandas as pd
import yaml

preparer = importlib.import_module("01_preparer_base")
traduction = importlib.import_module("02_traduire")


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    reglages = config["indexation"]
    donnees = pd.read_csv(config["donnees"]["fichier_brut"], encoding="utf-8-sig")

    abimee = donnees["tags"].apply(lambda t: bool(set(t) & preparer.TAGS_ABIMES))
    propres = donnees[~abimee].drop_duplicates(subset="instruction")
    morceaux = [
        # random_state fixe : le même tirage à chaque lancement.
        groupe.sample(min(len(groupe), reglages["exemples_par_intention"]), random_state=0)
        for _, groupe in propres.groupby("intent")
    ]
    exemples = pd.concat(morceaux, ignore_index=True)[["intent", "instruction"]]
    exemples["instruction"] = exemples["instruction"].apply(preparer.remplir, champs=config["champs"])

    phrases = []
    for texte in exemples["instruction"]:
        for ligne in texte.split("\n"):
            phrases += traduction.decouper(ligne)[1]
    phrases = list(dict.fromkeys(phrases))

    # La traduction est longue : on sauvegarde par paquets, et un nouveau
    # lancement reprend là où le précédent s'est arrêté.
    sauvegarde = Path(reglages["fichier_exemples"]).with_name("traductions_en_cours.json")
    traductions = json.loads(sauvegarde.read_text(encoding="utf-8")) if sauvegarde.exists() else {}
    restantes = [p for p in phrases if p not in traductions]
    print(f"{len(phrases) - len(restantes)} phrases déjà traduites, {len(restantes)} à faire")
    for i in range(0, len(restantes), 64):
        traductions.update(
            traduction.traduire(
                restantes[i : i + 64],
                config["traduction"]["modele"],
                config["traduction"]["taille_lot"],
            )
        )
        sauvegarde.write_text(json.dumps(traductions, ensure_ascii=False), encoding="utf-8")
        print(f"Total sauvegardé : {len(traductions)}/{len(phrases)}")
    exemples["instruction"] = exemples["instruction"].apply(traduction.recoller, traductions=traductions)
    for faux, juste in config["corrections"]:
        exemples["instruction"] = exemples["instruction"].str.replace(faux, juste, regex=False)

    exemples.to_csv(reglages["fichier_exemples"], index=False, sep=";", encoding="utf-8-sig")
    print(f"{len(exemples)} exemples enregistrés dans {reglages['fichier_exemples']}")


if __name__ == "__main__":
    main()
