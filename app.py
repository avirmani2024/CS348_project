"""
CS348 — Community Event Scheduler
Stage 1: Flask + SQLite hello-world entry; Stage 2: full CRUD + filtered report.
"""
import os
import sqlite3
from contextlib import closing
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "community_events.db"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-cs348-change-me")

_BEGIN_MODES = {"DEFERRED", "IMMEDIATE", "EXCLUSIVE"}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@contextmanager
def transaction(db: sqlite3.Connection, begin_mode: str = "IMMEDIATE"):
    """
    Explicit transaction helper for Stage 3 discussion.
    BEGIN IMMEDIATE grabs a write lock early to reduce lost-update races.
    """
    mode = begin_mode.upper()
    if mode not in _BEGIN_MODES:
        raise ValueError(f"Unsupported begin mode: {begin_mode}")

    db.execute(f"BEGIN {mode}")
    try:
        yield
    except Exception:
        db.rollback()
        raise
    else:
        db.commit()


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with closing(sqlite3.connect(DATABASE)) as conn:
        conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        cur = conn.execute("SELECT COUNT(*) AS c FROM events")
        if cur.fetchone()[0] == 0:
            conn.executescript((BASE_DIR / "seed.sql").read_text(encoding="utf-8"))
        conn.commit()


@app.cli.command("init-db")
def init_db_command():
    """Load schema and seed data."""
    init_db()
    print("Initialized", DATABASE)


@app.route("/")
def hello():
    """Stage 1-style entry page."""
    return render_template("hello.html", today=date.today().isoformat())


def _organizer_ids_for_event(event_id: int) -> list[int]:
    rows = get_db().execute(
        "SELECT volunteer_id FROM event_organizers WHERE event_id = ? ORDER BY volunteer_id",
        (event_id,),
    ).fetchall()
    return [r["volunteer_id"] for r in rows]


@app.route("/events")
def events_list():
    db = get_db()
    rows = db.execute(
        """
        SELECT e.id, e.title, e.event_date, e.duration_minutes, e.description,
               v.name AS venue_name, c.name AS category_name
        FROM events e
        JOIN venues v ON v.id = e.venue_id
        JOIN categories c ON c.id = e.category_id
        ORDER BY e.event_date, e.title
        """
    ).fetchall()
    venues = db.execute("SELECT id, name FROM venues ORDER BY name").fetchall()
    categories = db.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
    volunteers = db.execute("SELECT id, name FROM volunteers ORDER BY name").fetchall()
    return render_template(
        "events.html",
        events=rows,
        venues=venues,
        categories=categories,
        volunteers=volunteers,
        organizer_map={e["id"]: _organizer_ids_for_event(e["id"]) for e in rows},
    )


