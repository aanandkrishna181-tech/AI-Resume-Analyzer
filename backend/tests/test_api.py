from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home():
    r = client.get("/")
    assert r.status_code == 200


def test_health():
    r = client.get("/api/health")
    assert r.json() == {"status": "healthy"}


def test_upload_rejects_wrong_file_type():
    r = client.post(
        "/api/upload-resume",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 400


def test_match_job_finds_skills():
    r = client.post(
        "/api/match-job",
        json={
            "resume_text": "I know Python and Docker.",
            "job_description": "Need Python, Docker and Kubernetes.",
        },
    )
    data = r.json()
    assert r.status_code == 200
    assert "python" in data["matched_skills"]
    assert "kubernetes" in data["missing_skills"]