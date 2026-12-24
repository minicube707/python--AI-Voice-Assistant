import sys
import argparse
import unittest

from tests.test_triggers.TestIntentTriggers import TestIntentTriggers
from tests.test_music.TestMusicFind import TestMusicFind
from tests.test_ai_agent.TestAIAgent import TestAIAgent
from tests.test_sandbox.TestRunPythonInSandbox import TestRunPythonInSandbox
from tests.test_music.TestPlayExtraction import TestPlayExtraction
from tests.test_robustness.TestRobustness import TestRobustness
from tests.test_handler.TestHandler import TestHandler, TestMainLoop
from tests.test_player.TestMusicPlayer import TestMusicPlayer
from tests.test_parse.TestParseFile import TestParseFile
from tests.test_neural.TestNeural import TestNeural
from tests.test_launch_program.TestLaunchProgram import TestLaunchProgram

# tests/
# ├───  catalog
# │       ├── artist1
# │       │   ├── album1
# │       │   │   ├── musique1
# │       │   │   ├── musique2
# │       │   │   └── musique3
# │       │   └── album2
# │       │       ├── musique4
# │       │       └── musique5
# │       │
# │       └── artist2
# │           └── album3
# │               └── musique6
# │
# ├───  utils
# │       ├── expected_command()
# │       └── songs_from_catalog()
# │
# │
# └── TestMusicFind
#         ├── test_play_title()
#         ├── test_play_album()
#         ├── test_play_artist()
#         ├── test_play_title_with_artist()
#         ├── test_play_title_with_album()
#         ├── test_unknown_title()
#         ├── test_unknown_album()
#         └── test_unknown_artist()


def build_test_suite(test_name=None, display_results=False):
    loader = unittest.TestLoader()

    test_classes = {
        "intent": TestIntentTriggers,
        "music": TestMusicFind,
        "ai_agent": TestAIAgent,
        'sandbox' : TestRunPythonInSandbox,
        "extraction": TestPlayExtraction,
        "robustness": TestRobustness,
        "handler": TestHandler,
        "main_loop": TestMainLoop,
        "player": TestMusicPlayer,
        "parse": TestParseFile,
        "neural": TestNeural,
        "launch_program": TestLaunchProgram,
    }

    # Configure l'affichage sans import supplémentaire
    for test_class in test_classes.values():
        test_class.DISPLAY_RESULTS = display_results

    suite = unittest.TestSuite()

    if test_name is None:
        for test_class in test_classes.values():
            suite.addTests(loader.loadTestsFromTestCase(test_class))
        return suite

    # Autorise aussi le nom d'une classe, par exemple "TestMusicFind".
    for test_class in test_classes.values():
        if test_class.__name__ == test_name:
            return loader.loadTestsFromTestCase(test_class)

    # Recherche une méthode de test dans toutes les classes.
    for test_class in test_classes.values():
        test_methods = loader.getTestCaseNames(test_class)

        if test_name in test_methods:
            suite.addTest(test_class(test_name))
            return suite

    raise ValueError(
        f"Test '{test_name}' introuvable. "
        f"Classes disponibles : "
        f"{', '.join(cls.__name__ for cls in test_classes.values())}. "
        f"Méthodes disponibles : "
        f"{', '.join(method for cls in test_classes.values() for method in loader.getTestCaseNames(cls))}"
    )


def main():

    parser = argparse.ArgumentParser(
        description="Exécuter les tests NLP et musicaux."
    )

    parser.add_argument(
        "-d", "--display",
        action="store_true",
        help="Afficher les résultats du parsing.",
    )

    parser.add_argument(
        "-t", "--test",
        help="Nom du test à exécuter.",
    )

    args, unittest_args = parser.parse_known_args()

    try:
        suite = build_test_suite(args.test, args.display)
    except ValueError as error:
        parser.error(str(error))

    # buffer=True : les logs (logger.warning, logger.exception) et les print
    # ne sont affichés que pour les tests en échec. Désactivé avec --display,
    # sinon les résultats demandés seraient masqués.
    runner = unittest.TextTestRunner(
        verbosity=2 if "-v" in unittest_args else 1,
        buffer=not args.display,
    )
    result = runner.run(suite)

    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()