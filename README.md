# 🎯 AI Resume Matcher

AI-powered resume parsing, job matching, and gap analysis. Parses resumes (PDF/DOCX/TXT), scores candidates against job descriptions using multi-factor matching, and generates personalized improvement recommendations.

## Architecture

```
Resume (PDF/DOCX/TXT)        Job Description (JSON)
        ↓                            ↓
┌──────────────┐            ┌──────────────────┐
│ ResumeParser │            │  JobDescription  │
│ (regex + LLM)│            │  (structured)    │
└──────┬───────┘            └────────┬─────────┘
       ↓                             ↓
┌─────────────────────────────────────────────┐
│            ResumeMatcher                     │
│  Skills (40%) + Experience (25%)            │
│  + Education (15%) + Keywords (20%)         │
└──────────────────┬──────────────────────────┘
                   ↓
┌─────────────────────────────────────────────┐
│            GapAnalyzer                       │
│  Strengths | Gaps | Action Items            │
│  Interview Questions | Summary              │
└─────────────────────────────────────────────┘
```

## Features

- **Resume Parsing** — Extract name, email, skills, experience, education from PDF/DOCX/TXT
- **Multi-Factor Scoring** — Skills (40%), Experience (25%), Education (15%), Keywords (20%)
- **Fuzzy Skill Matching** — Handles aliases (JS→JavaScript, ML→Machine Learning)
- **Candidate Ranking** — Rank multiple candidates for a position
- **Gap Analysis** — Detailed breakdown with action items
- **Interview Questions** — Auto-generated based on candidate gaps
- **LLM Enhancement** — Optional GPT-powered parsing for higher accuracy
- **REST API** — Parse, match, rank, and analyze via endpoints

## Quick Start

```bash
git clone https://github.com/Farman0306/ai-resume-matcher.git
cd ai-resume-matcher
pip install -r requirements.txt

# Run Streamlit UI
streamlit run app.py

# Or run API
uvicorn api.main:app --reload

# Or test with demo notebook
cd notebooks && jupyter notebook demo.ipynb
```

## Streamlit UI

The app includes a full interactive UI with three modes:

- **Single Match** — Paste a resume + define a job → get instant scoring & gap analysis
- **Rank Candidates** — Compare multiple resumes against one job → ranked leaderboard
- **Browse Samples** — Explore the 4 dummy resumes and 3 job descriptions

![Streamlit UI](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)

## Usage

```python
from src.parser import ResumeParser
from src.matcher import ResumeMatcher, JobDescription
from src.analyzer import GapAnalyzer

# Parse resume
parser = ResumeParser()
resume = parser.parse("data/resumes/sarah_chen.txt")

# Define job
job = JobDescription(
    title="Senior AI Engineer",
    required_skills=["Python", "LangChain", "PyTorch", "AWS"],
    min_experience_years=5,
    education_required="Master's",
)

# Match
matcher = ResumeMatcher()
result = matcher.match(resume, job)
print(f"Score: {result.overall_score:.1%}")
print(f"Matched: {result.matched_skills}")
print(f"Missing: {result.missing_skills}")

# Gap Analysis
analyzer = GapAnalyzer()
analysis = analyzer.analyze(resume, job, result)
print(analysis.action_items)
```

## Sample Data

Includes 4 dummy resumes and 3 job descriptions for testing:

| Resume | Profile |
|--------|---------|
| Sarah Chen | Senior AI Engineer, 6 years, Stanford MS |
| James Rodriguez | Full Stack Dev, 4 years, UT Austin BS |
| Priya Sharma | ML Engineer, 3 years, IIT Bombay MTech |
| Michael Thompson | DevOps Engineer, 5 years, UW BS |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/parse` | Parse resume text |
| POST | `/parse/file` | Parse uploaded file |
| POST | `/match` | Match resume to job |
| POST | `/rank` | Rank multiple candidates |
| POST | `/analyze` | Full gap analysis |

## Project Structure

```
ai-resume-matcher/
├── src/
│   ├── parser/      # Resume parsing (PDF, DOCX, TXT, LLM)
│   ├── matcher/     # Multi-factor scoring engine
│   └── analyzer/    # Gap analysis & recommendations
├── api/             # FastAPI endpoints
├── data/
│   ├── resumes/     # 4 sample resumes
│   └── jobs/        # 3 sample job descriptions
├── notebooks/       # Interactive demo
└── tests/           # Unit tests
```

## License

MIT
