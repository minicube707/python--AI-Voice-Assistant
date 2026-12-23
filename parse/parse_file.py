import os
from pathlib import Path
from mutagen import File

import sqlite3
from sqlite3 import Cursor

from nlp.utils import normalize

# Supported audio file extensions (compared in lowercase)
EXTENSIONS = {".mp3", ".m4a", ".wav", ".flac", ".ogg"}
MUSIC_TABLE = "MusicCatalogDB"


def latest_mtime(artist_dir: Path) -> float:
    """Return the most recent mtime of an artist folder and its album subfolders.

    Adding a file inside an album folder only updates that album's mtime,
    not the parent's, so both levels must be checked.
    """
    latest = artist_dir.stat().st_mtime
    with os.scandir(artist_dir) as it:
        for entry in it:
            if entry.is_dir():
                latest = max(latest, entry.stat().st_mtime)

    return latest


def scan_audio_files(
        conn, c: Cursor, folder: Path, music_dir: Path, artist: str, album: str | None):
    """Return catalog entries for the audio files located directly in `folder`."""

    entries = []

    with os.scandir(folder) as it:
        for entry in it:

            # Skip subfolders and anything that is not a regular file
            if not entry.is_file():
                continue

            path = Path(entry.path)

            # Skip non-audio files
            if path.suffix.lower() not in EXTENSIONS:
                continue
            
            # Reading metadata
            try:
                audio = File(path, easy=True)
            except Exception:
                print(f"Error: Can't parse the file ({path})")
                continue

            track_number = 0

            if audio and audio.tags:
                track_tag = audio.tags.get("tracknumber")

                if track_tag:
                    try:
                        track_number = int(str(track_tag[0]).split("/")[0])
                    except (ValueError, TypeError):
                        track_number = 0

            entries.append({
                "title": normalize(path.stem),
                "artist": artist,
                "album": album,
                "track_number": track_number,
                "path": str(path.relative_to(music_dir)),
            })

    # Sort by track number
    entries.sort(key=lambda song: song["track_number"])

    for entrie in entries:
        c.execute(
            f"""
            INSERT INTO {MUSIC_TABLE} 
            (title, album, artist, track_number, path)
            VALUES (:title, :album, :artist, :track_number, :path)
            """,
            {
                'title': entrie["title"],
                'album': entrie["album"],
                'artist': entrie["artist"],
                'track_number': entrie["track_number"],
                'path': entrie["path"]
            }
        )

    conn.commit()


def scan_artist(conn, c: Cursor, artist_dir: Path, music_dir: Path):
    """Scan one artist folder: loose tracks first, then each album subfolder."""

    # Normalize the artist name once instead of once per track
    artist = normalize(artist_dir.name)

    # Tracks placed directly in the artist folder (no album)
    scan_audio_files(conn, c, artist_dir, music_dir, artist, album=None)

    # One level of subfolders = albums (sorted for a deterministic order)
    with os.scandir(artist_dir) as it:
        album_dirs = sorted((Path(e.path) for e in it if e.is_dir()), key=lambda p: p.name)

    for album_dir in album_dirs:
        album = normalize(album_dir.name)
        scan_audio_files(conn, c, album_dir, music_dir, artist, album)


def create_table(c: Cursor, force: bool):
    if force:
        text = ""
    else:
        text = "IF NOT EXISTS"
    
    c.execute(f"CREATE TABLE {text} {MUSIC_TABLE} (title TEXT, album TEXT, artist TEXT, track_number INTEGER, path TEXT)")


def create_cache(c: Cursor):
    cached: dict[str, list[dict]] = {}

    c.execute(f"SELECT * FROM {MUSIC_TABLE}")
    data = c.fetchall()

    for m in data:
        cached.setdefault(Path(m[-1]).parts[0], []).append(dict(m))

    return cached


def get_size_DB(c: Cursor):
    c.execute(f"SELECT COUNT(*) FROM {MUSIC_TABLE}")
    return c.fetchone()[0]


# MAin
def parse_file(music_db: str, music_path: str, force: bool = False):
    """Build or incrementally update the music catalog.

    Only artist folders (or their album subfolders) modified since the last
    catalog write are rescanned. Use force=True to ignore the cache and rescan
    everything (e.g. after changing the behavior of `normalize`).
    """
    
    music_dir = Path(music_path)
    output_path = Path(music_db)

    conn = sqlite3.connect(output_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    create_table(c, force)
    
    catalog_mtime = output_path.stat().st_mtime
    
    
    # Music already parse before store inside the DB
    cached = create_cache(c)
    
    # Sorted for a deterministic catalog order
    artist_dirs = sorted((d for d in music_dir.iterdir() if d.is_dir()), key=lambda d: d.name)

    # Artists present in the cache but no longer on disk
    removed = set(cached) - {d.name for d in artist_dirs}

    # Rescan an artist if it is new or if it or any album folder changed
    # since the last run
    to_scan = {
        d.name for d in artist_dirs
        if d.name not in cached or latest_mtime(d) > catalog_mtime
    }

    total = get_size_DB(c)

    # Early exit: nothing changed, no need to rewrite the file
    if total and not to_scan and not removed:

        print("Catalog is up to date, nothing to do")
        print(f"{total} tracks -> {output_path}")

        c.close()
        conn.close()
        return

    # Merge fresh scans with cached entries
    for d in artist_dirs:
        if d.name in to_scan:
            #New
            scan_artist(conn, c, d, music_dir)
    
        else:
            # Update
            c.execute(f"""
                    UPDATE {MUSIC_TABLE}
                    (title, album, artist, track_number, path)
                    SET :title, :album, :artist, :track_number, path
                    WHERE artist = :name
                """,
                {
                    'title': cached[d.name]['title'],
                    'album': cached[d.name]['album'],
                    'artist': cached[d.name]['artist'],
                    'track_number': cached[d.name]['track_number'],
                    'path': cached[d.name]['path'],
                    'name': d.name
                }
            )
    
    result = c.fetchall()
    total = get_size_DB(c)

    c.close()
    conn.close()

    print(f"{len(to_scan)} artist(s) rescanned, {len(removed)} removed")
    print(f"{total} tracks -> {output_path}")
         