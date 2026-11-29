import unittest
from unittest.mock import patch

from nlp.command import Command

from tests.helpers import fake_audio
from tests.test_music.catalog import CATALOG


class TestMusicPlayer(unittest.TestCase):

    DISPLAY_RESULTS = False

    def setUp(self):
        self.player = fake_audio(self)

    def test_controls_before_any_playback(self):
        self.player.pause()
        self.player.resume()
        self.player.stop()
        self.player.set_volume(50)

        self.assertFalse(self.player._is_playing)

    def test_missing_files_return_an_error(self):
        vlc = patch("music.music_player.music_player.vlc").start()
        patch("music.music_player.music_player.os.path.isfile", return_value=False).start()
        vlc.MediaList.return_value.count.return_value = 0

        with self.assertLogs("music_player", level="ERROR"):
            result = self.player.play(Command(argument={"list_song": CATALOG[:2]}))

        self.assertEqual(result["status"], "error")
        self.assertFalse(self.player._is_playing)

    def test_play(self):
        result = self.player.play(Command(argument={"list_song": CATALOG[:2]}))

        self.assertEqual(result["status"], "playing")
        self.assertTrue(self.player._is_playing)
