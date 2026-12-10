import json
import re
from collections import Counter

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import models, schemas
from app.services import chat_service
from app.services.pdf_service import extract_pages_from_bytes, read_limited_upload
from app.utils.access_control import can_access_document
from app.utils.dependencies import get_current_user, get_db, require_roles

router = APIRouter(
    prefix="/api/ai-tools",
    tags=["AI Study & Faculty Tools"]
)


def _load_source_text(
    db: Session,
    document_id: int | None,
    text: str | None,
    current_user: models.User,
) -> tuple[str, str]:
    if document_id is not None:
        doc = db.query(models.CampusDocument).filter(
            models.CampusDocument.id == document_id
        ).first()
        if doc is None or not can_access_document(db, doc, current_user):
            raise HTTPException(status_code=404, detail="Document not found")
        return doc.title, doc.content

    if text and text.strip():
        return "Custom Study Material", text.strip()

    raise HTTPException(status_code=400, detail="Provide either document_id or text")


def _fallback_summary(title: str, content: str) -> str:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", content) if len(s.strip()) > 20]
    top = sentences[:6] if sentences else [content[:600]]
    bullets = "\n".join(f"• {s}" for s in top)
    return f"### Key Takeaways — {title}\n\n{bullets}"


def _fallback_quiz(title: str, content: str, num_q: int, mode: str) -> list[schemas.QuizQuestion]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", content) if len(s.strip()) > 25]
    if not sentences:
        sentences = [f"{title} covers fundamental concepts and campus guidelines."]

    questions: list[schemas.QuizQuestion] = []
    for idx in range(min(num_q, max(len(sentences), 1))):
        sent = sentences[idx % len(sentences)]
        words = [w for w in re.findall(r"[A-Za-z]{4,}", sent)]
        keyword = words[0] if words else "concept"
        if mode == "assignment":
            questions.append(
                schemas.QuizQuestion(
                    question=f"Q{idx + 1}. Explain in detail the concept related to '{keyword}' based on: \"{sent[:120]}...\"",
                    options=[],
                    correct_answer="Descriptive answer expected based on lecture notes.",
                    explanation=sent[:180],
                )
            )
        else:
            blanked = sent.replace(keyword, "______", 1) if keyword in sent else sent
            options = [keyword, "Algorithmic Overhead", "Static Partitioning", "Unbounded Cache"]
            questions.append(
                schemas.QuizQuestion(
                    question=f"Q{idx + 1}. Complete the statement from {title}: {blanked[:160]}",
                    options=options,
                    correct_answer=keyword,
                    explanation=f"From {title}: {sent[:150]}",
                )
            )
    return questions


