"""
mixxx_db_init.py
================
Creates a Mixxx-compatible mixxxdb.sqlite file from scratch if one does not
exist yet.  The schema mirrors the official Mixxx schema up to revision 40
(Mixxx 2.5.x) so Mixxx itself can open the file without running any
migration.

Only the tables actually used by the companion / main API are strictly
required (settings, track_locations, library, Playlists, PlaylistTracks),
but we create the full base set so Mixxx recognises the DB as valid.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


# Latest schema version we emulate
_SCHEMA_VERSION = 40

# ── SQL statements (based on Mixxx res/schema.xml revisions 1-40) ─────────────

_CREATE_TABLES = """
-- ============================
-- rev 1 — base schema
-- ============================

CREATE TABLE IF NOT EXISTS settings (
    name  TEXT UNIQUE NOT NULL,
    value TEXT,
    locked  INTEGER DEFAULT 0,
    hidden  INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS track_locations (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    location  VARCHAR(512) UNIQUE,
    filename  VARCHAR(512),
    directory VARCHAR(512),
    filesize  INTEGER,
    fs_deleted         INTEGER,
    needs_verification INTEGER
);

CREATE TABLE IF NOT EXISTS LibraryHashes (
    directory_path    VARCHAR(256) PRIMARY KEY,
    hash              INTEGER,
    directory_deleted INTEGER,
    needs_verification INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS library (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    artist           VARCHAR(64),
    title            VARCHAR(64),
    album            VARCHAR(64),
    year             VARCHAR(16),
    genre            VARCHAR(64),
    tracknumber      VARCHAR(3),
    location         INTEGER REFERENCES track_locations(id),
    comment          VARCHAR(256),
    url              VARCHAR(256),
    duration         FLOAT,
    bitrate          INTEGER,
    samplerate       INTEGER,
    cuepoint         INTEGER,
    bpm              FLOAT,
    wavesummaryhex   BLOB,
    channels         INTEGER,
    datetime_added   DEFAULT CURRENT_TIMESTAMP,
    mixxx_deleted    INTEGER,
    played           INTEGER,
    -- rev 2
    header_parsed    INTEGER DEFAULT 0,
    -- rev 4
    filetype         VARCHAR(8) DEFAULT '?',
    -- rev 6
    replaygain       FLOAT DEFAULT 0,
    -- rev 7
    timesplayed      INTEGER DEFAULT 0,
    rating           INTEGER DEFAULT 0,
    key              VARCHAR(8) DEFAULT '',
    -- rev 12
    beats            BLOB,
    beats_version    TEXT,
    -- rev 14
    composer         VARCHAR(64) DEFAULT '',
    -- rev 17
    bpm_lock         INTEGER DEFAULT 0,
    beats_sub_version TEXT DEFAULT '',
    -- rev 18
    keys             BLOB,
    keys_version     TEXT,
    keys_sub_version TEXT,
    -- rev 19
    key_id           INTEGER DEFAULT 0,
    -- rev 21
    grouping         TEXT DEFAULT '',
    album_artist     TEXT DEFAULT '',
    -- rev 24
    coverart_source   INTEGER DEFAULT 0,
    coverart_type     INTEGER DEFAULT 0,
    coverart_location TEXT DEFAULT '',
    coverart_hash     INTEGER DEFAULT 0,
    -- rev 25
    replaygain_peak  REAL DEFAULT -1.0,
    -- rev 26
    tracktotal       TEXT DEFAULT '//',
    -- rev 31
    color            INTEGER,
    -- rev 33
    coverart_color   INTEGER,
    coverart_digest  BLOB,
    -- rev 35
    last_played_at   DATETIME DEFAULT NULL,
    -- rev 37
    source_synchronized_ms INTEGER DEFAULT NULL,
    -- rev 40
    tuning_frequency_hz FLOAT DEFAULT 0.0
);

CREATE TABLE IF NOT EXISTS Playlists (
    id            INTEGER PRIMARY KEY,
    name          VARCHAR(48),
    position      INTEGER,
    hidden        INTEGER DEFAULT 0 NOT NULL,
    date_created  DATETIME,
    date_modified DATETIME,
    -- rev 10
    locked        INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS PlaylistTracks (
    id          INTEGER PRIMARY KEY,
    playlist_id INTEGER REFERENCES Playlists(id),
    track_id    INTEGER REFERENCES library(id),
    position    INTEGER,
    -- rev 15
    pl_datetime_added DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS cues (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id INTEGER NOT NULL REFERENCES library(id),
    type     INTEGER DEFAULT 0 NOT NULL,
    position INTEGER DEFAULT -1 NOT NULL,
    length   INTEGER DEFAULT 0 NOT NULL,
    hotcue   INTEGER DEFAULT -1 NOT NULL,
    label    TEXT DEFAULT '' NOT NULL,
    -- rev 27
    color    INTEGER DEFAULT 4294901760 NOT NULL
);

CREATE TABLE IF NOT EXISTS crates (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  VARCHAR(48) UNIQUE NOT NULL,
    count INTEGER DEFAULT 0,
    show  INTEGER DEFAULT 1,
    -- rev 10
    locked INTEGER DEFAULT 0,
    -- rev 20
    autodj_source INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS crate_tracks (
    crate_id INTEGER NOT NULL REFERENCES crates(id),
    track_id INTEGER NOT NULL REFERENCES library(id),
    UNIQUE (crate_id, track_id)
);

CREATE TABLE IF NOT EXISTS directories (
    directory TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS track_analysis (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id    INTEGER NOT NULL REFERENCES track_locations(id),
    type        VARCHAR(512),
    description VARCHAR(1024),
    version     VARCHAR(512),
    created     DEFAULT CURRENT_TIMESTAMP,
    data_checksum VARCHAR(512)
);

-- ============================
-- indexes (rev 34)
-- ============================

CREATE INDEX IF NOT EXISTS idx_PlaylistTracks_playlist_id_track_id
    ON PlaylistTracks (playlist_id, track_id);
CREATE INDEX IF NOT EXISTS idx_PlaylistTracks_track_id
    ON PlaylistTracks (track_id);
CREATE INDEX IF NOT EXISTS idx_crate_tracks_track_id
    ON crate_tracks (track_id);
CREATE INDEX IF NOT EXISTS track_analysis_track_id_index
    ON track_analysis (track_id);
"""

# Auto DJ is always playlist id=1 in Mixxx
_SEED_AUTO_DJ = """
INSERT OR IGNORE INTO Playlists (id, name, position, hidden, date_created, date_modified, locked)
VALUES (1, 'Auto DJ', 0, 1, datetime('now'), datetime('now'), 0);
"""

_SET_SCHEMA_VERSION = """
INSERT OR REPLACE INTO settings (name, value) VALUES ('mixxx.db.version', ?);
"""


def ensure_mixxx_db(db_path: str | Path) -> bool:
    """
    If *db_path* does not exist, create it with the full Mixxx-compatible
    schema (up to rev 40) and seed the Auto DJ playlist (id=1).

    Returns True if the file was created, False if it already existed.
    """
    path = Path(db_path)
    if path.exists():
        return False

    # Make sure parent directories exist
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path))
    try:
        conn.executescript(_CREATE_TABLES)
        conn.execute(_SET_SCHEMA_VERSION, (str(_SCHEMA_VERSION),))
        conn.executescript(_SEED_AUTO_DJ)
        conn.commit()
    finally:
        conn.close()

    return True
