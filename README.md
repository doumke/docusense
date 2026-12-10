# DocuSense

Plateforme **RAG (Retrieval-Augmented Generation)** locale et modulaire pour indexer des documents PDF, les interroger en langage naturel avec **citations exactes des pages**, mesurer les latences et en extraire des **données JSON structurées** validées par Pydantic.

## Architecture

```text
PDF Upload ──▶ pypdf (extraction par page + chunking 900 chars / overlap 150)
                     │
                     ▼
             BAAI/bge-m3 (embeddings locaux multilingues, dim 1024)
                     │
                     ▼
             PostgreSQL 16 + pgvector (Docker Compose)
                     │
          ┌──────────┴──────────┐
          ▼                     ▼
    POST /ask             POST /extract
 (similarité cosinus    (Ollama Structured Outputs
  top-k + Ollama         contrainte JSON Schema
  mistral + citations)   + validation Pydantic)
```

## Stack technique

* **API Backend :** FastAPI, Uvicorn, Pydantic v2, HTTPX
* **Base vectorielle :** PostgreSQL 16 + `pgvector` (Docker Compose)
* **Ingestion PDF :** `pypdf` avec découpage par fenêtre glissante et conservation du numéro de page
* **Embeddings :** `BAAI/bge-m3` via `sentence-transformers` (1024 dimensions, normalisés L2, 100 % local)
* **Génération & Extraction :** Ollama (`mistral`) en local avec *Structured Outputs*
* **Tests :** `pytest` + FastAPI `TestClient`

## Endpoints disponibles

| Méthode | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Vérifie la connexion PostgreSQL et la présence de `pgvector` |
| `POST` | `/documents/upload` | Parse un PDF, génère les embeddings `bge-m3` et indexe les chunks |
| `GET` | `/documents` | Liste les documents indexés avec nombre de pages et de chunks |
| `DELETE` | `/documents/{document_id}` | Supprime un document et ses chunks en cascade |
| `POST` | `/ask` | Recherche vectorielle `top-k` + réponse sourcée `[fichier, p. X]` + latences (`retrieval_ms`, `generation_ms`, `total_ms`) |
| `POST` | `/extract` | Extraction JSON structurée (`title`, `document_type`, `language`, `summary`, `key_points`, `entities`, `key_metrics`) |

## Démarrage rapide

### 1. Prérequis
* Docker Desktop
* Python 3.12 (ex. environnement Conda `docusense`)
* [Ollama](https://ollama.com/) avec le modèle `mistral`

### 2. Lancer l'infrastructure et le LLM local
```bash
docker compose up -d
ollama serve        # dans un onglet dédié
ollama pull mistral # à faire une seule fois
```

### 3. Installer les dépendances et démarrer l'API
```bash
conda activate docusense
pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

Ouvrir Swagger UI sur `http://127.0.0.1:8000/docs`.

### 4. Lancer les tests
```bash
pytest -v
```

## Pistes d'évolution

* **Recherche hybride & reranking :** combiner BM25 + similarité vectorielle (RRF) puis reranker les passages (ex. Cross-Encoder) pour filtrer les sections peu informatives comme les bibliographies.
* **Support OCR :** ajouter un fallback OCR pour les PDF scannés (actuellement rejetés proprement avec un code `422`).
* **Évaluation RAG :** intégrer un jeu de questions/réponses de référence (MRR, Recall@k, fidélité des citations).
