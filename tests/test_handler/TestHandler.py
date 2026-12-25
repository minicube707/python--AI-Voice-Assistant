"""Defined behaviour of each command, and survival of the main loop."""

import unittest
from unittest.mock import Mock, patch

import numpy as np
from langchain.messages import AIMessageChunk, ToolMessage

from ai_agent.ai_agent import AIAgent
from handle.handler_command import handler_command
from nlp.command import Command
from voice_assistant.voice_assistant import VoiceAssistant

from tests.helpers import engine_with_catalog, fake_audio, fake_tts
from tests.test_music.catalog import CATALOG


class TestHandler(unittest.TestCase):

    DISPLAY_RESULTS = False

    def setUp(self):
        self.player = fake_audio(self)
        self.tts = fake_tts()
        self.agent = Mock()
        self.engine = engine_with_catalog(self, CATALOG)

    def say(self, sentence):
        command = self.engine.understand(sentence)
        return handler_command(command, self.player, self.tts, self.agent)

    # ------------------------------------------------------------ play music

    def test_play_music(self):
        result = self.say("mets la musique musique2")

        self.assertEqual(result["status"], "playing")
        self.assertTrue(self.player._is_playing)
        self.tts.announce_play_music.assert_called_once()

    def test_shuffle_then_replay(self):
        self.assertEqual(self.say("mets de la musique")["status"], "playing")
        songs = self.player.last_command.argument["list_song"]

        self.assertEqual(self.say("encore")["status"], "playing")
        self.assertEqual(self.player.last_command.argument["list_song"], songs)

    def test_not_found_apologizes_and_keeps_playing(self):
        self.say("mets la musique musique2")

        result = self.say("mets la musique inexistante")

        self.assertEqual(result["status"], "ignored")
        self.assertTrue(self.player._is_playing)
        self.tts.speak_french.assert_called_once()

    def test_replay_after_a_song(self):
        self.say("mets la musique musique2")

        result = self.say("encore")

        self.assertEqual(result["status"], "playing")

    def test_replay_before_any_song(self):
        result = self.say("encore")

        self.assertIsInstance(result, dict)
        self.assertFalse(self.player._is_playing)

    # -------------------------------------------------------- music controls

    def test_pause_continue_stop(self):
        self.say("mets la musique musique2")

        for sentence, status, playing in (
            ("pause", "pause", False),
            ("continue", "resume", True),
            ("stop", "stop", False),
        ):
            with self.subTest(sentence=sentence):
                self.assertEqual(self.say(sentence)["status"], status)
                self.assertEqual(self.player._is_playing, playing)

    def test_controls_without_music(self):
        for sentence in ("pause", "stop", "continue", "baisse le son"):
            with self.subTest(sentence=sentence):
                self.assertIsInstance(self.say(sentence), dict)

    def test_volume_stays_between_0_and_100(self):
        self.say("mets la musique musique2")

        for sentence, expected in (
            ("mets le volume a 30 %", 30),
            ("mets le volume a 500", 100),
            ("augmente le son", 60),
            ("baisse le son", 40),
            ("augmente le son de 30", 80),
            ("baisse le volume de 20 pour cent", 30),
            ("augmente le son de 500", 100),
            ("augmente le volume a 80", 80),
            ("baisse le volume a 15", 15),
            ("mets le volume au maximum", 100),
            ("mets le son au minimum", 0),
        ):
            with self.subTest(sentence=sentence):
                self.assertEqual(self.say(sentence)["new_volume"], expected)

    def test_volume_without_value(self):
        self.say("mets la musique musique2")

        self.assertEqual(self.say("volume")["status"], "error")

    def test_unreadable_music_control(self):
        command = Command(intent="music_control", status="error")

        result = handler_command(command, self.player, self.tts, self.agent)

        self.assertEqual(result["status"], "error")

    # ------------------------------------------------------- other intents

    def test_unknown_sentence_is_ignored(self):
        result = self.say("quelle heure est il")

        self.assertEqual(result["status"], "ignored")
        self.tts.speak_french.assert_called_once()

    def test_exit(self):
        with self.assertRaises(SystemExit) as context:
            self.say("au revoir")

        self.assertEqual(context.exception.code, 0)

    def test_reply_intent_without_known_quote(self):
        """A neural engine may predict "reply" for a sentence with no quote."""

        command = self.engine.process_intent("reply", "phrase inconnue")
        result = handler_command(command, self.player, self.tts, self.agent)

        self.assertIsInstance(result, dict)

    def test_agent_failure_is_reported(self):
        """Ollama stopped, bad API key, no network..."""

        self.say("mets la musique musique2")
        self.agent.call_agent.side_effect = ConnectionError("agent down")

        result = self.say("demande a ollama qui es tu")

        self.assertIsInstance(result, dict)
        self.assertTrue(self.player._is_playing)

    def test_agent_answer_is_read_sentence_by_sentence(self):
        self.agent.call_agent.return_value = iter(
            ["Il fait", " 18.5 degrés", ". Pre", "nez une", " veste !", " Bonne journée"]
        )

        result = self.say("demande a ollama la meteo")

        spoken = [call.args[0] for call in self.tts.speak_french.call_args_list]
        self.assertEqual(
            spoken, ["Il fait 18.5 degrés.", "Prenez une veste !", "Bonne journée"]
        )
        self.assertEqual(result["answer"], " ".join(spoken))

    def test_tool_results_are_not_part_of_the_answer(self):
        agent = AIAgent.__new__(AIAgent)
        agent.backend = "gemini"
        agent.agent = Mock()
        agent.debug_ai_agent = Mock()
        state = {"messages": ["full state"]}
        agent.agent.stream.return_value = [
            ("messages", (AIMessageChunk("Je regarde"), {})),
            ("messages", (ToolMessage("raw data", tool_call_id="1"), {})),
            ("messages", (AIMessageChunk("Il pleut."), {})),
            ("values", state),
        ]

        answer = "".join(agent.call_agent("meteo"))

        self.assertEqual(answer, "Je regarde\nIl pleut.")
        agent.debug_ai_agent.assert_called_once_with(state)

    def test_cloud_backend_does_not_start_ollama(self):
        agent = AIAgent.__new__(AIAgent)
        agent.backend = "gemini"
        agent.agent = Mock()
        agent.agent.stream.return_value = [("messages", (AIMessageChunk("ok"), {}))]
        agent.debug_ai_agent = Mock()

        with patch("ai_agent.ai_agent.ensure_ollama_running") as ensure:
            self.assertEqual(list(agent.call_agent("salut")), ["ok"])

        ensure.assert_not_called()


