# Support Tickets API

A backend API for managing customer support tickets. Tickets are
automatically categorized and prioritized by a pluggable classifier.

## Features
- Full CRUD for tickets (FastAPI)
- Automatic classification (category and priority)
- Pydantic validation and type hints
- Automated tests with pytest

## Run locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```
Then open http://127.0.0.1:8000/docs

## Tests
```bash
pytest
```
## Run with Docker
```bash
docker compose up -d
```
Then open http://127.0.0.1:8000/docs (API + PostgreSQL, migrations run automatically).

Stop with `docker compose down` (data is kept in a volume).