"""Shared neural package and music controls: train, reload, fail clearly."""

import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from music.music_controls import create_music_controls_intent
from music.music_controls.volume import extract_volume
from neural.classifier import NeuralClassifier
from neural.trainer import NeuralTrainer, validate_intents

INTENTS = {
    "pause": ["pause", "mets pause", "fais une pause"],
    "stop": ["stop", "arrete tout", "coupe la musique"],
}


class TestNeural(unittest.TestCase):

    DISPLAY_RESULTS = False

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.model_path = Path(cls.temp.name) / "models" / "test.pth"

        with redirect_stdout(StringIO()):
            NeuralTrainer(INTENTS, cls.model_path, epochs=100).run()

        cls.classifier = NeuralClassifier(cls.model_path)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_train_and_reload(self):
        for label, patterns in INTENTS.items():
            with self.subTest(label=label):
                self.assertEqual(self.classifier.predict(patterns[0]).label, label)

    def test_empty_and_strange_texts(self):
        for text in ("", "   ", "?!.", "😀", "mot " * 2000):
            with self.subTest(text=text[:20]):
                prediction = self.classifier.predict(text)

                self.assertTrue(0.0 <= prediction.confidence <= 1.0)
                self.assertIn(prediction.label, [*INTENTS, "unknown"])

    def test_empty_text_is_unknown(self):
        self.assertEqual(self.classifier.predict("").label, "unknown")

    def test_missing_model(self):
        with self.assertRaises(FileNotFoundError):
            NeuralClassifier(Path(self.temp.name) / "absent.pth")

    def test_untrained_music_controls_fail_at_creation(self):
        missing = Path(self.temp.name) / "absent.pth"

        with patch("music.music_controls.neural.MODEL_PATH", missing):
            with self.assertRaises(FileNotFoundError):
                create_music_controls_intent("neural")

    def test_unknown_controls_choice(self):
        with self.assertRaises(ValueError):
            create_music_controls_intent("magic")

    def test_invalid_datasets(self):
        for dataset in (
            [], None,
            [{"tag": "", "patterns": ["a"]}],
            [{"tag": "a", "patterns": []}],
            [{"tag": "a", "patterns": [1]}],
            [{"tag": "a", "patterns": ["x"]}] * 2,
        ):
            with self.subTest(dataset=dataset):
                with self.assertRaises(ValueError):
                    validate_intents(dataset)

    def test_extract_volume(self):
        for sentence, expected in (
            ("volume a 50 %", 50), ("volume a 7 pour cent", 7),
            ("volume a 0", 0), ("monte le son", None), ("", None),
            ("volume au maximum", 100), ("son a fond", 100),
            ("volume au minimum", 0),
        ):
            with self.subTest(sentence=sentence):
                self.assertEqual(extract_volume(sentence), expected)
