# CS348 Community Event Scheduler — Project Overview

This repository is a small **web application for scheduling and reporting on community events**. It was built for a CS348-style assignment in two stages: a minimal Flask entry point, then full database-backed CRUD and a filtered analytics report.

---

## Purpose

The app lets someone:

- **Browse and manage events** tied to venues, categories, and volunteer organizers.
- **Run a report** over a chosen date range, optionally narrowed by venue and category, with summary statistics computed in the database layer.

Persistence is **SQLite** (`community_events.db`). The UI is server-rendered HTML via **Flask** templates.

---

## Tech Stack

| Piece | Role |
|--------|------|
| **Python 3** | Application language |
| **Flask 3.x** | Web framework, routing, forms, flashes |
| **SQLite** | Embedded relational database |
| **Jinja2** (via Flask) | HTML templates |

Dependencies are listed in `requirements.txt` (currently `flask>=3.0.0`).

---

## Repository Layout

| Path | Description |
|------|-------------|
| `app.py` | Main Flask application: DB helpers, all routes, CLI `init-db` |
| `schema.sql` | Table definitions, foreign keys, indexes |
| `seed.sql` | Sample categories, venues, volunteers, events, organizers |
| `community_events.db` | SQLite file (created automatically if missing) |
| `templates/` | Jinja templates (`base.html`, `hello.html`, `events.html`, `event_edit.html`, `report.html`) |
| `requirements.txt` | Python packages |
| `AI_USAGE.txt` | Course/assignment note on tool usage (if applicable) |

---

## Data Model

The relational schema models community scheduling with normalization and referential integrity (`PRAGMA foreign_keys = ON`).

- **`categories`** — Event types (e.g. Workshop, Social). Unique `name`.
- **`venues`** — Places events are held (`name`, optional `address`).
- **`volunteers`** — People who can organize events (`name`, unique `email`).
- **`events`** — Core entity: `title`, `event_date` (ISO `YYYY-MM-DD`), `duration_minutes`, optional `description`, `venue_id`, `category_id`. Foreign keys to `venues` and `categories`.
- **`event_organizers`** — Many-to-many link between events and volunteer organizers; composite primary key `(event_id, volunteer_id)`, with `ON DELETE CASCADE` from both sides.

Indexes on `events` support filtering by date, venue, and category for reports and listing.

---

## Application Behavior

### Database lifecycle

- **`get_db()`** attaches a SQLite connection to Flask’s `g` for the request; rows are dict-like (`sqlite3.Row`).
- **`init_db()`** runs `schema.sql`, then if `events` is empty, runs `seed.sql`.
- On startup (`python app.py`), if the database file does not exist, `init_db()` runs inside an app context.
- **CLI:** `flask --app app init-db` initializes or re-runs schema/seed logic (see `init_db()` for empty-events seeding behavior).

### Routes

| URL | Method(s) | Function |
|-----|-----------|----------|
| `/` | GET | Simple “hello” landing with today’s date (`hello.html`) |
| `/events` | GET | Lists all events with venue/category names; shows organizer links via `event_organizers` |
| `/events` | POST | Creates an event; optional multi-select organizer IDs; validates required fields |
| `/events/<id>/edit` | GET, POST | Edit form; POST updates event and replaces organizer set |
| `/events/<id>/delete` | POST | Deletes an event (organizer rows handled by FK cascade if configured in SQLite) |
| `/report` | GET | Query-string filters: `start_date`, `end_date`, optional `venue_id`, `category_id`; lists matching events with per-row organizer count; aggregates **count**, **average duration**, **average organizers** when the date range returns rows |

Flashes communicate success and validation errors. `SECRET_KEY` comes from `FLASK_SECRET_KEY` or a dev default.

---

## Templates (UI)

- **`base.html`** — Shared layout (other pages extend it).
- **`hello.html`** — Stage-1 style entry.
- **`events.html`** — List + create form; links to edit/delete.
- **`event_edit.html`** — Edit existing event and organizers.
- **`report.html`** — Filter form and results table with optional summary stats.

---

## How to Run

1. Create a virtual environment (recommended), then install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Start the app:

   ```bash
   python app.py
   ```

   Default debug server listens on port **5000**.

3. Open a browser to `http://127.0.0.1:5000/`. Use `/events` for CRUD and `/report` for filtered reporting.

For production or coursework submission, set a strong `FLASK_SECRET_KEY` and avoid relying on Flask’s development server.

---

## Assignment Context (Inferred)

- **Stage 1:** Flask + SQLite hello-world entry (`/`).
- **Stage 2:** Full **CRUD on `events`**, related tables, and **Requirement 2**-style **report** with date range plus optional venue/category filters and DB-derived statistics.

This document is a high-level map of the project; implementation details live in `app.py`, `schema.sql`, and the `templates/` directory.
