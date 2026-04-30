"""
FastAPI application for the AI Resume Matcher.
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
import tempfile, os

from src.parser import ResumeParser, ParsedResume
from src.matcher import ResumeMatcher, JobDescription, MatchResult
from src.analyzer import GapAnalyzer

app = FastAPI(
    title="AI Resume Matcher",
    description="AI-powered resume parsing, job matching, and gap analysis",
    version="1.0.0",
)

parser = ResumeParser()
matcher = ResumeMatcher()
analyzer = GapAnalyzer()


# ─── Models ───────────────────────────────────────────────────────────────────

class JobRequest(BaseModel):
    title: str
    company: str = ""
    description: str = ""
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    min_experience_years: float = 0
    education_required: str = ""


class MatchRequest(BaseModel):
    resume_text: str
    job: JobRequest


class RankRequest(BaseModel):
    resumes: List[str]  # List of resume texts
    job: JobRequest


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.post("/parse")
def parse_resume_text(text: str = ""):
    """Parse resume text into structured data."""
    if not text:
        raise HTTPException(400, "Resume text required")
    result = parser.parse_text(text)
    return result.to_dict()


@app.post("/parse/file")
async def parse_resume_file(file: UploadFile = File(...)):
    """Parse uploaded resume file."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{file.filename}") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = parser.parse(tmp_path)
        return result.to_dict()
    finally:
        os.unlink(tmp_path)


@app.post("/match")
def match_resume(req: MatchRequest):
    """Match a resume against a job description."""
    resume = parser.parse_text(req.resume_text)
    job = JobDescription(**req.job.model_dump())
    result = matcher.match(resume, job)
    return {
        "candidate": resume.name,
        "job": job.title,
        "match": result.to_dict(),
    }


@app.post("/rank")
def rank_resumes(req: RankRequest):
    """Rank multiple resumes against a job."""
    resumes = [parser.parse_text(text) for text in req.resumes]
    job = JobDescription(**req.job.model_dump())
    ranked = matcher.rank_resumes(resumes, job)
    return {
        "job": job.title,
        "rankings": [
            {
                "rank": i + 1,
                "candidate": r.name or f"Candidate {i+1}",
                "score": round(m.overall_score, 3),
                "matched_skills": m.matched_skills,
                "missing_skills": m.missing_skills,
            }
            for i, (r, m) in enumerate(ranked)
        ],
    }


@app.post("/analyze")
def analyze_gap(req: MatchRequest):
    """Full gap analysis between resume and job."""
    resume = parser.parse_text(req.resume_text)
    job = JobDescription(**req.job.model_dump())
    match_result = matcher.match(resume, job)
    analysis = analyzer.analyze(resume, job, match_result)
    return analysis.to_dict()


@app.get("/health")
def health():
    return {"status": "healthy"}
