"""
Gap Analyzer — detailed analysis with LLM-powered suggestions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from src.parser.resume_parser import ParsedResume
from src.matcher.matcher import JobDescription, MatchResult

logger = logging.getLogger(__name__)


@dataclass
class GapAnalysis:
    """Detailed gap analysis between resume and job."""
    candidate_name: str
    job_title: str
    overall_fit: str  # "Strong", "Moderate", "Weak"
    match_score: float
    skill_analysis: Dict
    experience_analysis: Dict
    education_analysis: Dict
    action_items: List[str]
    interview_questions: List[str] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> Dict:
        return {
            "candidate_name": self.candidate_name,
            "job_title": self.job_title,
            "overall_fit": self.overall_fit,
            "match_score": round(self.match_score, 3),
            "skill_analysis": self.skill_analysis,
            "experience_analysis": self.experience_analysis,
            "education_analysis": self.education_analysis,
            "action_items": self.action_items,
            "interview_questions": self.interview_questions,
            "summary": self.summary,
        }


class GapAnalyzer:
    """
    Provides detailed gap analysis and personalized improvement plan.
    Optionally uses LLM for richer insights.
    """

    def __init__(self, llm_fn: Optional[Callable] = None):
        self.llm_fn = llm_fn

    def analyze(
        self,
        resume: ParsedResume,
        job: JobDescription,
        match_result: MatchResult,
    ) -> GapAnalysis:
        """Generate comprehensive gap analysis."""

        # Determine fit level
        if match_result.overall_score >= 0.75:
            fit = "Strong"
        elif match_result.overall_score >= 0.50:
            fit = "Moderate"
        else:
            fit = "Weak"

        # Skill analysis
        skill_analysis = {
            "matched": match_result.matched_skills,
            "missing_required": match_result.missing_skills,
            "candidate_extra": [
                s for s in resume.skills
                if s.lower() not in [m.lower() for m in match_result.matched_skills]
            ][:10],
            "match_rate": f"{match_result.skill_score * 100:.0f}%",
        }

        # Experience analysis
        experience_analysis = {
            "candidate_years": resume.total_years_experience,
            "required_years": job.min_experience_years,
            "meets_requirement": resume.total_years_experience >= job.min_experience_years,
            "relevant_roles": [
                e.title for e in resume.experience
                if any(
                    skill.lower() in e.description.lower() or skill.lower() in e.title.lower()
                    for skill in job.required_skills[:3]
                )
            ],
        }

        # Education analysis
        education_analysis = {
            "candidate_education": [e.degree for e in resume.education],
            "required": job.education_required or "Not specified",
            "meets_requirement": match_result.education_score >= 0.8,
        }

        # Action items
        action_items = self._generate_action_items(resume, job, match_result)

        # Interview questions (for hiring managers)
        interview_questions = self._suggest_interview_questions(resume, job, match_result)

        # Summary
        summary = self._generate_summary(resume, job, match_result, fit)

        return GapAnalysis(
            candidate_name=resume.name or "Unknown",
            job_title=job.title,
            overall_fit=fit,
            match_score=match_result.overall_score,
            skill_analysis=skill_analysis,
            experience_analysis=experience_analysis,
            education_analysis=education_analysis,
            action_items=action_items,
            interview_questions=interview_questions,
            summary=summary,
        )

    def _generate_action_items(
        self, resume: ParsedResume, job: JobDescription, match: MatchResult
    ) -> List[str]:
        """Generate prioritized action items."""
        actions = []

        # Priority 1: Missing required skills
        if match.missing_skills:
            for skill in match.missing_skills[:3]:
                actions.append(f"🔴 Learn {skill} (required for this role)")

        # Priority 2: Experience gap
        if resume.total_years_experience < job.min_experience_years:
            actions.append(
                f"🟡 Gain {job.min_experience_years - resume.total_years_experience:.0f} "
                f"more years of relevant experience"
            )

        # Priority 3: Nice-to-haves
        if job.preferred_skills:
            unmatched_preferred = [
                s for s in job.preferred_skills
                if s.lower() not in [m.lower() for m in match.matched_skills]
            ]
            if unmatched_preferred:
                actions.append(f"🟢 Consider learning: {', '.join(unmatched_preferred[:3])}")

        # Priority 4: Resume improvements
        if not resume.summary:
            actions.append("📝 Add a professional summary targeting this role")
        if not resume.certifications:
            actions.append("📜 Obtain relevant certifications")

        return actions

    def _suggest_interview_questions(
        self, resume: ParsedResume, job: JobDescription, match: MatchResult
    ) -> List[str]:
        """Suggest interview questions based on gaps."""
        questions = []

        if match.missing_skills:
            questions.append(
                f"How would you approach tasks requiring {match.missing_skills[0]}?"
            )

        if resume.total_years_experience < job.min_experience_years:
            questions.append(
                "Can you describe a project where you took on responsibilities "
                "beyond your experience level?"
            )

        if match.matched_skills:
            questions.append(
                f"Tell me about a challenging project using {match.matched_skills[0]}."
            )

        questions.append("What motivates you to apply for this role?")

        return questions[:5]

    def _generate_summary(
        self, resume: ParsedResume, job: JobDescription,
        match: MatchResult, fit: str,
    ) -> str:
        """Generate human-readable summary."""
        name = resume.name or "The candidate"

        if self.llm_fn:
            prompt = f"""Write a 2-3 sentence assessment of this candidate for the role.

Candidate: {name}
Role: {job.title} at {job.company}
Score: {match.overall_score:.0%}
Matched skills: {', '.join(match.matched_skills[:5])}
Missing skills: {', '.join(match.missing_skills[:3])}
Experience: {resume.total_years_experience:.0f} years (required: {job.min_experience_years:.0f})

Write a concise, professional assessment:"""
            try:
                return self.llm_fn(prompt)
            except:
                pass

        # Fallback static summary
        parts = [f"{name} is a {fit.lower()} fit for the {job.title} role"]
        parts.append(f"({match.overall_score:.0%} match).")

        if match.matched_skills:
            parts.append(f"Key strengths: {', '.join(match.matched_skills[:3])}.")

        if match.missing_skills:
            parts.append(f"Gaps: {', '.join(match.missing_skills[:2])}.")

        return " ".join(parts)