@router.post("/summarize")
def summarize_material(
    req: schemas.AIToolsSummarizeRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    title, content = _load_source_text(db, req.document_id, req.text, current_user)
    excerpt = content[:6000]
    prompt = f"""
Summarize the following academic material titled "{title}" into crisp, well-structured student revision notes with bullet points, key definitions, and exam tips.

MATERIAL:
{excerpt}
"""
    try:
        summary = chat_service._generate_with_gemini(prompt)
    except Exception:
        summary = _fallback_summary(title, excerpt)

    return {"title": title, "summary": summary}


@router.post("/generate-quiz", response_model=schemas.AIToolsQuizResponse)
def generate_quiz_or_assignment(
    req: schemas.AIToolsQuizRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if req.document_id is not None:
        title, content = _load_source_text(db, req.document_id, None, current_user)
    elif req.topic and req.topic.strip():
        title = req.topic.strip()
        content = f"Topic: {title}. Generate conceptual and applied academic questions."
    else:
        raise HTTPException(status_code=400, detail="Select a document or enter a topic")

    excerpt = content[:6000]
    if req.mode == "assignment":
        prompt = f"""
Create {req.num_questions} descriptive university assignment questions from "{title}".
Return STRICT JSON ONLY as a list of objects with keys: "question", "options" (empty list []), "correct_answer" (brief rubric/expected key points), "explanation".

MATERIAL:
{excerpt}
"""
    else:
        prompt = f"""
Create {req.num_questions} multiple-choice quiz questions (MCQs) from "{title}".
Return STRICT JSON ONLY as a list of objects with keys: "question", "options" (4 strings), "correct_answer" (must match one option exactly), "explanation".

MATERIAL:
{excerpt}
"""

    questions: list[schemas.QuizQuestion] = []
    try:
        raw = chat_service._generate_with_gemini(prompt)
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        parsed = json.loads(match.group(0) if match else raw)
        for item in parsed[: req.num_questions]:
            questions.append(
                schemas.QuizQuestion(
                    question=str(item.get("question", "")),
                    options=[str(o) for o in item.get("options", [])],
                    correct_answer=item.get("correct_answer"),
                    explanation=item.get("explanation"),
                )
            )
    except Exception:
        questions = []

    if not questions:
        questions = _fallback_quiz(title, excerpt, req.num_questions, req.mode)

    return schemas.AIToolsQuizResponse(
        title=title,
        mode=req.mode,
        questions=questions,
    )


@router.post("/resume-match", response_model=schemas.ResumeMatchResponse)
async def match_resume(
    job_description: str = Form(..., min_length=10),
    resume_text: str | None = Form(None),
    resume_file: UploadFile | None = File(None),
    current_user=Depends(require_roles("student", "admin")),
):
    extracted_resume = (resume_text or "").strip()
    if resume_file is not None and resume_file.filename:
        raw = await read_limited_upload(resume_file)
        if raw:
            pages = extract_pages_from_bytes(raw, resume_file.filename)
            extracted_resume = "\n".join(text for _, text in pages)

    if not extracted_resume:
        raise HTTPException(status_code=400, detail="Upload a resume PDF/TXT or paste resume text.")

    prompt = f"""
Compare the student's resume with the job description below.
Return STRICT JSON ONLY with keys:
- "match_percentage": integer 0-100
- "summary": 2-sentence evaluation
- "matched_skills": list of up to 8 matched skills
- "missing_skills": list of up to 8 missing/recommended skills
- "recommendations": list of 3 actionable resume improvement tips

JOB DESCRIPTION:
{job_description[:3000]}

RESUME:
{extracted_resume[:4500]}
"""
    try:
        raw = chat_service._generate_with_gemini(prompt)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(match.group(0) if match else raw)
        return schemas.ResumeMatchResponse(
            match_percentage=max(0, min(100, int(data.get("match_percentage", 65)))),
            summary=str(data.get("summary", "Resume analyzed against target requirements.")),
            matched_skills=[str(s) for s in data.get("matched_skills", [])],
            missing_skills=[str(s) for s in data.get("missing_skills", [])],
            recommendations=[str(s) for s in data.get("recommendations", [])],
        )
    except Exception:
        jd_tokens = set(re.findall(r"[a-zA-Z0-9+#]{2,}", job_description.lower()))
        res_tokens = set(re.findall(r"[a-zA-Z0-9+#]{2,}", extracted_resume.lower()))
        stopwords = {"and", "the", "for", "with", "you", "are", "our", "will", "have", "that", "this", "from", "experience", "skills", "role", "looking"}
        jd_clean = {t for t in jd_tokens if t not in stopwords and len(t) > 2}
        matched = sorted(jd_clean & res_tokens)[:10]
        missing = sorted(jd_clean - res_tokens)[:8]
        pct = int(round((len(matched) / max(len(jd_clean), 1)) * 100))
        pct = max(15, min(95, pct + 20)) if matched else 25
        return schemas.ResumeMatchResponse(
            match_percentage=pct,
            summary=f"Matched {len(matched)} key requirements from the job description.",
            matched_skills=matched or ["General Academic Background"],
            missing_skills=missing,
            recommendations=[
                "Highlight projects and internships matching the missing technical skills above.",
                "Quantify your impact with measurable metrics (e.g. accuracy, latency, users).",
                "Tailor your skills summary section directly to the job keywords.",
            ],
        )


@router.get("/doubt-heatmap")
def get_student_doubt_heatmap(
    db: Session = Depends(get_db),
    staff=Depends(require_roles("faculty", "admin")),
):
    """Aggregate student chatbot doubts by intent, subject/notes, and recurring topics."""
    user_msgs = db.query(models.ChatMessage).filter(models.ChatMessage.role == "user").all()
    assistant_msgs = db.query(models.ChatMessage).filter(models.ChatMessage.role == "assistant").all()

    intent_counts = Counter(m.intent or "general" for m in user_msgs)
    doc_hits: Counter[str] = Counter()

    for m in assistant_msgs:
        if not m.sources_json:
            continue
        try:
            srcs = json.loads(m.sources_json)
            for src in srcs:
                if src.get("source_type") in {"note", "document"}:
                    label = src.get("category") or src.get("question") or "General Notes"
                    page = src.get("page_number")
                    key = f"{src.get('question', label)} (Page {page})" if page else str(label)
                    doc_hits[key] += 1
        except Exception:
            continue

    # Topic keyword hotspots from user questions
    topic_keywords: Counter[str] = Counter()
    ignore = {"what", "when", "where", "which", "about", "please", "tell", "college", "cdgi", "this", "that", "with", "from", "have", "does", "kya", "hai", "meri"}
    for m in user_msgs:
        for w in re.findall(r"[a-zA-Z]{4,}", m.content.lower()):
            if w not in ignore:
                topic_keywords[w] += 1

    return {
        "total_student_questions": len(user_msgs),
        "intent_heatmap": [
            {"topic": k, "count": v}
            for k, v in intent_counts.most_common(10)
        ],
        "document_hotspots": [
            {"source": k, "count": v}
            for k, v in doc_hits.most_common(10)
        ],
        "keyword_hotspots": [
            {"keyword": k, "count": v}
            for k, v in topic_keywords.most_common(12)
        ],
    }
