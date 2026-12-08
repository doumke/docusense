# DocuSense

Outil d'analyse documentaire (PDF) combinant recherche sémantique avec citations de pages et extraction de données structurées, propulsé par FastAPI, PostgreSQL (`pgvector`) et l'API Mistral.

## Pourquoi ce projet

Dans beaucoup d'équipes (finance, conseil, ingénierie, juridique), une grande partie de l'information utile reste enfermée dans des PDF longs ou peu structurés. **DocuSense** pose une base propre pour :

- indexer des documents PDF en gardant la trace exacte des pages sources ;
- interroger le contenu via une approche RAG (Retrieval-Augmented Generation) avec citations vérifiables ;
- extraire des informations clés dans un format JSON structuré et exploitable.

## État d'avancement (Commit initial)

Les fondations techniques du projet sont en place :

- **Base de données vectorielle :** PostgreSQL 16 + extension `pgvector` configurée via Docker Compose (`document_chunks` avec vecteurs de dimension 1024 et index HNSW).
- **Backend API :** squelette **FastAPI** avec gestion de configuration via `pydantic-settings`, connexion à la base et route `/health` opérationnelle.
- **Sécurité & propreté :** séparation des secrets via `.env` (ignoré par Git) et modèle `.env.example`.

À venir : upload et découpage des PDF, génération des embeddings et réponses RAG via Mistral, extraction JSON structurée, interface utilisateur, tests automatisés (`pytest` / GitHub Actions) et déploiement.

## Architecture actuelle

Client / Swagger (/docs)
        │
        ▼
FastAPI (backend/app/main.py)
        │
        ├──► Config (backend/app/config.py)  ──► lit .env
        └──► PostgreSQL + pgvector (Docker)  ──► tables documents & document_chunks

## Démarrage en local

### 1. Prérequis

- **Docker Desktop** lancé sur la machine
- **Python** (environnement virtuel `.venv` ou Conda)
- Une **clé API Mistral**

### 2. Configurer les variables d'environnement

cp .env.example .env

Ouvre ensuite `.env` et renseigne ta clé `MISTRAL_API_KEY`.

### 3. Lancer la base de données PostgreSQL + `pgvector`

docker compose up -d db
docker compose ps

### 4. Installer les dépendances et lancer l'API

.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn app.main:app --app-dir backend --reload

- Santé de l'API : http://127.0.0.1:8000/health
- Documentation interactive : http://127.0.0.1:8000/docs

## Structure du dépôt

docusense/
├── backend/
│   ├── app/
│   │   ├── services/    # Logique métier à venir (parsing PDF, embeddings, RAG, extraction)
│   │   ├── config.py    # Chargement des variables d'environnement
│   │   ├── db.py        # Connexion PostgreSQL et initialisation du schéma SQL
│   │   └── main.py      # Application FastAPI et routes
│   ├── tests/           # Tests automatisés (à venir)
│   └── requirements.txt
├── frontend/            # Interface utilisateur (à venir)
├── eval/                # Scripts d'évaluation et de mesure de latence (à venir)
├── docker-compose.yml
├── .env.example
└── .gitignore
