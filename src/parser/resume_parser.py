"""
Resume Parser — extracts structured data from resumes (PDF, DOCX, TXT).
Outputs: name, email, skills, experience, education, certifications.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class Experience:
    """Work experience entry."""
    title: str
    company: str
    duration: str = ""
    description: str = ""
    years: float = 0.0


@dataclass
class Education:
    """Education entry."""
    degree: str
    institution: str
    year: str = ""
    field: str = ""


@dataclass
class ParsedResume:
    """Structured resume data."""
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    summary: str = ""
    skills: List[str] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    total_years_experience: float = 0.0
    raw_text: str = ""

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "location": self.location,
            "summary": self.summary,
            "skills": self.skills,
            "experience": [
                {"title": e.title, "company": e.company, "duration": e.duration,
                 "description": e.description, "years": e.years}
                for e in self.experience
            ],
            "education": [
                {"degree": e.degree, "institution": e.institution,
                 "year": e.year, "field": e.field}
                for e in self.education
            ],
            "certifications": self.certifications,
            "languages": self.languages,
            "total_years_experience": self.total_years_experience,
        }


class ResumeParser:
    """
    Parses resumes using regex heuristics + optional LLM extraction.

    Supports:
      - Plain text (.txt)
      - PDF (.pdf) via pdfplumber
      - DOCX (.docx) via python-docx
      - JSON (pre-structured)
    """

    def __init__(self, use_llm: bool = False, llm_fn=None):
        self.use_llm = use_llm
        self.llm_fn = llm_fn

    def parse(self, file_path: str) -> ParsedResume:
        """Parse a resume file into structured data."""
        path = Path(file_path)
        text = self._extract_text(path)

        if self.use_llm and self.llm_fn:
            return self._parse_with_llm(text)

        return self._parse_with_regex(text)

    def parse_text(self, text: str) -> ParsedResume:
        """Parse raw resume text."""
        if self.use_llm and self.llm_fn:
            return self._parse_with_llm(text)
        return self._parse_with_regex(text)

    def _extract_text(self, path: Path) -> str:
        """Extract text from various file formats."""
        suffix = path.suffix.lower()

        if suffix == ".txt":
            return path.read_text(encoding="utf-8")

        elif suffix == ".pdf":
            try:
                import pdfplumber
                with pdfplumber.open(path) as pdf:
                    return "\n".join(
                        page.extract_text() or "" for page in pdf.pages
                    )
            except ImportError:
                logger.warning("pdfplumber not installed, reading as text")
                return path.read_text(encoding="utf-8", errors="ignore")

        elif suffix == ".docx":
            try:
                from docx import Document
                doc = Document(str(path))
                return "\n".join(para.text for para in doc.paragraphs)
            except ImportError:
                logger.warning("python-docx not installed")
                return ""

        elif suffix == ".json":
            data = json.loads(path.read_text())
            return data.get("raw_text", json.dumps(data))

        else:
            return path.read_text(encoding="utf-8", errors="ignore")

    def _parse_with_regex(self, text: str) -> ParsedResume:
        """Parse resume using regex patterns."""
        resume = ParsedResume(raw_text=text)

        # Email
        email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
        if email_match:
            resume.email = email_match.group()

        # Phone
        phone_match = re.search(r'[\+]?[\d\s\-\(\)]{10,15}', text)
        if phone_match:
            resume.phone = phone_match.group().strip()

        # Name (usually first line or first non-empty line)
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        if lines:
            # First line that looks like a name (no special chars, 2-4 words)
            for line in lines[:5]:
                if re.match(r'^[A-Z][a-z]+ [A-Z][a-z]+', line) and len(line.split()) <= 4:
                    resume.name = line
                    break

        # Skills — look for skills section
        skills_section = self._extract_section(text, ["skills", "technical skills", "technologies", "tools"])
        if skills_section:
            # Split by common delimiters
            skills = re.split(r'[,|•·\n;]', skills_section)
            resume.skills = [s.strip() for s in skills if s.strip() and len(s.strip()) < 50]

        # Experience
        exp_section = self._extract_section(text, ["experience", "work experience", "employment"])
        if exp_section:
            resume.experience = self._parse_experience(exp_section)

        # Education
        edu_section = self._extract_section(text, ["education", "academic"])
        if edu_section:
            resume.education = self._parse_education(edu_section)

        # Certifications
        cert_section = self._extract_section(text, ["certifications", "certificates", "credentials"])
        if cert_section:
            certs = [l.strip() for l in cert_section.split('\n') if l.strip()]
            resume.certifications = certs[:10]

        # Calculate total experience
        resume.total_years_experience = sum(e.years for e in resume.experience)

        # Summary
        summary_section = self._extract_section(text, ["summary", "objective", "about", "profile"])
        if summary_section:
            resume.summary = summary_section[:500]

        return resume

    def _extract_section(self, text: str, headers: List[str]) -> str:
        """Extract a section from resume text by header keywords."""
        lines = text.split('\n')
        section_lines = []
        in_section = False

        section_headers = [
            "skills", "technical skills", "technologies", "experience",
            "work experience", "education", "certifications", "certificates",
            "projects", "summary", "objective", "about", "profile",
            "employment", "languages", "interests", "references", "tools",
        ]

        for line in lines:
            line_lower = line.strip().lower().rstrip(':')

            if any(h in line_lower for h in headers) and len(line.strip()) < 50:
                in_section = True
                continue

            if in_section:
                # Check if we hit another section header
                if any(h == line_lower for h in section_headers) and len(line.strip()) < 50:
                    break
                section_lines.append(line)

        return '\n'.join(section_lines).strip()

    def _parse_experience(self, text: str) -> List[Experience]:
        """Parse experience section into structured entries."""
        experiences = []
        lines = text.split('\n')

        current = None
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Look for year patterns (2020-2023, 2020-Present)
            year_match = re.search(r'(20\d{2})\s*[-–]\s*(20\d{2}|[Pp]resent|[Cc]urrent)', line)

            if year_match:
                if current:
                    experiences.append(current)

                start_year = int(year_match.group(1))
                end = year_match.group(2)
                end_year = 2026 if end.lower() in ['present', 'current'] else int(end)
                years = end_year - start_year

                # Title and company often on same line or adjacent
                title_text = line[:year_match.start()].strip().rstrip('|–-').strip()
                parts = re.split(r'\s*[|@at]\s*', title_text, maxsplit=1)

                current = Experience(
                    title=parts[0] if parts else "",
                    company=parts[1] if len(parts) > 1 else "",
                    duration=year_match.group(),
                    years=float(years),
                )
            elif current:
                current.description += line + " "

        if current:
            experiences.append(current)

        return experiences

    def _parse_education(self, text: str) -> List[Education]:
        """Parse education section."""
        educations = []
        lines = [l.strip() for l in text.split('\n') if l.strip()]

        for line in lines:
            # Look for degree keywords
            degree_match = re.search(
                r'(B\.?S\.?|M\.?S\.?|Ph\.?D|Bachelor|Master|MBA|B\.Tech|M\.Tech)',
                line, re.IGNORECASE
            )
            if degree_match:
                year_match = re.search(r'20\d{2}', line)
                educations.append(Education(
                    degree=line,
                    institution="",
                    year=year_match.group() if year_match else "",
                ))

        return educations

    def _parse_with_llm(self, text: str) -> ParsedResume:
        """Parse resume using LLM for higher accuracy."""
        prompt = f"""Extract structured information from this resume. Return JSON with:
