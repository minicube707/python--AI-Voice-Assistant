"""Launching applications and websites: no real program is ever started."""

import os
import sys
import unittest
from unittest.mock import Mock, patch

from launch_program.launch_program import extract_launch_program, launch_program
from nlp.utils import normalize

from tests.helpers import fake_audio, fake_tts

# Any file that exists on the computer: it is never executed
PROGRAM = sys.executable


class TestLaunchProgram(unittest.TestCase):

    DISPLAY_RESULTS = False

    def setUp(self):
        self.player = fake_audio(self)
        self.tts = fake_tts()

        # Content of the .env file
        self.paths = {"DISCORD_PATH": PROGRAM, "BRAVE_PATH": PROGRAM}

        patch(
            "launch_program.launch_program.dotenv_values",
            side_effect=lambda _path: self.paths,
        ).start()
        patch.dict(os.environ, {"CHROME_PATH": PROGRAM}).start()
        self.popen = patch("launch_program.launch_program.subprocess.Popen").start()
        self.addCleanup(patch.stopall)

    def say(self, sentence):
        command = extract_launch_program(normalize(sentence))
        return launch_program(command, self.player, self.tts)

    def launched(self):
        """Return the arguments given to the launched program."""

        self.popen.assert_called_once()
        return self.popen.call_args.args[0]

    def assert_spoken_error(self, result):
        self.assertEqual(result["status"], "error")
        self.tts.speak_french.assert_called_once()

    # ------------------------------------------------------------ extraction

    def test_extract_application_and_website(self):
        for sentence, application, website in (
            ("Lance l'application Discord", "discord", ""),
            ("Ouvre VSCodium", "vscodium", ""),
            ("Ouvre VS Codium", "vscodium", ""),
            ("Ouvre YouTube", "", "youtube"),
            ("Ouvre You Tube", "", "youtube"),
            ("Ouvre Git Hub avec Brave", "brave", "github"),
            ("Ouvre l'application GitHub avec Chrome", "chrome", "github"),
        ):
            with self.subTest(sentence=sentence):
                command = extract_launch_program(normalize(sentence))

                self.assertEqual(command.status, "ok")
                self.assertEqual(
                    command.argument, {"application": application, "website": website}
                )

    def test_extract_unknown_application(self):
        for sentence in ("Lance l'application Spotify", "Ouvre discordance", ""):
            with self.subTest(sentence=sentence):
                command = extract_launch_program(normalize(sentence))

                self.assertEqual(command.status, "error")
                self.assertEqual(command.argument, {})

    # ---------------------------------------------------------------- launch

    def test_launch_application(self):
        result = self.say("Lance Discord")

        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.launched()[0], PROGRAM)

    def test_website_opens_in_the_requested_browser(self):
        self.paths["BRAVE_PATH"] = __file__

        result = self.say("Ouvre YouTube avec Brave")

        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.launched(), [__file__, "https://www.youtube.com"])

    def test_website_opens_in_chrome_by_default(self):
        result = self.say("Ouvre GitHub")

        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.launched(), [PROGRAM, "https://www.github.com"])

    # ---------------------------------------------------------------- errors

    def test_unknown_application_is_announced(self):
        self.assert_spoken_error(self.say("Lance l'application Spotify"))
        self.popen.assert_not_called()

    def test_missing_or_wrong_path_is_announced(self):
        for paths in ({}, {"DISCORD_PATH": ""}, {"DISCORD_PATH": "missing/discord.exe"}):
            with self.subTest(paths=paths):
                self.tts.reset_mock()
                self.paths = paths

                self.assert_spoken_error(self.say("Lance Discord"))
                self.popen.assert_not_called()

    def test_website_without_chrome_path_is_announced(self):
        del os.environ["CHROME_PATH"]       # restored by patch.dict

        self.assert_spoken_error(self.say("Ouvre YouTube"))
        self.popen.assert_not_called()

    def test_launch_failure_is_announced(self):
        for error in (FileNotFoundError("deleted"), PermissionError("denied")):
            with self.subTest(error=error):
                self.tts.reset_mock()
                self.popen.side_effect = error

                with self.assertLogs("launch_program", level="ERROR"):
                    result = self.say("Lance Discord")

                self.assert_spoken_error(result)

    def test_music_resumes_after_an_error_only_if_it_was_playing(self):
        for playing in (True, False):
            with self.subTest(playing=playing):
                self.player._is_playing = playing
                self.player._audio_player = Mock()

                self.say("Lance l'application Spotify")

                self.assertEqual(self.player._is_playing, playing)
