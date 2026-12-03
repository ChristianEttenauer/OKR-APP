# OKR Tracker

A small Flask web application that supports the full OKR (Objectives and Key
Results) process and persists every entry to a database.

## Concepts

- **Cycle** — a time-boxed period (e.g. "Q3 2026") that objectives belong to.
  A cycle can be closed once it ends.
- **Objective** — a qualitative goal within a cycle (title, description, owner).
- **Key Result** — a measurable outcome that supports an objective (start
  value, target value, current value, unit). Progress is calculated
  automatically from these values.
- **Check-in** — a point-in-time update against a key result (new value,
  confidence level 1-10, note). Each check-in is stored so you can see the
  full history of how a key result evolved over the cycle.

Objective status and overall cycle progress are derived automatically from
their key results' progress and the confidence reported in the latest
check-ins (On Track / At Risk / Behind / Completed / Not Started).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

The app starts on http://localhost:5000. Data is stored in a SQLite database
at `instance/okr.db`, created automatically on first run.

Optionally load a sample cycle/objective/key result to explore the app:

```bash
python seed.py
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Project layout

```
app.py                  Flask app factory + entry point
extensions.py            SQLAlchemy instance
models.py                Cycle, Objective, KeyResult, CheckIn models
routes.py                All routes (dashboard, CRUD, check-ins)
templates/                Jinja2 templates (Bootstrap 5)
static/style.css          Custom styling
seed.py                   Sample data loader
tests/                    Pytest test suite
```