class TestMainLoop(unittest.TestCase):

    DISPLAY_RESULTS = False

    def setUp(self):
        self.assistant = VoiceAssistant.__new__(VoiceAssistant)
        self.assistant.logger = Mock()
        self.assistant.player = Mock(_is_playing=False)
        self.assistant.nlp_engine = Mock()

        patch("voice_assistant.voice_assistant.activation_sound").start()
        patch("builtins.print").start()
        self.addCleanup(patch.stopall)

    def run_two_commands(self, first_command):
        self.assistant.listen_for_wakeword = Mock(
            side_effect=["jarvis", "jarvis", KeyboardInterrupt]
        )
        self.assistant.record_command = Mock(return_value=np.ones(10, dtype=np.int16))
        self.assistant.process_audio = Mock(side_effect=[first_command, None])

        self.assistant.run()

        self.assertEqual(self.assistant.process_audio.call_count, 2)

    def test_empty_audio_is_not_processed(self):
        self.assistant.listen_for_wakeword = Mock(
            side_effect=["jarvis", KeyboardInterrupt]
        )
        self.assistant.record_command = Mock(return_value=np.array([], dtype=np.int16))
        self.assistant.process_audio = Mock()

        self.assistant.run()

        self.assistant.process_audio.assert_not_called()

    def test_empty_transcription(self):
        self.assistant.transcribe = Mock(return_value="")

        self.assertIsNone(self.assistant.process_audio(np.ones(10)))

    def test_one_failing_command_does_not_stop_the_assistant(self):
        self.run_two_commands(RuntimeError("boom"))
