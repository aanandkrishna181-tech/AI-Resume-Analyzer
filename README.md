# AI Resume Analyzer

![CI-CD](https://github.com/aanandkrishna181-tech/AI-Resume-Analyzer/actions/workflows/ci-cd.yml/badge.svg)

Upload a resume (PDF or DOCX), get skills, contact details and education,
then match it against a job description to see a score and missing skills.

**Live demo:** https://aanandkrishna181-tech.github.io/AI-Resume-Analyzer/
(Free hosting sleeps, so the first load can take 30-60 seconds.)

## Tech stack
- Backend: Python, FastAPI, spaCy, scikit-learn (TF-IDF + cosine similarity), PyMuPDF
- Frontend: React, Vite, jsPDF
- DevOps: Docker, GitHub Actions (tests, build, push image, deploy), Render

## How the match score works
70% skill overlap with the job description + 30% TF-IDF text similarity.

## Run locally
Backend:

    cd backend
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Frontend:

    cd frontend
    npm install
    npm run dev

## Run with Docker Compose

    docker compose up --build

- App: http://localhost:5173
- API: http://localhost:8001/api/health

## Monitoring

Prometheus and Grafana start together with docker compose.

- Metrics: http://localhost:8001/metrics
- Prometheus: http://localhost:9090
- Grafana dashboard: http://localhost:3000/d/resume-api

## API
- GET  /api/health
- POST /api/upload-resume
- POST /api/match-job