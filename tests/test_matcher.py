"""Tests for resume parser and matcher."""

import pytest
from src.parser import ResumeParser, ParsedResume
from src.matcher import ResumeMatcher, JobDescription


SAMPLE_RESUME = """
John Doe
john.doe@email.com | +1-555-1234 | New York, NY

Summary
Software engineer with 5 years of experience in Python and machine learning.

Skills
Python, PyTorch, TensorFlow, Docker, AWS, FastAPI, SQL, Git

Experience
Senior Engineer | BigTech Corp | 2021-Present
- Built ML pipelines processing 10M records daily
- Led team of 4 engineers

ML Engineer | StartupAI | 2019-2021
- Developed NLP models for text classification
- Deployed models on AWS

Education
M.S. Computer Science, MIT, 2019
B.S. Computer Science, NYU, 2017
"""


class TestResumeParser:
    def setup_method(self):
        self.parser = ResumeParser()

    def test_parse_email(self):
        result = self.parser.parse_text(SAMPLE_RESUME)
        assert result.email == "john.doe@email.com"

    def test_parse_name(self):
        result = self.parser.parse_text(SAMPLE_RESUME)
        assert result.name == "John Doe"

    def test_parse_skills(self):
        result = self.parser.parse_text(SAMPLE_RESUME)
        assert len(result.skills) > 0
        skills_lower = [s.lower() for s in result.skills]
        assert "python" in skills_lower

    def test_parse_experience(self):
        result = self.parser.parse_text(SAMPLE_RESUME)
        assert len(result.experience) >= 1
        assert result.total_years_experience > 0


class TestResumeMatcher:
    def setup_method(self):
        self.matcher = ResumeMatcher()
        self.resume = ParsedResume(
            name="John Doe",
            skills=["Python", "PyTorch", "Docker", "AWS", "FastAPI"],
            total_years_experience=5,
        )
        from src.parser.resume_parser import Experience, Education
        self.resume.experience = [
            Experience(title="Senior Engineer", company="BigTech", years=3),
            Experience(title="ML Engineer", company="Startup", years=2),
        ]
        self.resume.education = [
            Education(degree="M.S. Computer Science", institution="MIT", year="2019"),
        ]

    def test_high_match(self):
        job = JobDescription(
            title="ML Engineer",
            required_skills=["Python", "PyTorch", "Docker", "AWS"],
            min_experience_years=3,
            education_required="Master's",
        )
        result = self.matcher.match(self.resume, job)
        assert result.overall_score > 0.7

    def test_low_match(self):
        job = JobDescription(
            title="iOS Developer",
            required_skills=["Swift", "Objective-C", "Xcode", "UIKit"],
            min_experience_years=5,
            education_required="Bachelor's",
        )
        result = self.matcher.match(self.resume, job)
        assert result.overall_score < 0.5

    def test_missing_skills(self):
        job = JobDescription(
            title="DevOps",
            required_skills=["Kubernetes", "Terraform", "Go"],
        )
        result = self.matcher.match(self.resume, job)
        assert len(result.missing_skills) > 0

    def test_rank_resumes(self):
        resume2 = ParsedResume(
            name="Jane",
            skills=["JavaScript", "React"],
            total_years_experience=2,
        )
        job = JobDescription(
            title="ML Engineer",
            required_skills=["Python", "PyTorch"],
            min_experience_years=3,
        )
        ranked = self.matcher.rank_resumes([self.resume, resume2], job)
        assert ranked[0][0].name == "John Doe"
