import os
from contextlib import closing
from pathlib import Path

from mutagen import File

from nlp.utils import normalize
from parse.catalog_db import (
    artist_folders, count_songs, delete_artist, insert_songs, open_catalog
)

# Supported audio file extensions (compared in lowercase)
EXTENSIONS = {".mp3", ".m4a", ".wav", ".flac", ".ogg"}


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
        folder: Path, music_dir: Path, artist: str, album: str | None
    ) -> list[dict]:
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

    return entries


def scan_artist(artist_dir: Path, music_dir: Path) -> list[dict]:
    """Scan one artist folder: loose tracks first, then each album subfolder."""

    # Normalize the artist name once instead of once per track
    artist = normalize(artist_dir.name)

    # Tracks placed directly in the artist folder (no album)
    entries = scan_audio_files(artist_dir, music_dir, artist, album=None)

    # One level of subfolders = albums (sorted for a deterministic order)
    with os.scandir(artist_dir) as it:
        album_dirs = sorted((Path(e.path) for e in it if e.is_dir()), key=lambda p: p.name)

    for album_dir in album_dirs:
        entries += scan_audio_files(album_dir, music_dir, artist, normalize(album_dir.name))

    return entries


def parse_file(music_db: str, music_path: str, force: bool = False):
    """Build or incrementally update the music catalog.

    Only artist folders (or their album subfolders) modified since the last
    catalog write are rescanned. Use force=True to ignore the cache and rescan
    everything (e.g. after changing the behavior of `normalize`).
    """

    music_dir = Path(music_path)
    db_path = Path(music_db)

    # Read before opening the database: a missing music folder must not create
    # an empty catalog, and opening it could change its modification time
    # (sorted for a deterministic catalog order)
    artist_dirs = {d.name: d for d in sorted(music_dir.iterdir(), key=lambda d: d.name) if d.is_dir()}
    catalog_mtime = db_path.stat().st_mtime if db_path.is_file() else 0.0

    with closing(open_catalog(db_path)) as conn:
        cached = artist_folders(conn)
        removed = cached - artist_dirs.keys()
        to_scan = [
            name for name, folder in artist_dirs.items()
            if force or name not in cached or latest_mtime(folder) > catalog_mtime
        ]

        # Rescanned artists are deleted too, so their songs are never duplicated
        for name in removed.union(to_scan) & cached:
            delete_artist(conn, name)

        for name in to_scan:
            insert_songs(conn, scan_artist(artist_dirs[name], music_dir))

        # Single commit: an interrupted scan leaves the previous catalog intact
        conn.commit()
        total = count_songs(conn)

    print(f"{len(to_scan)} artist(s) rescanned, {len(removed)} removed")
    print(f"{total} tracks -> {db_path}")
