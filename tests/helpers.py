"""Shared fakes: nothing here touches the audio devices, VLC or the network."""

import sqlite3
from unittest.mock import Mock, patch

from music.music_player.music_player import MusicPlayer
from nlp.rules.rules import RulesEngine
from parse.catalog_db import CREATE_TABLE, connect_reader, insert_songs


def fake_audio(test_case) -> MusicPlayer:
    """Return a real MusicPlayer whose VLC backend and files are faked."""

    vlc = patch("music.music_player.music_player.vlc").start()
    patch("music.music_player.music_player.os.path.isfile", return_value=True).start()
    test_case.addCleanup(patch.stopall)

    vlc.MediaList.return_value.count.return_value = 1
    media_player = vlc.MediaListPlayer.return_value.get_media_player.return_value
    media_player.audio_get_volume.return_value = 50

    return MusicPlayer("music_dir")


def memory_catalog(test_case, songs: list[dict]) -> sqlite3.Connection:
    """Return an in-memory catalog database filled with `songs`."""

    conn = connect_reader(":memory:")
    test_case.addCleanup(conn.close)
    conn.execute(CREATE_TABLE)
    insert_songs(conn, songs)
    return conn


def engine_with_catalog(test_case, songs: list[dict], engine_class=RulesEngine, **kwargs):
    """Return an NLP engine reading `songs` instead of a catalog file."""

    engine = engine_class(catalog_path=":memory:", **kwargs)
    engine.catalog_conn.close()
    engine.catalog_conn = memory_catalog(test_case, songs)
    return engine


def fake_tts() -> Mock:
    return Mock(spec=["speak_french", "speak_english", "speak_mixed", "announce_play_music"])
