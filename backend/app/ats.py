import re

from sklearn.feature_extraction.text import TfidfVectorizer

SECTION_PATTERNS = {
    "Skills section": r"skills",
    "Education section": r"education|academic",
    "Experience or Projects section": r"experience|projects|internship",
}

ACTION_VERBS = [
    "built", "developed", "designed", "implemented", "deployed", "created",
    "managed", "led", "improved", "automated", "optimized", "integrated",
]

GENERIC_WORDS = {
    "experience", "work", "team", "years", "strong", "ability", "skills",
    "knowledge", "required", "preferred", "role", "position", "job",
    "company", "responsibilities", "requirements", "including", "using",
    "working", "good", "excellent", "candidate", "looking", "etc", "will",
    "new", "must", "should", "need", "needs", "plus", "bonus", "related",
    "understanding", "familiarity", "etc", "well", "also", "based",
}


def ats_check(text):
    lower = text.lower()
    word_count = len(text.split())
    checks = []

    def add(name, passed, weight, tip):
        checks.append(
            {"name": name, "passed": bool(passed), "weight": weight, "tip": tip}
        )

    add(
        "Email address found",
        re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text),
        15,
        "Add a professional email address.",
    )
    add(
        "Phone number found",
        re.search(r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?\d{10}(?!\d)", text),
        10,
        "Add a phone number.",
    )

    weights = {
        "Skills section": 15,
        "Education section": 10,
        "Experience or Projects section": 15,
    }
    for name, pattern in SECTION_PATTERNS.items():
        found = re.search(r"(?im)^\s*(?:" + pattern + r")\b", text)
        add(name, found, weights[name], "Add a clear '" + name.split(" section")[0] + "' heading.")

    add(
        "GitHub or LinkedIn link found",
        "github.com" in lower or "linkedin.com" in lower,
        10,
        "Add your GitHub or LinkedIn link.",
    )
    add(
        "Good length (150 to 1000 words)",
        150 <= word_count <= 1000,
        10,
        "Keep the resume between 150 and 1000 words.",
    )
    add(
        "Uses action verbs",
        any(re.search(r"\b" + verb + r"\b", lower) for verb in ACTION_VERBS),
        10,
        "Start bullet points with verbs like Built, Developed, Deployed.",
    )
    add(
        "Has measurable results",
        re.search(r"\d+\s*%|\d+\s*\+|\b\d{2,}\b", text),
        5,
        "Add numbers or percentages to show results.",
    )

    score = sum(item["weight"] for item in checks if item["passed"])
    return {"score": score, "checks": checks}


def keyword_gaps(resume_text, job_description, top_n=10):
    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#]{2,}\b",
        )
        matrix = vectorizer.fit_transform([job_description])
    except ValueError:
        return []

    terms = vectorizer.get_feature_names_out()
    weights = matrix.toarray()[0]
    ranked = sorted(zip(terms, weights), key=lambda pair: -pair[1])

    resume_lower = resume_text.lower()
    result = []
    for term, _ in ranked:
        if term in GENERIC_WORDS:
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
        if not re.search(pattern, resume_lower):
            result.append(term)
        if len(result) >= top_n:
            break
    return result