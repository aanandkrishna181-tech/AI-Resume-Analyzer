
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from pathlib import Path
from docx import Document
from spacy.matcher import PhraseMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import spacy
import re
import io
import uuid


# ==========================================
# 1. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="AI Resume Analyzer",
    description="AI Resume Analysis and Job Recommendation System",
    version="2.0.0"
)


# ==========================================
# 2. CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 3. JOB MATCHING REQUEST MODEL
# ==========================================

class JobMatchRequest(BaseModel):
    resume_text: str
    job_description: str


# ==========================================
# 4. NLP SETUP
# ==========================================

nlp = spacy.blank("en")

matcher = PhraseMatcher(
    nlp.vocab,
    attr="LOWER"
)


# Technical skills database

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


# Create skill patterns

skill_patterns = [
    nlp.make_doc(skill)
    for skill in SKILLS
]

matcher.add("SKILLS", skill_patterns)

# Map detected skills to their standard names
skill_lookup = {
    skill.lower(): skill
    for skill in SKILLS
}


# ==========================================
# 5. EDUCATION DATABASE
# ==========================================

EDUCATION_TERMS = [
    "BCA",
    "Bachelor of Computer Applications",
    "MCA",
    "Master of Computer Applications",
    "B.Tech",
    "Bachelor of Technology",
    "M.Tech",
    "Bachelor of Science",
    "Master of Science",
    "MBA",
    "Higher Secondary",
    "12th",
    "10th",
    "Diploma",
    "PhD"
]


# ==========================================
# 6. FILE STORAGE CONFIGURATION
# ==========================================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024


# ==========================================
# 7. HOME API
# ==========================================

@app.get("/")
def home():

    return {
        "message": "AI Resume Analyzer is working!",
        "status": "success"
    }


# ==========================================
# 8. HEALTH CHECK API
# ==========================================

@app.get("/api/health")
def health_check():

    return {
        "status": "healthy"
    }


# ==========================================
# 9. RESUME TEXT EXTRACTION
# ==========================================

def extract_resume_text(contents, extension):

    if extension == ".pdf":

        import fitz

        pdf = fitz.open(
            stream=contents,
            filetype="pdf"
        )

        text = "\n".join(
            page.get_text()
            for page in pdf
        )

        pdf.close()

        return text

    document = Document(
        io.BytesIO(contents)
    )

    return "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )


# ==========================================
# 10. RESUME ANALYSIS FUNCTION
# ==========================================

def analyze_resume(text):

    # Extract technical skills

    doc = nlp(text)

    matches = matcher(doc)

    detected_skills = sorted({
        skill_lookup[doc[start:end].text.lower()]
        for match_id, start, end in matches
    })

    # Extract email

    email_match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )

    email = (
        email_match.group(0)
        if email_match
        else "Not detected"
    )

    # Extract phone number

    phone_match = re.search(
        r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?\d{10}(?!\d)",
        text
    )

    phone = (
        phone_match.group(0)
        if phone_match
        else "Not detected"
    )

    # Detect education

    education = [
        term
        for term in EDUCATION_TERMS
        if re.search(
            re.escape(term),
            text,
            re.IGNORECASE
        )
    ]

    # Detect experience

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


# ==========================================
# 11. RESUME UPLOAD API
# ==========================================

@app.post("/api/upload-resume")
async def upload_resume(file: UploadFile = File(...)):

    extension = Path(
        file.filename or ""
    ).suffix.lower()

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

        extracted_text = extract_resume_text(
            contents,
            extension
        )

        if not extracted_text.strip():

            raise HTTPException(
                status_code=400,
                detail="No readable text found in the resume"
            )

        # Analyze resume

        analysis = analyze_resume(
            extracted_text
        )

        # Save uploaded file with unique name

        saved_filename = (
            f"{uuid.uuid4().hex}{extension}"
        )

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


# ==========================================
# 12. AI JOB MATCHING API
# ==========================================


@app.post("/api/match-job")
def match_job(request: JobMatchRequest):

    resume_text = request.resume_text.strip()
    job_description = request.job_description.strip()

    if not resume_text or not job_description:
        raise HTTPException(
            status_code=400,
            detail="Resume and job description are required"
        )

    resume_analysis = analyze_resume(resume_text)
    job_analysis = analyze_resume(job_description)

    resume_skills = set(resume_analysis["skills"])
    required_skills = set(job_analysis["skills"])

    matched_skills = sorted(resume_skills & required_skills)
    missing_skills = sorted(required_skills - resume_skills)

    skill_score = (
        len(matched_skills) / len(required_skills) * 100
        if required_skills else 0
    )

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2)
        )

        vectors = vectorizer.fit_transform([
            resume_text,
            job_description
        ])

        similarity = cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0] * 100

    except ValueError:
        similarity = 0

    final_score = round(
        skill_score * 0.70 + similarity * 0.30,
        2
    )

    if final_score >= 75:
        recommendation = "Strong Match"
    elif final_score >= 50:
        recommendation = "Moderate Match"
    else:
        recommendation = "Low Match"

    return {
        "message": "Job matching completed successfully",
        "match_score": final_score,
        "skill_score": round(skill_score, 2),
        "text_similarity": round(similarity, 2),
        "recommendation": recommendation,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "total_required_skills": len(required_skills)
    }
