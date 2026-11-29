"""Regression tests of the play-music extraction."""

import random
import unittest

from music.music_player.extraction import extract_play_music, find_value

from tests.test_music.catalog import CATALOG

REAL_NAMES = [
    {"title": "tron legacy end titles", "artist": "daft punk", "album": "tron legacy",
     "track_number": 2, "path": "a"},
    {"title": "the grid", "artist": "daft punk", "album": "tron legacy",
     "track_number": 1, "path": "b"},
    {"title": "la", "artist": "autre", "album": None, "track_number": 0, "path": "c"},
]


class TestPlayExtraction(unittest.TestCase):

    DISPLAY_RESULTS = False

    def annonce(self, command):
        data = command.argument["annonce"]
        return data["type_playing"], data["requested_item"], data["context_item"]

    def test_album_is_not_replaced_by_a_title(self):
        command = extract_play_music(
            REAL_NAMES, "mets l album chuan legacy du groupe daft punk"
        )

        self.assertEqual(self.annonce(command), ("album", "tron legacy", "daft punk"))

    def test_title_and_artist_without_keyword(self):
        command = extract_play_music(CATALOG, "joue musique6 de artist2")

        self.assertEqual(command.status, "ok")
        self.assertEqual(self.annonce(command), ("title", "musique6", "artist2"))

    def test_unknown_request_never_plays_something_else(self):
        for sentence in (
            "joue blablabla", "joue zzzz de daft punk",
            "mets l album introuvable du groupe daft punk",
        ):
            with self.subTest(sentence=sentence):
                command = extract_play_music(REAL_NAMES, sentence)

                self.assertEqual(command.status, "not_found")
                self.assertNotIn("list_song", command.argument)

    def test_request_naming_nothing_shuffles_the_library(self):
        original = list(CATALOG)

        for sentence in (
            "joue", "mets de", "mets la musique", "mets de la musique",
            "mets moi la musique", "joue la musique", "lance la musique",
            "demarre la musique", "passe la musique", "peux tu mettre la musique",
            "je veux ecouter de la musique", "mets quelque chose",
        ):
            with self.subTest(sentence=sentence):
                command = extract_play_music(CATALOG, sentence)

                self.assertEqual(command.status, "ok")
                self.assertEqual(command.argument["annonce"]["type_playing"], "library")
                self.assertCountEqual(command.argument["list_song"], original)

        self.assertEqual(CATALOG, original, "the catalog must keep its order")

    def test_library_is_really_shuffled(self):
        random.seed(1)
        songs = [{"title": str(i)} for i in range(50)]

        command = extract_play_music(songs, "mets la musique")

        self.assertNotEqual(command.argument["list_song"], songs)

    def test_shuffle_with_an_empty_library(self):
        self.assertEqual(extract_play_music([], "mets la musique").status, "not_found")

    def test_noise_words_are_removed_as_whole_words_only(self):
        songs = [{"title": "moins de mois", "artist": "memoire", "album": None,
                  "track_number": 0, "path": "a"}]

        command = extract_play_music(
            songs, "mets moi la chanson moins s il te plait"
        )
        self.assertEqual(command.argument["annonce"]["requested_item"], "moins")

        command = extract_play_music(songs, "mets moi du memoire")
        self.assertEqual(command.argument["annonce"]["context_item"], "memoire")

    def test_find_value_cuts_at_the_last_conjunction(self):
        for words, expected in (
            ("strad de c418", ("strad", "c418")),
            ("chant de la terre de x", ("chant de la terre", "x")),
            ("strad", ("strad", "")),
            ("", ("", "")),
        ):
            with self.subTest(words=words):
                self.assertEqual(find_value(words.split()), expected)
