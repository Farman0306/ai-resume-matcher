"""
Streamlit UI for the AI Resume Matcher.
Run: streamlit run app.py
"""

import sys
import json
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from src.parser import ResumeParser
from src.matcher import ResumeMatcher, JobDescription
from src.analyzer import GapAnalyzer

# ─── Page Config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="AI Resume Matcher",
    page_icon="🎯",
    layout="wide",
)

# ─── Init ─────────────────────────────────────────────────────────────────────

parser = ResumeParser()
matcher = ResumeMatcher()
analyzer = GapAnalyzer()


def parse_resume_text(text: str):
    return parser.parse_text(text)


# ─── Sidebar ──────────────────────────────────────────────────────────────────

st.sidebar.title("🎯 AI Resume Matcher")
st.sidebar.markdown("---")

mode = st.sidebar.radio(
    "Mode",
    ["Single Match", "Rank Candidates", "Browse Samples"],
    index=0,
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Scoring Weights:**\n"
    "- Skills: 40%\n"
    "- Experience: 25%\n"
    "- Education: 15%\n"
    "- Keywords: 20%"
)

# ─── Helper Functions ─────────────────────────────────────────────────────────


def display_match_result(result, resume_name="Candidate"):
    """Display match result with visual indicators."""
    score = result.overall_score

    # Color based on score
    if score >= 0.75:
        color = "🟢"
        label = "Strong Fit"
    elif score >= 0.50:
        color = "🟡"
        label = "Moderate Fit"
    else:
        color = "🔴"
        label = "Weak Fit"

    st.markdown(f"### {color} {resume_name} — {score:.0%} ({label})")

    # Score breakdown
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Skills", f"{result.skill_score:.0%}")
    col2.metric("Experience", f"{result.experience_score:.0%}")
    col3.metric("Education", f"{result.education_score:.0%}")
    col4.metric("Keywords", f"{result.keyword_score:.0%}")

    # Skills
    col_a, col_b = st.columns(2)
    with col_a:
        if result.matched_skills:
            st.markdown("**✅ Matched Skills:**")
            st.write(", ".join(result.matched_skills))
    with col_b:
        if result.missing_skills:
            st.markdown("**❌ Missing Skills:**")
            st.write(", ".join(result.missing_skills))

    # Strengths & Gaps
    if result.strengths:
        st.markdown("**💪 Strengths:**")
        for s in result.strengths:
            st.write(f"- {s}")

    if result.recommendations:
        st.markdown("**💡 Recommendations:**")
        for r in result.recommendations:
            st.write(f"- {r}")


def display_gap_analysis(analysis):
    """Display detailed gap analysis."""
    st.markdown(f"### 📊 Gap Analysis: {analysis.candidate_name}")
    st.markdown(f"**Overall Fit:** {analysis.overall_fit} ({analysis.match_score:.0%})")

    if analysis.summary:
        st.info(analysis.summary)

    # Action items
    if analysis.action_items:
        st.markdown("#### 🎯 Action Items")
        for item in analysis.action_items:
            st.write(f"- {item}")

    # Interview questions
    if analysis.interview_questions:
        st.markdown("#### ❓ Suggested Interview Questions")
        for q in analysis.interview_questions:
            st.write(f"- {q}")


def load_sample_resumes():
    """Load sample resumes from data directory."""
    resume_dir = Path("data/resumes")
    resumes = {}
    if resume_dir.exists():
        for f in resume_dir.glob("*.txt"):
            resumes[f.stem.replace("_", " ").title()] = f.read_text()
    return resumes


def load_sample_jobs():
    """Load sample jobs."""
    job_file = Path("data/jobs/sample_jobs.json")
    if job_file.exists():
        with open(job_file) as f:
            return json.load(f)
    return []


# ─── Main Content ─────────────────────────────────────────────────────────────

if mode == "Single Match":
    st.title("🎯 Resume ↔ Job Matcher")
    st.markdown("Paste a resume and job description to see how well they match.")

    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("#### 📄 Resume")
        resume_input = st.text_area(
            "Paste resume text",
            height=300,
            placeholder="Paste the full resume text here...",
        )

    with col_right:
        st.markdown("#### 💼 Job Description")
        job_title = st.text_input("Job Title", "Senior AI Engineer")
        job_company = st.text_input("Company", "TechCorp")
        required_skills = st.text_input(
            "Required Skills (comma-separated)",
            "Python, LangChain, PyTorch, AWS, Docker",
        )
        preferred_skills = st.text_input(
            "Preferred Skills (comma-separated)",
            "LangGraph, Kubernetes, MLflow",
        )
        min_exp = st.number_input("Min Experience (years)", 0, 20, 5)
        education = st.selectbox(
            "Education Required",
            ["", "Bachelor's", "Master's", "PhD"],
            index=2,
        )
        job_description = st.text_area(
            "Job Description",
            height=100,
            placeholder="Full job description text...",
        )

    if st.button("🔍 Match", type="primary", use_container_width=True):
        if not resume_input.strip():
            st.error("Please paste a resume.")
        else:
            resume = parse_resume_text(resume_input)
            job = JobDescription(
                title=job_title,
                company=job_company,
                description=job_description,
                required_skills=[s.strip() for s in required_skills.split(",") if s.strip()],
                preferred_skills=[s.strip() for s in preferred_skills.split(",") if s.strip()],
                min_experience_years=min_exp,
                education_required=education,
            )

            result = matcher.match(resume, job)

            st.markdown("---")
            display_match_result(result, resume.name or "Candidate")

            # Gap analysis
            st.markdown("---")
            analysis = analyzer.analyze(resume, job, result)
            display_gap_analysis(analysis)

            # Parsed data expander
            with st.expander("🔎 Parsed Resume Data"):
                st.json(resume.to_dict())


