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

from app.ats import ats_check, keyword_gaps


def test_ats_check_scores_a_good_resume():
    text = (
        "Jane Doe jane@example.com 9876543210\n"
        "Skills\nPython Docker\n"
        "Education\nBCA\n"
        "Projects\nBuilt an API that cut time by 40%\n"
        "github.com/jane " + "word " * 300
    )
    result = ats_check(text)
    assert result["score"] >= 70


def test_keyword_gaps_finds_missing_words():
    gaps = keyword_gaps(
        "I know Python.",
        "We need Terraform and Terraform experience with Python.",
    )
    assert "terraform" in gaps

def test_metrics_endpoint():
    client.get("/api/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text