from fastapi.testclient import TestClient
from app.main import app
from app.schemas import ExtractedDocumentData


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["pgvector"] is True


def test_upload_rejects_non_pdf():
    with TestClient(app) as client:
        response = client.post(
            "/documents/upload",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )
    assert response.status_code == 400


def test_upload_rejects_empty_pdf():
    with TestClient(app) as client:
        response = client.post(
            "/documents/upload",
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
    assert response.status_code == 400


def test_ask_validates_min_question_length():
    with TestClient(app) as client:
        response = client.post("/ask", json={"question": "ab"})
    assert response.status_code == 422


def test_extract_returns_404_for_unknown_document():
    with TestClient(app) as client:
        response = client.post("/extract", json={"document_id": 999999})
    assert response.status_code == 404


def test_extracted_schema_validation():
    sample = ExtractedDocumentData(
        title="Test Paper",
        document_type="article",
        language="English",
        summary="Short summary.",
        key_points=["Point 1", "Point 2"],
        entities=["DocuSense"],
        key_metrics=["90%"],
    )
    assert sample.title == "Test Paper"
    assert len(sample.key_points) == 2
