# RAG Assistant

Assistant pour les conseillers d'un service client (opérateur fictif : BilouTel).
Il retrouvera les réponses types proches d'une demande et proposera un brouillon
que le conseiller valide avant envoi.

## Partie 1 : préparer les données

Données : jeu de support client télécom de Bitext (Hugging Face), en anglais.
Il n'est pas publié ici (dossier `data/` exclu) tant que sa licence n'est pas vérifiée.
À placer dans `data/brut/bitext_telecom_en.csv`.

| Script | Rôle | Résultat |
|---|---|---|
| `code/01_preparer_base.py` | trie les lignes, garde 5 réponses par intention, remplit les champs | `data/base_connaissances.csv` |
| `code/02_traduire.py` | traduit en français, phrase par phrase | `data/base_connaissances_fr.csv` |
| `code/03_corriger.py` | corrige les erreurs de traduction listées dans `config.yaml` | même fichier, corrigé |

## Partie 2 : indexer et chercher

| Script | Rôle | Résultat |
|---|---|---|
| `code/04_indexer.py` | transforme les réponses en vecteurs | `data/index.npy` |
| `code/05_chercher.py "question"` | affiche les réponses types les plus proches | à l'écran |

Le modèle `intfloat/multilingual-e5-small` (licence MIT) doit être téléchargé dans
`modeles/multilingual-e5-small`.

Les réglages (entreprise, chemins, nombre de réponses) sont dans `config.yaml`.

```powershell
pip install -r requirements.txt
python code/01_preparer_base.py
python code/02_traduire.py
python code/03_corriger.py
```

Le traducteur `opus-mt-tc-big-en-fr` (Helsinki-NLP) doit être téléchargé au
préalable ; son dossier est indiqué dans `config.yaml`.
