import unittest

from nlp.neural.neural import NeuralEngine
from nlp.neural.training import MODEL_PATH
from nlp.rules.rules import RulesEngine
from nlp.utils import normalize

from tests.test_triggers.test_sentences import TEST_SENTENCES


class TestIntentTriggers(unittest.TestCase):

    DISPLAY_RESULTS = False

    def check_engine(self, engine):
        for intent, sentences in TEST_SENTENCES.items():
            for sentence in sentences:
                with self.subTest(intent=intent, sentence=sentence):
                    detected = engine.detect_intent(normalize(sentence))

                    if self.DISPLAY_RESULTS:
                        print(f"{sentence!r} -> {detected}")

                    self.assertEqual(detected, intent)

    def test_rules_triggers(self):
        self.check_engine(RulesEngine(catalog_path=":memory:"))

    @unittest.skipUnless(
        MODEL_PATH.exists(), "run: python main.py --train intents"
    )
    def test_neural_triggers(self):
        self.check_engine(NeuralEngine(catalog_path=":memory:"))
