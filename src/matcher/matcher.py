"""
Job-Resume Matcher — semantic matching with multi-factor scoring.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.parser.resume_parser import ParsedResume

logger = logging.getLogger(__name__)


@dataclass
class JobDescription:
    """Structured job description."""
    title: str
    company: str = ""
    description: str = ""
    required_skills: List[str] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    min_experience_years: float = 0.0
    education_required: str = ""
    location: str = ""
    salary_range: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "company": self.company,
            "description": self.description,
            "required_skills": self.required_skills,
            "preferred_skills": self.preferred_skills,
            "min_experience_years": self.min_experience_years,
            "education_required": self.education_required,
            "location": self.location,
        }


@dataclass
class MatchResult:
    """Result of matching a resume against a job."""
    overall_score: float  # 0.0 to 1.0
    skill_score: float
    experience_score: float
    education_score: float
    keyword_score: float
    matched_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "overall_score": round(self.overall_score, 3),
            "skill_score": round(self.skill_score, 3),
            "experience_score": round(self.experience_score, 3),
            "education_score": round(self.education_score, 3),
            "keyword_score": round(self.keyword_score, 3),
            "matched_skills": self.matched_skills,
            "missing_skills": self.missing_skills,
            "strengths": self.strengths,
            "gaps": self.gaps,
            "recommendations": self.recommendations,
        }


class ResumeMatcher:
    """
    Multi-factor resume-job matching engine.

    Scoring factors:
      - Skill match (40%): Required + preferred skills overlap
      - Experience (25%): Years of experience vs requirement
      - Education (15%): Degree level match
      - Keywords (20%): Semantic keyword overlap with job description
    """

    WEIGHTS = {
        "skills": 0.40,
        "experience": 0.25,
        "education": 0.15,
        "keywords": 0.20,
    }

    # Skill aliases for fuzzy matching
    SKILL_ALIASES = {
        "js": "javascript",
        "ts": "typescript",
        "py": "python",
        "ml": "machine learning",
        "dl": "deep learning",
        "nlp": "natural language processing",
        "cv": "computer vision",
        "aws": "amazon web services",
        "gcp": "google cloud platform",
        "k8s": "kubernetes",
        "postgres": "postgresql",
        "react.js": "react",
        "node.js": "nodejs",
        "vue.js": "vue",
    }

    EDUCATION_LEVELS = {
        "phd": 5,
        "ph.d": 5,
        "doctorate": 5,
        "master": 4,
        "m.s": 4,
        "m.tech": 4,
        "mba": 4,
        "bachelor": 3,
        "b.s": 3,
        "b.tech": 3,
        "associate": 2,
        "diploma": 1,
    }

    def match(self, resume: ParsedResume, job: JobDescription) -> MatchResult:
        """
        Match a resume against a job description.

        Returns:
            MatchResult with detailed scoring breakdown
        """
        skill_score, matched, missing = self._score_skills(resume, job)
        experience_score = self._score_experience(resume, job)
        education_score = self._score_education(resume, job)
        keyword_score = self._score_keywords(resume, job)

        overall = (
            self.WEIGHTS["skills"] * skill_score +
            self.WEIGHTS["experience"] * experience_score +
            self.WEIGHTS["education"] * education_score +
            self.WEIGHTS["keywords"] * keyword_score
        )

        # Generate insights
        strengths = self._identify_strengths(resume, job, matched)
        gaps = self._identify_gaps(resume, job, missing)
        recommendations = self._generate_recommendations(resume, job, missing, gaps)

        return MatchResult(
            overall_score=overall,
            skill_score=skill_score,
            experience_score=experience_score,
            education_score=education_score,
            keyword_score=keyword_score,
            matched_skills=matched,
            missing_skills=missing,
            strengths=strengths,
            gaps=gaps,
            recommendations=recommendations,
        )

    def rank_resumes(
        self, resumes: List[ParsedResume], job: JobDescription
    ) -> List[Tuple[ParsedResume, MatchResult]]:
        """Rank multiple resumes against a job, best first."""
        results = [(r, self.match(r, job)) for r in resumes]
        results.sort(key=lambda x: x[1].overall_score, reverse=True)
        return results

    def _normalize_skill(self, skill: str) -> str:
        """Normalize a skill name for comparison."""
        s = skill.lower().strip()
        return self.SKILL_ALIASES.get(s, s)

    def _score_skills(
        self, resume: ParsedResume, job: JobDescription
    ) -> Tuple[float, List[str], List[str]]:
        """Score skill match."""
        resume_skills = {self._normalize_skill(s) for s in resume.skills}

        # Also extract skills from experience descriptions
        for exp in resume.experience:
            words = exp.description.lower().split()
            for skill in job.required_skills + job.preferred_skills:
                if self._normalize_skill(skill) in exp.description.lower():
                    resume_skills.add(self._normalize_skill(skill))

        required = {self._normalize_skill(s) for s in job.required_skills}
        preferred = {self._normalize_skill(s) for s in job.preferred_skills}

        # Fuzzy matching
        matched_required = []
        matched_preferred = []

        for req_skill in required:
            for res_skill in resume_skills:
                if req_skill in res_skill or res_skill in req_skill:
                    matched_required.append(req_skill)
                    break

        for pref_skill in preferred:
            for res_skill in resume_skills:
                if pref_skill in res_skill or res_skill in pref_skill:
                    matched_preferred.append(pref_skill)
                    break

        # Score: 70% weight on required, 30% on preferred
        req_score = len(matched_required) / max(len(required), 1)
        pref_score = len(matched_preferred) / max(len(preferred), 1)
        score = 0.7 * req_score + 0.3 * pref_score

        matched = matched_required + matched_preferred
        missing = [s for s in required if s not in matched_required]

        return min(1.0, score), matched, missing

    def _score_experience(self, resume: ParsedResume, job: JobDescription) -> float:
        """Score experience match."""
        if job.min_experience_years <= 0:
            return 0.8  # No requirement = neutral score

        candidate_years = resume.total_years_experience

        if candidate_years >= job.min_experience_years:
            # Bonus for exceeding, capped at 1.0
            return min(1.0, 0.8 + 0.2 * (candidate_years / job.min_experience_years))
        else:
            # Proportional score if under
            return candidate_years / job.min_experience_years

    def _score_education(self, resume: ParsedResume, job: JobDescription) -> float:
        """Score education match."""
        if not job.education_required:
            return 0.8

        required_level = 0
        for key, level in self.EDUCATION_LEVELS.items():
            if key in job.education_required.lower():
                required_level = max(required_level, level)

        candidate_level = 0
        for edu in resume.education:
            for key, level in self.EDUCATION_LEVELS.items():
                if key in edu.degree.lower():
                    candidate_level = max(candidate_level, level)

        if candidate_level >= required_level:
            return 1.0
        elif candidate_level > 0:
            return candidate_level / required_level
        return 0.3  # Some baseline

    def _score_keywords(self, resume: ParsedResume, job: JobDescription) -> float:
        """Score keyword overlap between resume and job description."""
        if not job.description:
            return 0.5

        # Extract meaningful keywords from job description
        job_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', job.description.lower()))
        # Remove common stop words
        stop_words = {'the', 'and', 'for', 'are', 'with', 'you', 'will', 'have',
                      'this', 'that', 'from', 'our', 'can', 'about', 'your', 'all',
                      'has', 'been', 'was', 'were', 'they', 'their', 'what', 'who'}
        job_words -= stop_words

        # Resume text keywords
        resume_text = resume.raw_text or " ".join(resume.skills)
        resume_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', resume_text.lower()))

        if not job_words:
            return 0.5

        overlap = len(job_words & resume_words)
        return min(1.0, overlap / (len(job_words) * 0.3))  # Expect ~30% overlap

    def _identify_strengths(
        self, resume: ParsedResume, job: JobDescription, matched: List[str]
    ) -> List[str]:
        """Identify candidate strengths."""
        strengths = []
        if len(matched) > len(job.required_skills) * 0.7:
            strengths.append(f"Strong skill match ({len(matched)} relevant skills)")
        if resume.total_years_experience >= job.min_experience_years * 1.5:
            strengths.append(f"Extensive experience ({resume.total_years_experience:.0f} years)")
        if resume.certifications:
            strengths.append(f"Has {len(resume.certifications)} certification(s)")
        if len(resume.experience) >= 3:
            strengths.append("Diverse work history")
        return strengths

    def _identify_gaps(
        self, resume: ParsedResume, job: JobDescription, missing: List[str]
    ) -> List[str]:
        """Identify gaps."""
        gaps = []
        if missing:
            gaps.append(f"Missing required skills: {', '.join(missing[:5])}")
        if resume.total_years_experience < job.min_experience_years:
            diff = job.min_experience_years - resume.total_years_experience
            gaps.append(f"Needs {diff:.0f} more years of experience")
        return gaps

    def _generate_recommendations(
        self, resume: ParsedResume, job: JobDescription,
        missing: List[str], gaps: List[str],
    ) -> List[str]:
        """Generate improvement recommendations."""
        recs = []
        if missing:
            recs.append(f"Consider learning: {', '.join(missing[:3])}")
        if not resume.certifications and job.required_skills:
            recs.append("Add relevant certifications to strengthen profile")
        if not resume.summary:
            recs.append("Add a professional summary tailored to this role")
        if resume.total_years_experience < job.min_experience_years:
            recs.append("Highlight relevant project experience to compensate for years gap")
        return recs
