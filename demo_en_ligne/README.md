---
title: Assistant RAG service client
emoji: 📞
colorFrom: red
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
python_version: 3.12.12
app_file: app.py
pinned: false
short_description: Brouillons de réponses avec droits d'accès (démo fictive)
---

# Assistant RAG pour un service client

Démonstration avec un opérateur fictif, BilouTel. Un client envoie un message ; un
conseiller obtient le tri du message et un brouillon, le corrige puis le valide.

Comptes de démonstration : `C1` à `C5` (conseiller), `D1` (direction), mot de passe `1234`.
Tous les documents sont inventés.

Code, résultats et limites : [GitHub](https://github.com/Azilbelaid/rag-assistant).

Les réponses types sont tirées du jeu
[Bitext telco](https://huggingface.co/datasets/bitext/Bitext-telco-llm-chatbot-training-dataset)
(licence CDLA-Sharing 1.0), réduit et traduit ; ces fichiers gardent cette licence.