- name, email, phone, location, summary
- skills (list of strings)
- experience (list of {{title, company, duration, years}})
- education (list of {{degree, institution, year, field}})
- certifications (list of strings)
- total_years_experience (number)

Resume:
---
{text[:3000]}
---

Return ONLY valid JSON:"""

        response = self.llm_fn(prompt)

        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                resume = ParsedResume(raw_text=text)
                resume.name = data.get("name", "")
                resume.email = data.get("email", "")
                resume.phone = data.get("phone", "")
                resume.location = data.get("location", "")
                resume.summary = data.get("summary", "")
                resume.skills = data.get("skills", [])
                resume.certifications = data.get("certifications", [])
                resume.total_years_experience = data.get("total_years_experience", 0)

                for exp in data.get("experience", []):
                    resume.experience.append(Experience(
                        title=exp.get("title", ""),
                        company=exp.get("company", ""),
                        duration=exp.get("duration", ""),
                        years=exp.get("years", 0),
                    ))

                for edu in data.get("education", []):
                    resume.education.append(Education(
                        degree=edu.get("degree", ""),
                        institution=edu.get("institution", ""),
                        year=edu.get("year", ""),
                        field=edu.get("field", ""),
                    ))

                return resume
        except (json.JSONDecodeError, Exception) as e:
            logger.error(f"LLM parse failed: {e}")

        # Fallback to regex
        return self._parse_with_regex(text)
