"""The music scan works on a temporary folder, never on the real catalog."""

import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from parse.catalog_db import MUSIC_TABLE
from parse.parse_file import parse_file


class TestParseFile(unittest.TestCase):

    DISPLAY_RESULTS = False

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.music = Path(temp.name) / "music"
        self.catalog = Path(temp.name) / "data" / "catalog.db"
        self.music.mkdir()
        self.catalog.parent.mkdir()

        # The fake files have no audio content: metadata reading is faked too
        self.metadata = patch("parse.parse_file.File", return_value=None)
        self.metadata.start()
        self.addCleanup(patch.stopall)

    def add(self, relative, content=b""):
        path = self.music / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def scan(self, force=False):
        with redirect_stdout(StringIO()):
            parse_file(str(self.catalog), str(self.music), force=force)

        with closing(sqlite3.connect(self.catalog)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(row) for row in conn.execute(f"SELECT * FROM {MUSIC_TABLE}")]

    def test_artist_and_album_layouts(self):
        self.add("Artiste/Seul.mp3")
        self.add("Artiste/Disque/Piste.mp3")
        self.add("Artiste/cover.jpg")

        songs = {(s["title"], s["album"]) for s in self.scan()}

        self.assertEqual(songs, {("seul", None), ("piste", "disque")})

    def test_empty_library(self):
        self.assertEqual(self.scan(), [])

    def test_corrupted_audio_files_are_skipped(self):
        """An unreadable file is reported and skipped, the others are kept."""

        self.add("Artiste/bon.mp3")
        self.add("Artiste/casse.mp3")

        def read_metadata(path, easy):
            if path.stem == "casse":
                raise ValueError("unreadable")

        with patch("parse.parse_file.File", side_effect=read_metadata):
            self.assertEqual([s["title"] for s in self.scan()], ["bon"])

    def test_real_invalid_content_does_not_crash(self):
        self.metadata.stop()        # real mutagen on invalid content

        for extension in ("mp3", "m4a", "wav", "flac", "ogg"):
            self.add(f"Artiste/casse_{extension}.{extension}", b"not audio" * 50)

        self.assertIsInstance(self.scan(), list)

    def test_corrupted_catalog_is_rebuilt(self):
        self.add("Artiste/Seul.mp3")
        self.catalog.write_text("{ broken", encoding="utf-8")

        self.assertEqual(len(self.scan()), 1)

    def test_removed_artist_disappears(self):
        self.add("A/un.mp3")
        self.add("B/deux.mp3")
        self.scan()
        shutil.rmtree(self.music / "B")

        self.assertEqual([s["artist"] for s in self.scan()], ["a"])

    def test_missing_music_folder(self):
        shutil.rmtree(self.music)

        with self.assertRaises(FileNotFoundError):
            parse_file(str(self.catalog), str(self.music))

        self.assertFalse(self.catalog.exists())
