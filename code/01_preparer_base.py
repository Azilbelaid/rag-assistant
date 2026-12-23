"""
Étape 1 : préparer la base de connaissances du RAG.

Ce qu'il fait, dans l'ordre :
  1. Retire les lignes dont la question est abîmée (fautes, texto, ton vif).
  2. Retire les réponses en double.
  3. Garde, pour chaque intention, quelques réponses bien différentes.
  4. Remplace les champs {{...}} par les valeurs de config.yaml.

À lancer depuis le dossier du projet :
    python code/01_preparer_base.py
"""

import re

import pandas as pd
import yaml

# Lettres de la colonne "tags" : Z = faute de frappe, Q = texto, W = ton vif.
TAGS_ABIMES = set("ZQW")
CHAMP = re.compile(r"\{\{(.*?)\}\}")


def ressemblance(a: set, b: set) -> float:
    """Part des mots communs à deux textes (indice de Jaccard), de 0 à 1."""
    return len(a & b) / len(a | b)


def choisir_differentes(textes: list[str], combien: int) -> list[int]:
    """Renvoie les positions de `combien` textes qui se ressemblent peu.

    On part du texte le plus "typique" (le plus proche de tous les autres),
    puis on ajoute à chaque fois celui qui ressemble le moins à ceux déjà pris.
    """
    mots = [set(re.findall(r"\w+", texte.lower())) for texte in textes]
    positions = range(len(mots))
    choisis = [max(positions, key=lambda i: sum(ressemblance(mots[i], m) for m in mots))]
    while len(choisis) < min(combien, len(textes)):
        choisis.append(
            min(
                (i for i in positions if i not in choisis),
                key=lambda i: max(ressemblance(mots[i], mots[j]) for j in choisis),
            )
        )
    return choisis


def remplir(texte: str, champs: dict) -> str:
    """Remplace chaque {{CHAMP}} par sa valeur. Erreur si la valeur manque."""
    return CHAMP.sub(lambda m: str(champs[m.group(1)]), texte)


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    reglages = config["donnees"]

    donnees = pd.read_csv(reglages["fichier_brut"], encoding="utf-8-sig")
    print(f"{len(donnees)} lignes dans le fichier brut")

    abimee = donnees["tags"].apply(lambda t: bool(set(t) & TAGS_ABIMES))
    uniques = donnees[~abimee].drop_duplicates(subset="response")
    print(f"{len(uniques)} réponses différentes avec une question propre")

    morceaux = []
    for _, groupe in uniques.groupby("intent"):
        positions = choisir_differentes(
            groupe["response"].tolist(), reglages["reponses_par_intention"]
        )
        morceaux.append(groupe.iloc[positions])
    base = pd.concat(morceaux, ignore_index=True)

    for colonne in ["instruction", "response"]:
        base[colonne] = base[colonne].apply(remplir, champs=config["champs"])

    base = base[["intent", "category", "instruction", "response"]]
    base.to_csv(reglages["fichier_base"], index=False, sep=";", encoding="utf-8-sig")
    print(
        f"{len(base)} réponses ({base['intent'].nunique()} intentions) "
        f"enregistrées dans {reglages['fichier_base']}"
    )


if __name__ == "__main__":
    main()
