import json
import os
import httpx
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="DocuSense — RAG & Extraction JSON",
    page_icon="📄",
    layout="wide",
)

# --- Style personnalisé (rendu moderne façon SaaS) ---
st.markdown(
    """
    <style>
      .hero-box {
        background: linear-gradient(135deg, #1E3A8A 0%, #1E293B 65%, #0F172A 100%);
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1.4rem 1.8rem;
        margin-bottom: 1.2rem;
      }
      .hero-title {
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
        color: #F8FAFC;
      }
      .hero-sub {
        color: #CBD5E1;
        margin-top: 0.4rem;
        font-size: 0.98rem;
      }
      .badge-row {
        margin-top: 0.8rem;
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
      }
      .tech-badge {
        background: rgba(37, 99, 235, 0.22);
        border: 1px solid rgba(96, 165, 250, 0.45);
        color: #BFDBFE;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 500;
      }
      .answer-card {
        background: #1E293B;
        border-left: 4px solid #3B82F6;
        border-radius: 10px;
        padding: 1.1rem 1.3rem;
        line-height: 1.6;
        color: #F8FAFC;
        margin-bottom: 1rem;
      }
      .entity-pill {
        display: inline-block;
        background: #0F172A;
        border: 1px solid #475569;
        color: #93C5FD;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-size: 0.82rem;
        margin: 0.2rem 0.25rem 0.2rem 0;
      }
      [data-testid="stMetric"] {
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 0.75rem 1rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def api_get(path: str):
    with httpx.Client(timeout=30.0) as client:
        r = client.get(f"{API_BASE_URL}{path}")
        r.raise_for_status()
        return r.json()


def api_post_json(path: str, payload: dict):
    with httpx.Client(timeout=180.0) as client:
        r = client.post(f"{API_BASE_URL}{path}", json=payload)
        if r.status_code >= 400:
            detail = r.json().get("detail", r.text)
            raise RuntimeError(f"Erreur {r.status_code} : {detail}")
        return r.json()


def api_upload_pdf(uploaded_file):
    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
    with httpx.Client(timeout=180.0) as client:
        r = client.post(f"{API_BASE_URL}/documents/upload", files=files)
        if r.status_code >= 400:
            detail = r.json().get("detail", r.text)
            raise RuntimeError(f"Erreur {r.status_code} : {detail}")
        return r.json()


def api_delete(path: str):
    with httpx.Client(timeout=30.0) as client:
        r = client.delete(f"{API_BASE_URL}{path}")
        r.raise_for_status()
        return r.json()


# --- Bannière principale ---
st.markdown(
    """
    <div class="hero-box">
      <div class="hero-title">📄 DocuSense</div>
      <div class="hero-sub">
        Plateforme RAG locale pour interroger des documents PDF avec citations exactes des pages
        et extraire des données structurées validées par Pydantic.
      </div>
      <div class="badge-row">
        <span class="tech-badge">FastAPI</span>
        <span class="tech-badge">PostgreSQL + pgvector</span>
        <span class="tech-badge">BAAI/bge-m3 (1024d)</span>
        <span class="tech-badge">Ollama · Mistral</span>
        <span class="tech-badge">Pydantic Structured Outputs</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Statut API ---
try:
    health = api_get("/health")
    documents = api_get("/documents")
    api_ok = True
except Exception as exc:
    api_ok = False
    documents = []
    st.error(
        f"Impossible de joindre le backend FastAPI sur `{API_BASE_URL}`.\n\n"
        f"Lance Uvicorn : `python -m uvicorn app.main:app --app-dir backend --reload`\n"
        f"Détail : {exc}"
    )

# --- Barre latérale ---
with st.sidebar:
    st.header("Statut système")
    if api_ok:
        st.success("API FastAPI en ligne · pgvector actif")
    else:
        st.error("API hors ligne")

    st.divider()
    st.header("Indexer un PDF")
    uploaded_pdf = st.file_uploader("Glisser-déposer un PDF", type=["pdf"])
    if uploaded_pdf is not None and st.button(
        "Indexer le document", type="primary", use_container_width=True, disabled=not api_ok
    ):
        with st.spinner("Parsing pypdf + embeddings locaux BGE-M3..."):
            try:
                res = api_upload_pdf(uploaded_pdf)
                st.success(
                    f"Indexé : {res['filename']} ({res['page_count']} p. · {res['chunk_count']} chunks)"
                )
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    st.divider()
    st.header(f"Documents indexés ({len(documents)})")
    if not documents:
        st.info("Aucun document en base.")
    else:
        for doc in documents:
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(f"**{doc['filename']}**")
                st.caption(f"ID #{doc['id']} · {doc['page_count']} pages · {doc['chunk_count']} chunks")
            with col2:
                if st.button("🗑️", key=f"del_{doc['id']}", help="Supprimer ce document"):
                    try:
                        api_delete(f"/documents/{doc['id']}")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

if not api_ok:
    st.stop()

# --- Onglets ---
tab_rag, tab_extract, tab_arch = st.tabs(
    ["🔎 Recherche RAG & Citations", "🧩 Extraction JSON structurée", "⚙️ Architecture"]
)

doc_options = {"Tous les documents": None} | {
    f"#{d['id']} — {d['filename']} ({d['page_count']} p.)": d["id"] for d in documents
}

# === ONGLET 1 : RAG ===
with tab_rag:
    st.subheader("Interroger vos documents en langage naturel")

    c1, c2 = st.columns([3, 1])
    with c1:
        selected_label = st.selectbox("Périmètre de recherche", list(doc_options.keys()))
    with c2:
        top_k = st.slider("Passages récupérés (top_k)", min_value=1, max_value=10, value=5)

    question = st.text_input(
        "Question",
        value="Quel est le sujet principal et la contribution de ce document ?",
    )

    if st.button("Lancer la recherche RAG", type="primary", disabled=not documents):
        if len(question.strip()) < 3:
            st.warning("Entre une question d'au moins 3 caractères.")
        else:
            with st.spinner("Recherche vectorielle pgvector + génération Mistral (Ollama)..."):
                try:
                    st.session_state["last_rag"] = api_post_json(
                        "/ask",
                        {
                            "question": question.strip(),
                            "top_k": top_k,
                            "document_id": doc_options[selected_label],
                        },
                    )
                except Exception as exc:
                    st.error(str(exc))

    if "last_rag" in st.session_state:
        res = st.session_state["last_rag"]
        st.markdown("#### Réponse sourcée")
        st.markdown(f'<div class="answer-card">{res["answer"]}</div>', unsafe_allow_html=True)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Retrieval (pgvector)", f"{res['retrieval_ms']} ms")
        m2.metric("Génération (LLM)", f"{res['generation_ms']} ms")
        m3.metric("Latence totale", f"{res['total_ms']} ms")
        m4.metric("Modèle local", res["model"])

        st.markdown("#### Passages sources (triés par similarité cosinus)")
        for idx, src in enumerate(res["sources"], start=1):
            label = (
                f"#{idx} · {src['filename']} — Page {src['page_number']} "
                f"(score cosinus : {src['score']:.4f})"
            )
            with st.expander(label, expanded=(idx == 1)):
                st.write(src["excerpt"])

# === ONGLET 2 : EXTRACTION JSON ===
with tab_extract:
    st.subheader("Extraction JSON garantie par schéma Pydantic")

    if not documents:
        st.info("Indexe d'abord un PDF dans la barre latérale.")
    else:
        extract_options = {
            f"#{d['id']} — {d['filename']} ({d['page_count']} p.)": d["id"] for d in documents
        }
        chosen_doc = st.selectbox("Document à analyser", list(extract_options.keys()))

        if st.button("Extraire en JSON structuré", type="primary"):
            with st.spinner("Extraction via Ollama Structured Outputs + validation Pydantic..."):
                try:
                    st.session_state["last_extract"] = api_post_json(
                        "/extract", {"document_id": extract_options[chosen_doc]}
                    )
                except Exception as exc:
                    st.error(str(exc))

        if "last_extract" in st.session_state:
            ext = st.session_state["last_extract"]
            data = ext["data"]

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Type", data["document_type"])
            k2.metric("Langue", data["language"])
            k3.metric("Pages", ext["page_count"])
            k4.metric("Temps d'extraction", f"{ext['extraction_ms']} ms")

            st.markdown(f"### {data['title']}")
            st.markdown(f'<div class="answer-card">{data["summary"]}</div>', unsafe_allow_html=True)

            col_left, col_right = st.columns(2)
            with col_left:
                st.markdown("#### Points clés")
                for pt in data["key_points"]:
                    st.markdown(f"- {pt}")

            with col_right:
                st.markdown("#### Entités & Technologies")
                if data["entities"]:
                    pills = "".join(f'<span class="entity-pill">{e}</span>' for e in data["entities"])
                    st.markdown(pills, unsafe_allow_html=True)
                else:
                    st.caption("Aucune entité détectée.")

                st.markdown("#### Métriques clés")
                if data["key_metrics"]:
                    for metric in data["key_metrics"]:
                        st.markdown(f"- {metric}")
                else:
                    st.caption("Aucune métrique quantitative détectée.")

            with st.expander("Voir le JSON brut validé par Pydantic"):
                st.json(ext)

            st.download_button(
                label="Télécharger le JSON",
                data=json.dumps(ext, indent=2, ensure_ascii=False),
                file_name=f"extract_doc_{ext['document_id']}.json",
                mime="application/json",
            )

# === ONGLET 3 : ARCHITECTURE ===
with tab_arch:
    st.subheader("Pipeline technique de DocuSense")
    st.markdown(
        """
        1. **Ingestion (`pypdf`) :** extraction texte page par page + découpage par fenêtre glissante (**900 caractères**, **overlap 150**) avec conservation du numéro de page.
        2. **Vectorisation (`BAAI/bge-m3`) :** génération locale d'embeddings multilingues normalisés L2 (**dimension 1024**).
        3. **Stockage (`PostgreSQL 16 + pgvector`) :** conteneur Docker stockant métadonnées relationnelles (`documents`) et vecteurs (`document_chunks`).
        4. **RAG (`POST /ask`) :** recherche *top-k* par distance cosinus (`<=>`), génération via **Ollama (`mistral`)** avec consigne anti-hallucination, citations `[fichier, p. X]` et mesure de latence.
        5. **Extraction (`POST /extract`) :** contrainte de sortie JSON Schema côté Ollama (*Structured Outputs*) + validation stricte par **Pydantic v2**.
        """
    )
