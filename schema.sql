-- CS348 Community Event Scheduler — relational schema (Stage 2)
-- Primary keys and foreign keys as required for Stage 2.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS venues (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL,
    address TEXT
);

CREATE TABLE IF NOT EXISTS volunteers (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

-- Main entity for Requirement 1 (CRUD on this table).
CREATE TABLE IF NOT EXISTS events (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    title             TEXT NOT NULL,
    event_date        TEXT NOT NULL,  -- ISO date YYYY-MM-DD
    duration_minutes  INTEGER NOT NULL DEFAULT 60,
    description       TEXT,
    venue_id          INTEGER NOT NULL,
    category_id       INTEGER NOT NULL,
    FOREIGN KEY (venue_id)    REFERENCES venues(id),
    FOREIGN KEY (category_id) REFERENCES categories(id)
);

-- Supporting table: organizers per event (many-to-many).
CREATE TABLE IF NOT EXISTS event_organizers (
    event_id      INTEGER NOT NULL,
    volunteer_id  INTEGER NOT NULL,
    PRIMARY KEY (event_id, volunteer_id),
    FOREIGN KEY (event_id)     REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (volunteer_id) REFERENCES volunteers(id) ON DELETE CASCADE
);

-- Helpful indexes for reports and lookups (expand in Stage 3 demo).
CREATE INDEX IF NOT EXISTS idx_events_date ON events(event_date);
CREATE INDEX IF NOT EXISTS idx_events_venue ON events(venue_id);
CREATE INDEX IF NOT EXISTS idx_events_category ON events(category_id);
