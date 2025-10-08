# Court-Data-Fetcher-Judgement-Downloader
Small web app (Flask) that lets a user enter Case Type, Case Number and Year (Indian courts), fetches case details, and downloads judgments/orders and cause lists where available.

## Features

- Simple UI form: Case Type, Case Number, Year, and Adapter selection.
- Modular scrapers/adapters for Indian courts (default: eCourts central endpoint).
- Parses and displays:
  - Parties’ names
  - Filing date
  - Next hearing date
  - Case status
- Downloads judgments/orders as PDFs.
- Stores each query and raw response in SQLite database (`queries` table).
- Cause list downloader (for courts that provide daily cause lists).
- Graceful error handling for invalid cases or missing data.

---

## Repository contents

- `app.py` — Flask server + endpoints (UI + API)  
- `scrapers.py` — Modular scrapers/adapters and downloader helpers  
- `templates/index.html` — Simple UI  
- `requirements.txt` — Python dependencies  
- `demo_instructions.md` — How to record ≤5 min demo  
- `data.db` — SQLite DB (created on first run)  

---

## Setup

1. Clone the repository:
```bash
git clone <your-repo-url>
cd court-data-fetcher
