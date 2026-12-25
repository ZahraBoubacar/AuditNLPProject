# Audit documentaire RGPD

Application Streamlit du Projet 5 : audit indicatif de politiques de confidentialité et assistant documentaire fondé sur le RGPD et des ressources de la CNIL.

## Fonctions

- Import et extraction de fichiers PDF, DOCX et TXT, ou saisie directe du texte.
- Audit en sept catégories, avec constats, synthèse et sauvegarde des rapports dans `reports/`.
- Recherche RAG dans le corpus juridique, réponses sourcées et mode lexical de secours si le modèle d'embeddings n'est pas disponible.
- Historique des audits et export JSON/PDF.
- Modes clair et sombre.

## Installation locale (Windows)

Depuis ce dossier, créez un environnement isolé et installez les dépendances :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Pour activer la recherche sémantique, une première récupération du modèle est nécessaire et demande une connexion à Hugging Face :

```powershell
python scripts/prepare_models.py
```

Si le modèle n'est pas disponible, l'assistant utilise la recherche TF-IDF locale et affiche les extraits trouvés. Les fichiers du corpus et de l'index sont fournis dans `backups/`.

## Configurer Gemini

Les audits complets et les réponses rédigées utilisent l'API Gemini. Copiez l'exemple de configuration, puis ajoutez votre clé dans le fichier local :

```powershell
Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Remplacez la valeur `GEMINI_API_KEY` dans `.streamlit/secrets.toml`, puis redémarrez l'application. Ce fichier est ignoré par Git. Ne partagez pas la clé dans un message ni dans le dépôt.

Le texte d'audit et les passages juridiques sélectionnés sont transmis à Gemini pour produire les constats et la synthèse. Les exports locaux restent dans le dossier du projet.

## Lancer l'application

```powershell
python -m streamlit run app_refonte_v2.py
```

Ouvrez l'adresse locale affichée par Streamlit, généralement `http://localhost:8501`.

## Données et reprise

- Les ressources RAG sont lues dans `backups/`.
- Chaque audit est sauvegardé sous `reports/audit_<date>/audit_results.json` après chaque catégorie terminée.
- La page Résultats recharge le dernier audit complet, y compris après redémarrage.
- Les dossiers d'audit sont exclus de Git pour éviter de publier les extraits et rapports produits. Cette règle ne supprime aucun fichier local.
- Un PDF scanné sans couche texte nécessite une étape OCR; l'application affiche alors une erreur d'extraction.

## Structure principale

- `app_refonte_v2.py` : interface Streamlit active.
- `engine.py` : extraction, audit par catégorie et synthèse Gemini.
- `rag_engine.py` : recherche FAISS/TF-IDF et repli lexical.
- `backups/` : corpus et index préconstruits.
- `reports/` : résultats et rapports exportables.

- Le rapport de projet relu et illustré est disponible dans `reports/rapport_rgpd_audit_assistant_final.pdf`.
- Les captures de l'application sont dans `reports/screenshots/`.

Les fichiers de configuration contenant une clé, les documents de test et les résultats d'audits générés localement ne sont pas publiés.
