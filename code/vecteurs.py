"""
Outils communs à l'indexation et à la recherche : transformer des textes en vecteurs.

Le modèle multilingual-e5 attend un préfixe : "passage: " devant les textes
rangés dans l'index, "query: " devant la question posée.
"""

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer


def charger(dossier: str):
    """Charge le découpeur et le modèle depuis un dossier local."""
    return AutoTokenizer.from_pretrained(dossier), AutoModel.from_pretrained(dossier).eval()


def vectoriser(textes: list[str], tokeniseur, modele, taille_lot: int = 16) -> np.ndarray:
    """Renvoie un vecteur de longueur 1 par texte."""
    morceaux = []
    for i in range(0, len(textes), taille_lot):
        entree = tokeniseur(
            textes[i : i + taille_lot],
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        )
        with torch.no_grad():
            sortie = modele(**entree).last_hidden_state
        # Moyenne des mots, sans compter le remplissage.
        masque = entree["attention_mask"].unsqueeze(-1)
        moyenne = (sortie * masque).sum(dim=1) / masque.sum(dim=1)
        morceaux.append(torch.nn.functional.normalize(moyenne, dim=1).numpy())
    return np.vstack(morceaux)
