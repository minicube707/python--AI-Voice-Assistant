"""Regression tests of the play-music extraction."""

import random
import unittest

from music.music_player.extraction import extract_play_music, find_value

from tests.helpers import engine_with_catalog, memory_catalog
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

    def extract(self, songs, sentence):
        return extract_play_music(memory_catalog(self, songs), sentence)

    def annonce(self, command):
        data = command.argument["annonce"]
        return data["type_playing"], data["requested_item"], data["context_item"]

    def test_album_is_not_replaced_by_a_title(self):
        command = self.extract(
            REAL_NAMES, "mets l album chuan legacy du groupe daft punk"
        )

        self.assertEqual(self.annonce(command), ("album", "tron legacy", "daft punk"))

    def test_album_is_played_in_track_order(self):
        songs = [
            {"title": f"piste{n}", "artist": "a", "album": "disque",
             "track_number": n, "path": str(n)}
            for n in (3, 1, 2)
        ]

        command = self.extract(songs, "mets l album disque")

        self.assertEqual(
            [song["track_number"] for song in command.argument["list_song"]],
            [1, 2, 3],
        )

    def test_replay_variations(self):
        for sentence in (
            "Encore", "Encore une fois", "Encore cette chanson", "Remets-la",
            "Remets-moi ça, s'il te plaît", "Rejoue ce morceau", "Relance la chanson",
            "Peux-tu remettre la musique ?", "Tu peux répéter ?", "Recommence",
            "Je veux réécouter la dernière chanson", "Joue-la à nouveau",
            "De nouveau", "Mets la même chose encore une fois",
            "On rejoue la dernière chanson.", "On remet la dernière chanson.",
            "On rejoue la dernière musique", "On remet la musique.",
            "On remet cette chanson.", "On rejoue la musique.",
            "Allez, on peut remettre celle d'avant",
            "Remets la chanson que je viens d'écouter",
        ):
            with self.subTest(sentence=sentence):
                command = engine_with_catalog(self, CATALOG).understand(sentence)

                self.assertEqual(command.argument, {"replay": True})

    def test_replay_verb_naming_a_song_plays_that_song(self):
        for sentence in (
            "remets la musique musique6", "rejoue musique6 de artist2",
            "peux tu remettre la chanson musique6",
            "on remet la musique musique6", "on peut rejouer musique6 de artist2",
        ):
            with self.subTest(sentence=sentence):
                command = engine_with_catalog(self, CATALOG).understand(sentence)

                self.assertEqual(command.status, "ok")
                self.assertEqual(self.annonce(command)[1], "musique6")

    def test_title_and_artist_without_keyword(self):
        command = self.extract(CATALOG, "joue musique6 de artist2")

        self.assertEqual(command.status, "ok")
        self.assertEqual(self.annonce(command), ("title", "musique6", "artist2"))

    def test_unknown_request_never_plays_something_else(self):
        for sentence in (
            "joue blablabla", "joue zzzz de daft punk",
            "mets l album introuvable du groupe daft punk",
        ):
            with self.subTest(sentence=sentence):
                command = self.extract(REAL_NAMES, sentence)

                self.assertEqual(command.status, "not_found")
                self.assertNotIn("list_song", command.argument)

    def test_request_naming_nothing_shuffles_the_library(self):
        for sentence in (
            "joue", "mets de", "mets la musique", "mets de la musique",
            "mets moi la musique", "joue la musique", "lance la musique",
            "demarre la musique", "passe la musique", "peux tu mettre la musique",
            "je veux ecouter de la musique", "mets quelque chose",
        ):
            with self.subTest(sentence=sentence):
                command = self.extract(CATALOG, sentence)

                self.assertEqual(command.status, "ok")
                self.assertEqual(command.argument["annonce"]["type_playing"], "library")
                self.assertCountEqual(command.argument["list_song"], CATALOG)

    def test_library_is_really_shuffled(self):
        random.seed(1)
        songs = [
            {"title": str(i), "artist": "a", "album": None,
             "track_number": i, "path": str(i)}
            for i in range(50)
        ]

        command = self.extract(songs, "mets la musique")

        self.assertNotEqual(command.argument["list_song"], songs)

    def test_shuffle_with_an_empty_library(self):
        self.assertEqual(self.extract([], "mets la musique").status, "not_found")

    def test_noise_words_are_removed_as_whole_words_only(self):
        songs = [{"title": "moins de mois", "artist": "memoire", "album": None,
                  "track_number": 0, "path": "a"}]

        command = self.extract(
            songs, "mets moi la chanson moins s il te plait"
        )
        self.assertEqual(command.argument["annonce"]["requested_item"], "moins")

        command = self.extract(songs, "mets moi du memoire")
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