@app.route("/events", methods=["POST"])
def events_create():
    title = request.form.get("title", "").strip()
    event_date = request.form.get("event_date", "").strip()
    duration = request.form.get("duration_minutes", "60")
    description = request.form.get("description", "").strip()
    venue_id = request.form.get("venue_id")
    category_id = request.form.get("category_id")
    org_ids = request.form.getlist("organizer_ids")

    if not title or not event_date or not venue_id or not category_id:
        flash("Title, date, venue, and category are required.")
        return redirect(url_for("events_list"))

    try:
        duration_minutes = int(duration)
    except ValueError:
        duration_minutes = 60

    db = get_db()
    with transaction(db, "IMMEDIATE"):
        cur = db.execute(
            """
            INSERT INTO events (title, event_date, duration_minutes, description, venue_id, category_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, event_date, duration_minutes, description or None, int(venue_id), int(category_id)),
        )
        event_id = cur.lastrowid
        for vid in org_ids:
            try:
                db.execute(
                    "INSERT INTO event_organizers (event_id, volunteer_id) VALUES (?, ?)",
                    (event_id, int(vid)),
                )
            except (ValueError, sqlite3.IntegrityError):
                continue
    flash("Event created.")
    return redirect(url_for("events_list"))


@app.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
def events_edit(event_id: int):
    db = get_db()
    row = db.execute(
        """
        SELECT e.*, v.name AS venue_name, c.name AS category_name
        FROM events e
        JOIN venues v ON v.id = e.venue_id
        JOIN categories c ON c.id = e.category_id
        WHERE e.id = ?
        """,
        (event_id,),
    ).fetchone()
    if row is None:
        flash("Event not found.")
        return redirect(url_for("events_list"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        event_date = request.form.get("event_date", "").strip()
        duration = request.form.get("duration_minutes", "60")
        description = request.form.get("description", "").strip()
        venue_id = request.form.get("venue_id")
        category_id = request.form.get("category_id")
        org_ids = request.form.getlist("organizer_ids")

        if not title or not event_date or not venue_id or not category_id:
            flash("Title, date, venue, and category are required.")
            return redirect(url_for("events_edit", event_id=event_id))

        try:
            duration_minutes = int(duration)
        except ValueError:
            duration_minutes = row["duration_minutes"]

        with transaction(db, "IMMEDIATE"):
            db.execute(
                """
                UPDATE events
                SET title = ?, event_date = ?, duration_minutes = ?, description = ?,
                    venue_id = ?, category_id = ?
                WHERE id = ?
                """,
                (
                    title,
                    event_date,
                    duration_minutes,
                    description or None,
                    int(venue_id),
                    int(category_id),
                    event_id,
                ),
            )
            db.execute("DELETE FROM event_organizers WHERE event_id = ?", (event_id,))
            for vid in org_ids:
                try:
                    db.execute(
                        "INSERT INTO event_organizers (event_id, volunteer_id) VALUES (?, ?)",
                        (event_id, int(vid)),
                    )
                except (ValueError, sqlite3.IntegrityError):
                    continue
        flash("Event updated.")
        return redirect(url_for("events_list"))

    venues = db.execute("SELECT id, name FROM venues ORDER BY name").fetchall()
    categories = db.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
    volunteers = db.execute("SELECT id, name FROM volunteers ORDER BY name").fetchall()
    return render_template(
        "event_edit.html",
        event=row,
        venues=venues,
        categories=categories,
        volunteers=volunteers,
        selected_organizers=_organizer_ids_for_event(event_id),
    )


@app.route("/events/<int:event_id>/delete", methods=["POST"])
def events_delete(event_id: int):
    db = get_db()
    with transaction(db, "IMMEDIATE"):
        db.execute("DELETE FROM events WHERE id = ?", (event_id,))
    flash("Event deleted.")
    return redirect(url_for("events_list"))


@app.route("/report")
def report():
    """Requirement 2: filter by date range, venue, category — stats from DB."""
    db = get_db()
    venues = db.execute("SELECT id, name FROM venues ORDER BY name").fetchall()
    categories = db.execute("SELECT id, name FROM categories ORDER BY name").fetchall()

    start = request.args.get("start_date", "").strip()
    end = request.args.get("end_date", "").strip()
    venue_id = request.args.get("venue_id", "").strip()
    category_id = request.args.get("category_id", "").strip()

    rows = []
    stats = None

    if start and end:
        where = "e.event_date >= ? AND e.event_date <= ?"
        params: list = [start, end]

        if venue_id.isdigit():
            where += " AND e.venue_id = ?"
            params.append(int(venue_id))
        if category_id.isdigit():
            where += " AND e.category_id = ?"
            params.append(int(category_id))

        sql = f"""
            SELECT e.id, e.title, e.event_date, e.duration_minutes,
                   v.name AS venue_name, c.name AS category_name,
                   (SELECT COUNT(*) FROM event_organizers eo WHERE eo.event_id = e.id) AS organizer_count
            FROM events e
            JOIN venues v ON v.id = e.venue_id
            JOIN categories c ON c.id = e.category_id
            WHERE {where}
            ORDER BY e.event_date, e.title
        """
        rows = db.execute(sql, params).fetchall()

        if rows:
            n = len(rows)
            total_dur = sum(r["duration_minutes"] for r in rows)
            total_org = sum(r["organizer_count"] for r in rows)
            stats = {
                "count": n,
                "avg_duration": round(total_dur / n, 2),
                "avg_organizers": round(total_org / n, 2),
            }
        else:
            stats = {"count": 0, "avg_duration": None, "avg_organizers": None}

    return render_template(
        "report.html",
        venues=venues,
        categories=categories,
        rows=rows,
        stats=stats,
        filters={
            "start_date": start,
            "end_date": end,
            "venue_id": venue_id,
            "category_id": category_id,
        },
    )


_ROW_CAP = 200


@app.route("/database")
def database_view():
    """Read-only view of all tables for demos and verifying CRUD (debug or SHOW_DATABASE=1)."""
    allowed = app.debug or os.environ.get("SHOW_DATABASE", "").lower() in (
        "1",
        "true",
        "yes",
    )
    if not allowed:
        abort(404)

    db = get_db()
    table_rows = db.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
        "ORDER BY name"
    ).fetchall()
    tables_out = []
    for tr in table_rows:
        tname = tr["name"]
        n = db.execute(f'SELECT COUNT(*) AS c FROM "{tname}"').fetchone()["c"]
        col_info = db.execute(f'PRAGMA table_info("{tname}")').fetchall()
        columns = [ci[1] for ci in col_info]
        rows = db.execute(f'SELECT * FROM "{tname}" LIMIT ?', (_ROW_CAP + 1,)).fetchall()
        truncated = len(rows) > _ROW_CAP
        rows = rows[:_ROW_CAP]
        tables_out.append(
            {
                "name": tname,
                "count": n,
                "columns": columns,
                "rows": [dict(r) for r in rows],
                "truncated": truncated,
            }
        )
    return render_template(
        "database.html",
        db_path=str(DATABASE.resolve()),
        tables=tables_out,
        row_cap=_ROW_CAP,
    )


# Ensure DB exists when running via `python app.py`
with app.app_context():
    if not DATABASE.exists():
        init_db()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
