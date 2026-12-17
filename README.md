# Tender Watch Agent

AI-powered monitoring of Pakistani government tenders: collect, extract, score, notify.

## Status
Day 1 of 10: project foundation (configuration, logging, CLI). The features below are planned.

## Planned features
- Tender collection from federal and Punjab portals
- PDF text extraction with OCR fallback
- Structured LLM extraction and relevance scoring
- Telegram/email digests, deadline reminders, Streamlit dashboard

## Setup (Windows PowerShell, Python 3.11+)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

## Usage
```powershell
tender-watch --help
tender-watch check
```

## Quality checks
```powershell
ruff check .
ruff format --check .
mypy
pytest
```