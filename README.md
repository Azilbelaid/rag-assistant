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
| `code/03b_exemples.py` | traduit 30 exemples de questions par intention (long, reprend s'il est coupé) | `data/questions_exemples_fr.csv` |
| `code/04_indexer.py` | transforme les réponses et les exemples en vecteurs | `data/index.npy`, `data/index_exemples.npy` |
| `code/05_chercher.py "question"` | reconnaît l'intention, puis affiche les réponses types les plus proches | à l'écran |
| `code/06_evaluer.py` | mesure la recherche sur `evaluation/questions.csv` | à l'écran |

Sur 52 questions écrites à la main (résultat attendu dans les 3 premiers) : 43 avec la
recherche directe dans les réponses, 46 avec les exemples de questions.

Le modèle `intfloat/multilingual-e5-small` (licence MIT) doit être téléchargé dans
`modeles/multilingual-e5-small`.

## Documents de l'entreprise et droits d'accès

Les documents de `documents/` sont fictifs (tests uniquement). Chacun porte un niveau
(`public`, `interne`, `confidentiel`) ; les droits de chaque rôle sont dans `config.yaml`.
Les passages interdits sont retirés avant la recherche.

| Script | Rôle |
|---|---|
| `code/07_indexer_documents.py` | découpe les documents en passages et les indexe |
| `code/08_chercher_documents.py client "question"` | cherche selon les droits du rôle |
| `code/09_tester_securite.py` | lance les questions pièges |

Limite : le rôle est donné en argument, il n'y a pas encore d'authentification.

Les réglages (entreprise, chemins, nombre de réponses) sont dans `config.yaml`.

```powershell
pip install -r requirements.txt
python code/01_preparer_base.py
python code/02_traduire.py
python code/03_corriger.py
```

Le traducteur `opus-mt-tc-big-en-fr` (Helsinki-NLP) doit être téléchargé au
préalable ; son dossier est indiqué dans `config.yaml`.
