"""
Whatever the transcription contains, the assistant must never crash:
the engine returns a well-formed Command and the handler can execute it.
"""

import json
import random
import traceback
import unittest
from unittest.mock import Mock

from handle.handler_command import handler_command
from music.music_controls.neural import MODEL_PATH as CONTROLS_MODEL
from nlp.command import Command
from nlp.neural.neural import NeuralEngine
from nlp.neural.training import MODEL_PATH as INTENT_MODEL

from tests.helpers import engine_with_catalog, fake_audio, fake_tts, memory_catalog
from tests.test_music.catalog import CATALOG

ALLOWED_STATUS = {"ok", "error", "not_found", "intent not supported"}

EDGE_SENTENCES = [
    "", " ", "   \n\t ", ".", "?!...,", "'", "-", "()<>",
    "123", "50 %", "%", "😀🎵", "中文 текст", "é è à ç œ",
    "mets", "joue", "lance", "de", "du", "par", "l", "la",
    "album", "l album", "mets l album", "la chanson", "mets la chanson de",
    "artiste", "mets l artiste", "du groupe", "joue de de de",
    "encore", "remets", "rejoue",
    "son", "volume", "volume a", "mets le volume a 99999999999999999999",
    "volume -5", "pause stop continue",
    "au revoir", "ciao",
    "demande a ollama", "now say my name", "execute order 66",
    "joue " + "tres " * 500 + "long",
    "a" * 5000,
    "mets (.*) [a-z]+ \\ $^|",
]

VOCABULARY = (
    "mets met joue lance remets encore moi la le l un une de du par avec "
    "album chanson musique titre artiste groupe son volume pause stop continue "
    "reprend plus moins fort a pour cent 0 50 150 musique1 album1 artist2 "
    "demande ollama au revoir bye zzz"
).split()


def random_sentences(count=400, seed=0):
    rnd = random.Random(seed)
    return [
        " ".join(rnd.choices(VOCABULARY, k=rnd.randint(1, 9)))
        for _ in range(count)
    ]


class TestRobustness(unittest.TestCase):

    DISPLAY_RESULTS = False

    def engines(self):
        yield "rules", engine_with_catalog(self, CATALOG)

        if INTENT_MODEL.exists() and CONTROLS_MODEL.exists():
            yield "neural", engine_with_catalog(
                self, CATALOG, NeuralEngine, music_controls_intent="neural"
            )

    def fail_if_any(self, failures: dict):
        if failures:
            report = "\n".join(
                f"- {error}\n    e.g. {sentence[:80]!r} ({count} sentence(s))"
                for error, (sentence, count) in failures.items()
            )
            self.fail(f"{len(failures)} distinct problem(s):\n{report}")

    @staticmethod
    def record(failures: dict, label: str, sentence: str, error: Exception):
        frame = traceback.extract_tb(error.__traceback__)[-1]
        key = (f"[{label}] {type(error).__name__}: {str(error)[:80]} "
               f"({frame.name}, line {frame.lineno})")
        first, count = failures.get(key, (sentence, 0))
        failures[key] = (first, count + 1)

    def test_understand_always_returns_a_command(self):
        for name, engine in self.engines():
            for catalog_name, catalog in (("catalog", CATALOG), ("empty catalog", [])):
                engine.catalog_conn = memory_catalog(self, catalog)
                failures = {}

                for sentence in EDGE_SENTENCES + random_sentences():
                    try:
                        command = engine.understand(sentence)

                        self.assertIsInstance(command, Command)
                        self.assertIn(command.status, ALLOWED_STATUS)
                        self.assertIsInstance(command.argument, dict)
                        json.loads(command.to_json())
                    except Exception as error:
                        self.record(failures, name, sentence, error)

                with self.subTest(engine=name, catalog=catalog_name):
                    self.fail_if_any(failures)

    def test_pipeline_never_crashes(self):
        """understand() + handler_command(), as in VoiceAssistant.process_audio."""

        player = fake_audio(self)
        agent = Mock()
        agent.call_agent.return_value = "answer"

        for name, engine in self.engines():
            failures = {}

            for sentence in EDGE_SENTENCES + random_sentences():
                try:
                    command = engine.understand(sentence)
                except Exception:
                    continue        # reported by the test above

                try:
                    handler_command(command, player, fake_tts(), agent)
                except SystemExit:
                    self.assertEqual(command.intent, "exit", sentence)
                except Exception as error:
                    self.record(failures, name, sentence, error)

            with self.subTest(engine=name):
                self.fail_if_any(failures)
