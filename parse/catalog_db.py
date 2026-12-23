"""SQLite storage of the music catalog: the only module that contains SQL."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

MUSIC_TABLE = "MusicCatalogDB"

CREATE_TABLE = f"""
    CREATE TABLE IF NOT EXISTS {MUSIC_TABLE} (
        title TEXT NOT NULL,
        album TEXT,
        artist TEXT NOT NULL,
        track_number INTEGER NOT NULL,
        path TEXT PRIMARY KEY
    )
"""

INSERT_SONG = f"""
    INSERT INTO {MUSIC_TABLE} (title, album, artist, track_number, path)
    VALUES (:title, :album, :artist, :track_number, :path)
"""

# NULL albums come first: loose tracks, then each album
SELECT_SONGS = f"""
    SELECT title, album, artist, track_number, path FROM {MUSIC_TABLE}
    ORDER BY artist, album, track_number, path
"""

UNREADABLE = (sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_CORRUPT)


def open_catalog(db_path: Path) -> sqlite3.Connection:
    """Open the catalog, creating it if missing and rebuilding it if corrupted.

    Nothing is saved until `commit()`: closing before that rolls everything back.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path, autocommit=False)
    try:
        conn.execute(CREATE_TABLE)
    except sqlite3.DatabaseError as error:
        conn.close()
        if error.sqlite_errorcode not in UNREADABLE:
            raise       # e.g. locked by another program: keep the file

        db_path.unlink()
        return open_catalog(db_path)

    return conn


def artist_folders(conn: sqlite3.Connection) -> set[str]:
    """Return the artist folders (first part of the paths) already stored."""
    return {Path(path).parts[0] for (path,) in conn.execute(f"SELECT path FROM {MUSIC_TABLE}")}


def delete_artist(conn: sqlite3.Connection, folder: str):
    prefix = folder + os.sep
    conn.execute(
        f"DELETE FROM {MUSIC_TABLE} WHERE substr(path, 1, ?) = ?", (len(prefix), prefix)
    )


def insert_songs(conn: sqlite3.Connection, songs: list[dict]):
    conn.executemany(INSERT_SONG, songs)


def count_songs(conn: sqlite3.Connection) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {MUSIC_TABLE}").fetchone()[0]


def load_songs(db_path: str | Path) -> list[dict]:
    """Return every song of the catalog, or an empty list if it does not exist."""
    if not Path(db_path).is_file():
        return []

    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(SELECT_SONGS)]