elif mode == "Rank Candidates":
    st.title("🏆 Rank Multiple Candidates")
    st.markdown("Compare multiple resumes against one job description.")

    # Job definition
    st.markdown("#### 💼 Job Description")
    sample_jobs = load_sample_jobs()
    job_options = ["Custom"] + [j["title"] for j in sample_jobs]
    selected_job = st.selectbox("Select a job", job_options)

    if selected_job != "Custom" and sample_jobs:
        job_data = next(j for j in sample_jobs if j["title"] == selected_job)
        job = JobDescription(**job_data)
        st.success(f"**{job.title}** @ {job.company} | Required: {', '.join(job.required_skills)}")
    else:
        job_title = st.text_input("Job Title", "ML Engineer", key="rank_title")
        req_skills = st.text_input("Required Skills", "Python, PyTorch, AWS", key="rank_req")
        job = JobDescription(
            title=job_title,
            required_skills=[s.strip() for s in req_skills.split(",") if s.strip()],
            min_experience_years=3,
        )

    st.markdown("---")
    st.markdown("#### 📄 Resumes")

    # Load samples or paste
    sample_resumes = load_sample_resumes()
    use_samples = st.checkbox("Use sample resumes", value=True)

    if use_samples and sample_resumes:
        selected_names = st.multiselect(
            "Select candidates",
            list(sample_resumes.keys()),
            default=list(sample_resumes.keys()),
        )
        resume_texts = [sample_resumes[name] for name in selected_names]
    else:
        num_resumes = st.number_input("Number of resumes", 2, 10, 3)
        resume_texts = []
        for i in range(num_resumes):
            text = st.text_area(f"Resume {i+1}", height=150, key=f"resume_{i}")
            if text.strip():
                resume_texts.append(text)

    if st.button("🏆 Rank Candidates", type="primary", use_container_width=True):
        if not resume_texts:
            st.error("Add at least one resume.")
        else:
            resumes = [parse_resume_text(text) for text in resume_texts]
            ranked = matcher.rank_resumes(resumes, job)

            st.markdown("---")
            st.markdown(f"### Rankings for: {job.title}")

            for i, (resume, result) in enumerate(ranked, 1):
                medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else f"#{i}"
                with st.expander(
                    f"{medal} {resume.name or f'Candidate {i}'} — {result.overall_score:.0%}",
                    expanded=(i <= 2),
                ):
                    display_match_result(result, resume.name)


elif mode == "Browse Samples":
    st.title("📁 Sample Data Browser")

    tab1, tab2 = st.tabs(["📄 Resumes", "💼 Jobs"])

    with tab1:
        sample_resumes = load_sample_resumes()
        if sample_resumes:
            selected = st.selectbox("Select Resume", list(sample_resumes.keys()))
            resume = parse_resume_text(sample_resumes[selected])

            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Name:** {resume.name}")
                st.markdown(f"**Email:** {resume.email}")
                st.markdown(f"**Experience:** {resume.total_years_experience:.0f} years")
                st.markdown(f"**Education:** {resume.education[0].degree if resume.education else 'N/A'}")
            with col2:
                st.markdown(f"**Skills ({len(resume.skills)}):**")
                st.write(", ".join(resume.skills))
                if resume.certifications:
                    st.markdown(f"**Certifications:** {', '.join(resume.certifications)}")

            with st.expander("Raw Text"):
                st.text(sample_resumes[selected])

            with st.expander("Parsed JSON"):
                st.json(resume.to_dict())
        else:
            st.warning("No sample resumes found in data/resumes/")

    with tab2:
        sample_jobs = load_sample_jobs()
        if sample_jobs:
            for job_data in sample_jobs:
                with st.expander(f"💼 {job_data['title']} @ {job_data['company']}"):
                    st.markdown(f"**Required:** {', '.join(job_data['required_skills'])}")
                    st.markdown(f"**Preferred:** {', '.join(job_data['preferred_skills'])}")
                    st.markdown(f"**Experience:** {job_data['min_experience_years']}+ years")
                    st.markdown(f"**Education:** {job_data['education_required']}")
                    st.markdown(f"**Description:** {job_data['description']}")
        else:
            st.warning("No sample jobs found in data/jobs/")

# ─── Footer ──────────────────────────────────────────────────────────────────

st.sidebar.markdown("---")
st.sidebar.markdown("Built with ❤️ using Streamlit")
st.sidebar.markdown("[GitHub](https://github.com/Farman0306/ai-resume-matcher)")
