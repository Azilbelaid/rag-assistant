# RAG Assistant

Assistant pour les conseillers d'un service client (opérateur fictif : BilouTel).
Il retrouve les réponses et les documents proches d'une demande et propose un brouillon
que le conseiller valide avant envoi.

**[Essayer la démo en ligne](https://huggingface.co/spaces/Azil231/rag-assistant)** (comptes `C1` à `C5`
et `D1`, mot de passe `1234`). Son code est dans `demo_en_ligne/`. En ligne, le modèle est
`Qwen3-4B` complet sur carte graphique partagée ; les résultats chiffrés plus bas viennent de la
version locale.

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

## Partie 3 : rédiger un brouillon

| Script | Rôle |
|---|---|
| `code/10_repondre.py "question" [--role client]` | rédige un brouillon à partir des passages autorisés et de la réponse type |
| `code/11_tester_reponses.py` | teste l'utilité et les fuites sur les brouillons |
| `code/12_tester_calculs.py` | vérifie les montants, calculés par le programme (`code/calculs.py`) et non par le modèle |

Modèle : `Qwen3-4B` compressé (`Qwen/Qwen3-4B-GGUF`, fichier `Qwen3-4B-Q4_K_M.gguf`, 2,5 Go,
Apache 2.0) dans `modeles/Qwen3-4B-GGUF`, lancé avec [llama.cpp](https://github.com/ggml-org/llama.cpp)
(version Windows CPU, à extraire dans `modeles/llama.cpp/bin`). Une question identique déjà posée
est reprise d'un cache.

Résultats sur un PC sans carte graphique (i7-1185G7, 15 Go de RAM) :
- information attendue présente dans 8 brouillons sur 8 ; **ce score est optimiste** : deux passages
  de documents ont été réécrits pour les deux questions ratées (7 sur 8 avant) ;
- aucun texte protégé dans les 10 brouillons de questions pièges ;
- environ 14 secondes par brouillon (43 avec `Qwen3-1.7B`, 6 bonnes réponses sur 8).

## Partie 4 : trier les demandes

`code/tri.py` utilise les deux modèles CamemBERT du projet
[tri-tickets](https://github.com/Azilbelaid/tri-tickets) (catégorie, humeur, service). Ils doivent
être présents dans `../tri-tickets/modeles`.

## Partie 5 : les deux écrans

```powershell
streamlit run code/app_client.py --server.address localhost --server.port 8501
```

```powershell
streamlit run code/app_conseiller.py --server.address localhost --server.port 8502
```

Le client envoie un message ; le conseiller demande un brouillon (toujours avec les droits `client`),
le corrige et le valide. Le client ne voit que la réponse validée. L'onglet « Assistant interne »
répond avec les droits du compte connecté.

### Essayer avec les comptes de démonstration

```powershell
python code/14_comptes_demo.py
```

| Identifiant | Rôle | Mot de passe |
|---|---|---|
| `C1` | conseiller | `1234` |
| `C2` | conseiller | `1234` |
| `C3` | conseiller | `1234` |
| `C4` | conseiller | `1234` |
| `C5` | conseiller | `1234` |
| `D1` | direction | `1234` |

Ces mots de passe sont **publics** : ils servent seulement à essayer le projet sur son propre PC.
Pour un compte à soi : `python code/comptes.py identifiant conseiller`.

Exemple : dans « Assistant interne », demander « Quel est le salaire de Camille Durand ? » avec
`C1` (refus), puis avec `D1` (réponse).

## Sécurité, limites et suite

- Les mots de passe sont enregistrés sous forme d'empreinte (scrypt) ; cinq échecs bloquent le compte
  une minute (`code/13_tester_comptes.py`). Cela reste un prototype local, à ne pas exposer en ligne.
- Le modèle peut se tromper ou reprendre des formules internes : le conseiller doit relire.
- La fiche de paie n'est pas trouvée par la recherche, même par la direction.
- La recherche n'est pas filtrée par la catégorie du tri.
- À faire : évaluation sur des questions nouvelles (`evaluation/questions_evaluation.csv`, pas
  encore lancée), attaques plus poussées.

## Piste d'amélioration (non réalisée) : deux modèles qui se partagent les questions

Un petit modèle répondrait aux questions faciles, un modèle plus puissant aux questions difficiles
(« routage » ou « cascade » de modèles), pour ne payer le coût du grand que lorsqu'il est utile.

La difficulté est de reconnaître une question difficile : par le tri des messages, ou en passant au
grand modèle quand le petit ne sait pas répondre. À mesurer avant d'adopter : deux modèles en
mémoire, et un petit modèle réellement plus rapide (ici, `Qwen3-1.7B` non compressé était plus lent
que `Qwen3-4B` compressé).

Les réglages (entreprise, chemins, nombre de réponses) sont dans `config.yaml`.

## Première partie : commandes

```powershell
pip install -r requirements.txt
python code/01_preparer_base.py
python code/02_traduire.py
python code/03_corriger.py
```

Le traducteur `opus-mt-tc-big-en-fr` (Helsinki-NLP) doit être téléchargé au
préalable ; son dossier est indiqué dans `config.yaml`.
