"""
Étape 7 : découper les documents de l'entreprise en passages et les indexer.

Chaque passage garde le niveau d'accès de son document.

À lancer depuis le dossier du projet :
    python code/07_indexer_documents.py
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from vecteurs import charger, vectoriser

# En-tête du document, entre deux lignes "---".
ENTETE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
# On coupe avant chaque titre "# " ou "## ".
TITRE = re.compile(r"^(?=#{1,2} )", re.MULTILINE)


def decouper(chemin: Path, niveaux: set) -> list[dict]:
    """Renvoie les passages d'un document. Refuse un niveau absent ou incohérent."""
    texte = chemin.read_text(encoding="utf-8")
    entete = ENTETE.match(texte)
    infos = yaml.safe_load(entete.group(1)) if entete else {}
    niveau = infos.get("niveau")
    if niveau not in niveaux or niveau != chemin.parent.name:
        raise ValueError(f"{chemin} : niveau '{niveau}' absent ou différent du dossier")

    passages = []
    for bloc in TITRE.split(texte[entete.end():]):
        lignes = [ligne for ligne in bloc.strip().split("\n") if not ligne.startswith(">")]
        # Un titre seul, sans texte, n'est pas un passage.
        if not lignes or not lignes[0].startswith("#") or not "".join(lignes[1:]).strip():
            continue
        passages.append(
            {
                "fichier": chemin.as_posix(),
                "niveau": niveau,
                "titre": f"{infos['titre']} : {lignes[0].lstrip('# ')}",
                "texte": "\n".join(lignes[1:]).strip(),
            }
        )
    return passages


def main():
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    reglages = config["documents"]
    niveaux = {n for liste in reglages["droits"].values() for n in liste}

    passages = []
    for chemin in sorted(Path(reglages["dossier"]).glob("*/*.md")):
        passages += decouper(chemin, niveaux)
    passages = pd.DataFrame(passages)

    tokeniseur, modele = charger(config["indexation"]["modele"])
    textes = ("passage: " + passages["titre"] + "\n" + passages["texte"]).tolist()
    np.save(reglages["fichier_index"], vectoriser(textes, tokeniseur, modele))
    passages.to_csv(reglages["fichier_passages"], index=False, sep=";", encoding="utf-8-sig")
    print(f"{len(passages)} passages indexés : {passages['niveau'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
