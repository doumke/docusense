# 📄 DocuSense — Plateforme RAG & Extraction JSON Structurée

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-pgvector-4169E1?logo=postgresql&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Mistral_Local-111827)
![Streamlit](https://img.shields.io/badge/Streamlit-Interface-FF4B4B?logo=streamlit&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-6_passed-16A34A)

> **En bref :** DocuSense est une plateforme **RAG (Retrieval-Augmented Generation)** 100 % locale permettant d'indexer des documents PDF, de les interroger en langage naturel avec **citations exactes des numéros de pages**, de mesurer les latences (`retrieval` vs `generation`) et d'en extraire des **données JSON structurées** validées par Pydantic.

---

## Aperçu de l'application

### 1. Recherche RAG avec citations de pages et métriques de latence
![Interface RAG DocuSense](assets/demo_rag.png)

### 2. Extraction JSON structurée (Ollama Structured Outputs + Pydantic)
![Extraction JSON DocuSense](assets/demo_extract.png)

### 3. API REST documentée (FastAPI / Swagger)
![Endpoints FastAPI Swagger](assets/demo_swagger.png)

---

## Ce que fait le projet (fonctionnalités clés)

* **Ingestion PDF robuste (`POST /documents/upload`) :** extraction page par page (`pypdf`), découpage par fenêtre glissante (900 caractères, chevauchement de 150 caractères) et rejet propre des PDF vides ou scannés sans texte (`HTTP 422`).
* **Recherche sémantique multilingue (`BAAI/bge-m3` + `pgvector`) :** embeddings locaux normalisés L2 de dimension 1024 stockés dans PostgreSQL avec jointure relationnelle sur les métadonnées (`documents` / `document_chunks`).
* **Réponses sourcées & observabilité (`POST /ask`) :** recherche *top-k* par similarité cosinus (`<=>`), prompt système anti-hallucination imposant les citations `[fichier, p. X]` et mesure séparée des temps `retrieval_ms`, `generation_ms` et `total_ms`.
* **Extraction JSON garantie (`POST /extract`) :** génération contrainte via le JSON Schema Pydantic passé à Ollama (*Structured Outputs*) + validation stricte côté Python (`title`, `document_type`, `language`, `summary`, `key_points`, `entities`, `key_metrics`).
* **Qualité logicielle :** suite de 6 tests automatisés (`pytest` + `TestClient`) couvrant la santé `pgvector`, les validations d'entrée et les erreurs HTTP.

---

## Architecture du pipeline

```mermaid
flowchart LR
    A[PDF Upload] --> B[pypdf<br/>Parsing & Chunking<br/>900 chars / overlap 150]
    B --> C[BAAI/bge-m3<br/>Embeddings locaux<br/>dim 1024]
    C --> D[(PostgreSQL 16<br/>+ pgvector)]
    D --> E[POST /ask<br/>Similarité cosinus top-k<br/>+ Ollama Mistral]
    D --> F[POST /extract<br/>Structured Outputs<br/>+ Validation Pydantic]
    E --> G[Interface Streamlit<br/>Citations & Latences]
    F --> G
```

---

## Stack technique & choix d'architecture

| Brique | Technologie | Pourquoi ce choix ? |
| :--- | :--- | :--- |
| **API Backend** | FastAPI + Pydantic v2 | Validation stricte des schémas, documentation Swagger auto-générée et architecture découplée en services. |
| **Base vectorielle** | PostgreSQL 16 + `pgvector` (Docker) | Une seule base pour les métadonnées relationnelles et les vecteurs (jointures SQL, filtrage par document, suppression en cascade). |
| **Embeddings** | `BAAI/bge-m3` (`sentence-transformers`) | Multilingue FR/EN, 1024 dimensions, 100 % local sans dépendance à un quota API. |
| **LLM local** | Ollama (`mistral`) | Inférence locale confidentielle, support natif des *Structured Outputs* JSON. |
| **Frontend** | Streamlit | Interface de démonstration claire pour uploader un PDF, inspecter les sources et exporter le JSON. |

---

## Comment tester le projet en local

### Prérequis
* **Docker Desktop**
* **Python 3.12** (environnement virtuel ou Conda)
* **[Ollama](https://ollama.com/)** avec le modèle `mistral`

### 1. Cloner le dépôt et lancer la base `pgvector`
```bash
git clone https://github.com/doumke/docusense.git
cd docusense
cp .env.example .env 2>/dev/null || true
docker compose up -d
```

### 2. Lancer le LLM local (Ollama)
```bash
ollama serve        # dans un terminal dédié
ollama pull mistral # à exécuter une seule fois
```

### 3. Installer les dépendances et démarrer le backend FastAPI
```bash
pip install -r backend/requirements.txt -r frontend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```
L'API interactive Swagger est accessible sur `http://127.0.0.1:8000/docs`.

### 4. Lancer l'interface Streamlit
Dans un nouvel onglet de terminal :
```bash
streamlit run frontend/app.py
```
Ouvrir `http://localhost:8501`, uploader n'importe quel fichier PDF dans la barre latérale, puis tester les onglets **Recherche RAG** et **Extraction JSON**.

### 5. Exécuter la suite de tests
```bash
pytest -v
```

---

## Pistes d'évolution (V2)

* **Recherche hybride & Reranking :** combiner BM25 + vecteurs (RRF) puis un Cross-Encoder pour éviter de remonter des sections peu informatives (ex. bibliographies).
* **Support OCR :** fallback OCR pour les PDF scannés (aujourd'hui rejetés proprement en `422`).
* **Benchmark RAG :** jeu de questions annotées pour suivre le *Recall@k*, le *MRR* et la fidélité des citations.
