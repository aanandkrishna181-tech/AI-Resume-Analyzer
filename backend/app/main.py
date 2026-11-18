
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from docx import Document
from pydantic import BaseModel
from spacy.matcher import PhraseMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import spacy
import re
import io
import uuid

app = FastAPI(
    title="AI Resume Analyzer",
    description="AI Resume Analysis and Job Recommendation System",
    version="3.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "https://ai-resume-analyzer-frontend-rwom.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# NLP setup
nlp = spacy.blank("en")
matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

SKILLS = [
    "Python", "Java", "JavaScript", "C++", "C#",
    "SQL", "MySQL", "PostgreSQL", "MongoDB",
    "HTML", "CSS", "React", "Node.js",
    "Machine Learning", "Deep Learning",
    "Artificial Intelligence", "NLP",
    "TensorFlow", "PyTorch", "Scikit-learn",
    "Data Science", "Data Analytics",
    "AWS", "Azure", "Google Cloud",
    "Docker", "Kubernetes", "Git",
    "Linux", "FastAPI", "Django", "Flask",
    "Power BI", "Excel", "Computer Vision"
]

skill_patterns = [nlp.make_doc(skill) for skill in SKILLS]
matcher.add("SKILLS", skill_patterns)

EDUCATION_TERMS = [
    "BCA", "Bachelor of Computer Applications",
    "MCA", "Master of Computer Applications",
    "B.Tech", "Bachelor of Technology",
    "M.Tech", "Bachelor of Science",
    "Master of Science", "MBA",
    "Higher Secondary", "12th", "10th",
    "Diploma", "PhD"
]

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024


class JobMatchRequest(BaseModel):
    resume_text: str
    job_description: str


@app.get("/")
def home():
    return {
        "message": "AI Resume Analyzer is working!",
        "status": "success"
    }


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}


def extract_resume_text(contents, extension):
    if extension == ".pdf":
        import fitz
        pdf = fitz.open(stream=contents, filetype="pdf")
        text = "\n".join(page.get_text() for page in pdf)
        pdf.close()
        return text

    document = Document(io.BytesIO(contents))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def analyze_resume(text):
    doc = nlp(text)
    matches = matcher(doc)

    detected_skills = sorted({
        doc[start:end].text
        for match_id, start, end in matches
    })

    email_match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )
    email = email_match.group(0) if email_match else "Not detected"

    phone_match = re.search(
        r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?\d{10}(?!\d)",
        text
    )
    phone = phone_match.group(0) if phone_match else "Not detected"

    education = [
        term for term in EDUCATION_TERMS
        if re.search(re.escape(term), text, re.IGNORECASE)
    ]

    experience_match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of\s+)?experience",
        text,
        re.IGNORECASE
    )

    experience = (
        experience_match.group(0)
        if experience_match
        else "Not detected"
    )

    return {
        "skills": detected_skills,
        "total_skills": len(detected_skills),
        "email": email,
        "phone": phone,
        "education": education,
        "experience": experience
    }


@app.post("/api/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed"
        )

    contents = await file.read()

    try:
        if not contents:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        if len(contents) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail="Maximum file size is 5 MB"
            )

        extracted_text = extract_resume_text(contents, extension)

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the resume"
            )

        analysis = analyze_resume(extracted_text)

        saved_filename = f"{uuid.uuid4().hex}{extension}"
        file_path = UPLOAD_DIR / saved_filename
        file_path.write_bytes(contents)

        return {
            "message": "Resume analyzed successfully!",
            "filename": file.filename,
            "extracted_text": extracted_text,
            "character_count": len(extracted_text),
            "analysis": analysis
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to process this resume. Please check the file."
        )
    finally:
        await file.close()


@app.post("/api/match-job")
def match_job(request: JobMatchRequest):
    resume_text = request.resume_text.strip()
    job_description = request.job_description.strip()

    if not resume_text or not job_description:
        raise HTTPException(
            status_code=400,
            detail="Resume text and job description are required"
        )

    resume_doc = nlp(resume_text)
    job_doc = nlp(job_description)

    resume_skills = {
        doc[start:end].text.lower()
        for doc in [resume_doc]
        for match_id, start, end in matcher(doc)
    }

    job_skills = {
        job_doc[start:end].text.lower()
        for match_id, start, end in matcher(job_doc)
    }

    matched_skills = sorted(resume_skills.intersection(job_skills))
    missing_skills = sorted(job_skills.difference(resume_skills))

    if job_skills:
        skill_score = (
            len(matched_skills) / len(job_skills)
        ) * 100
    else:
        skill_score = 0

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        vectors = vectorizer.fit_transform([
            resume_text,
            job_description
        ])
        similarity_score = (
            cosine_similarity(vectors[0:1], vectors[1:2])[0][0] * 100
        )
    except ValueError:
        similarity_score = 0

    final_score = round(
        (skill_score * 0.7) + (similarity_score * 0.3),
        2
    )

    return {
        "match_percentage": final_score,
        "skill_match_percentage": round(skill_score, 2),
        "text_similarity_percentage": round(similarity_score, 2),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "message": "Job matching completed successfully"
    }
