from setuptools import setup, find_packages

setup(
    name="ai-resume-matcher",
    version="1.0.0",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "openai>=1.30.0",
        "pdfplumber>=0.11.0",
        "python-docx>=1.1.0",
        "fastapi>=0.111.0",
        "uvicorn[standard]>=0.30.0",
        "pydantic>=2.7.0",
        "python-multipart>=0.0.9",
        "python-dotenv>=1.0.0",
        "pyyaml>=6.0.0",
        "streamlit>=1.35.0",
    ],
)
