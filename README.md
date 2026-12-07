# PharmaLens - Pharmaceutical Information Discovery Platform

## Overview

PharmaLens is a Python-based pharmaceutical information discovery and data collection project. It collects publicly available medicine label information from DailyMed, extracts structured information from SPL (Structured Product Labeling) XML documents, and stores extracted records in a SQLite database.

The project focuses on pharmaceutical data collection, extraction, classification, storage, and data quality handling.

## Implemented Features

- DailyMed medicine label discovery through its public API.
- Generic medicine name-based searches.
- Paginated retrieval of medicine labels.
- Bounded retries for failed API requests.
- SPL XML retrieval and structured data extraction.
- Classification of human, animal, and review-required records.
- SQLite database storage using SQLAlchemy.
- Duplicate record detection using content-based hashing.
- Crawl run tracking and error logging.
- Configurable request delays and retry limits.
- Medicine label metadata and source information storage.

## Technology Stack

- Python
- SQLite
- SQLAlchemy
- Pydantic
- HTTPX
- BeautifulSoup
- lxml
- FastAPI (dependency included; API implementation is not complete)
- Playwright (dependency included; browser-based crawling is not complete)
- Pytest

## Project Structure

```text
PharmaLens/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── crawler/
│   │   ├── database/
│   │   ├── extraction/
│   │   ├── services/
│   │   └── config.py
│   └── requirements.txt
├── data/
├── docs/
├── frontend/
├── .gitignore
└── README.md
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/deepanshi0512/PharmaLens.git
cd PharmaLens
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r backend/requirements.txt
```

### 4. Initialize the database

Use the database initialization and source-seeding modules in `backend/app/database/`.

### 5. Run the DailyMed pipeline

```powershell
cd backend
$env:PYTHONPATH = (Get-Location).Path
python -m app.crawler.run_pipeline
```

The current pipeline example searches selected generic medicines and processes their available labels.

## Data Source

DailyMed – U.S. National Library of Medicine

https://dailymed.nlm.nih.gov/

The project uses publicly available DailyMed medicine label information.

## Current Implementation Scope

The current implementation primarily covers the Python backend, DailyMed data collection, SPL XML extraction, classification, and SQLite storage.

The React frontend, complete FastAPI search interface, CDSCO integration, and browser-based Playwright crawling are not yet implemented.

## Disclaimer

PharmaLens is an educational data engineering project. It is intended for pharmaceutical information discovery and software development purposes only.

It is not a clinical decision-support system and must not be used for diagnosis, prescribing, or individual treatment decisions.

## Author

Deepanshi Bansal
