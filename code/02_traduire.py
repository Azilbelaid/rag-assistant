"""
Étape 2 : traduire la base de connaissances en français.

Le traducteur (opus-mt-tc-big-en-fr) est fait pour des phrases courtes.
On découpe donc chaque texte en lignes, puis en phrases, on traduit phrase
par phrase, et on recolle le tout pour garder les listes numérotées.

À lancer depuis le dossier du projet, après 01_preparer_base.py :
    python code/02_traduire.py
"""

import re
import sys

import pandas as pd
import yaml
from transformers import MarianMTModel, MarianTokenizer

sys.stdout.reconfigure(encoding="utf-8")

# Début de ligne à ne pas traduire : "1. ", "- "
PREFIXE = re.compile(r"^\s*(?:\d+\.\s+|[-*•]\s+)?")
# On coupe après un point, ! ou ? suivi d'un espace.
FIN_DE_PHRASE = re.compile(r"(?<=[.!?])\s+")


def decouper(ligne: str) -> tuple[str, list[str]]:
    """Sépare une ligne en (début à garder, liste de phrases à traduire)."""
    prefixe = PREFIXE.match(ligne).group(0)
    reste = ligne[len(prefixe):].replace("**", "").strip()  # sans le gras
    return prefixe, FIN_DE_PHRASE.split(reste) if reste else []


def traduire(phrases: list[str], dossier: str, taille_lot: int) -> dict:
    """Traduit une liste de phrases et renvoie {anglais: français}."""
    tokeniseur = MarianTokenizer.from_pretrained(dossier)
    modele = MarianMTModel.from_pretrained(dossier)
    traductions = {}
    for i in range(0, len(phrases), taille_lot):
        lot = phrases[i : i + taille_lot]
        entree = tokeniseur(lot, return_tensors="pt", padding=True)
        sortie = modele.generate(**entree, max_new_tokens=200, num_beams=4)
        traductions.update(zip(lot, tokeniseur.batch_decode(sortie, skip_special_tokens=True)))
        print(f"{min(i + taille_lot, len(phrases))}/{len(phrases)} phrases")
    return traductions


def recoller(texte: str, traductions: dict) -> str:
    """Reconstruit un texte en français, ligne par ligne."""
    lignes = []
    for ligne in texte.split("\n"):
        prefixe, phrases = decouper(ligne)
        lignes.append(prefixe + " ".join(traductions[p] for p in phrases))
    return "\n".join(lignes)


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    reglages = config["traduction"]
    base = pd.read_csv(config["donnees"]["fichier_base"], sep=";", encoding="utf-8-sig")

    # Chaque phrase différente n'est traduite qu'une fois.
    phrases = []
    for texte in pd.concat([base["instruction"], base["response"]]):
        for ligne in texte.split("\n"):
            phrases += decouper(ligne)[1]
    phrases = list(dict.fromkeys(phrases))
    traductions = traduire(phrases, reglages["modele"], reglages["taille_lot"])

    for colonne in ["instruction", "response"]:
        base[colonne + "_en"] = base[colonne]
        base[colonne] = base[colonne].apply(recoller, traductions=traductions)
    base.to_csv(reglages["fichier_sortie"], index=False, sep=";", encoding="utf-8-sig")

    # Contrôle : le nom, le site, le numéro et l'e-mail sont-ils intacts ?
    champs = config["champs"]
    for cle in ["COMPANY", "WEBSITE_URL", "CUSTOMER_SUPPORT_NUMBER", "SUPPORT_EMAIL_ADDRESS"]:
        valeur = str(champs[cle])
        avant = sum(valeur in p for p in phrases)
        apres = sum(valeur in traductions[p] for p in phrases if valeur in p)
        print(f"{cle} : intact dans {apres}/{avant} phrases")

    print(f"{len(base)} réponses enregistrées dans {reglages['fichier_sortie']}")


if __name__ == "__main__":
    main()
