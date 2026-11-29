
import inspect
import unittest

from nlp.utils import normalize
from nlp.rules.rules import RulesEngine

from tests.test_music.assert_command_equal import assert_command_equal
from tests.test_music.catalog import CATALOG
from tests.test_music.utils import expected_command, songs_from_catalog, debug_result

class TestMusicFind(unittest.TestCase):

    DISPLAY_RESULTS = False

    @classmethod
    def setUpClass(cls):
        cls.engine = RulesEngine()
        cls.engine.catalog = CATALOG

    def test_all(self):
        tests = [
            test_play_title,
            test_play_album,
            test_play_artist,
            test_play_albums,
            test_play_refine_title,
            test_play_refine_album,
            test_play_refine_artist,
            test_play_title_with_artist,
            test_play_title_with_album,
            test_unknown_title,
            test_unknown_album, 
            test_unknown_artist,
            test_replay_music
        ]

        for test in tests:
            with self.subTest(test=test.__name__):
                test(self, self.DISPLAY_RESULTS)


def test_play_title(self, display):
    song = CATALOG[0]

    test_sentence = "Met la musique musique1"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_playing="title",
        requested_item="musique1",
        songs=[song],
        text=normalize(test_sentence)
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_play_album(self, display):
    songs = songs_from_catalog(
        CATALOG,
        album="album1",
    )

    test_sentence = "Met l'album album1"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_playing="album",
        requested_item="album1",
        songs=songs,
        text=normalize(test_sentence)
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_play_artist(self, display):
    songs = songs_from_catalog(
        CATALOG,
        artist="artist2",
    )

    test_sentence = "Met l'artiste artist2"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_source='artist',
        context_item='artist2',
        songs=songs,
        text=normalize(test_sentence),
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_play_refine_title(self, display):
    song = CATALOG[0]

    test_sentence = "Met la musique musique_1"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_playing="title",
        requested_item="musique1",
        songs=[song],
        text=normalize(test_sentence)
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_play_refine_album(self, display):
    songs = songs_from_catalog(
        CATALOG,
        album="album1",
    )

    test_sentence = "Met l'album album_1"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_playing="album",
        requested_item="album1",
        songs=songs,
        text=normalize(test_sentence)
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_play_refine_artist(self, display):
    songs = songs_from_catalog(
        CATALOG,
        artist="artist2",
    )

    test_sentence = "Met l'artiste artist_2"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_source='artist',
        context_item='artist2',
        songs=songs,
        text=normalize(test_sentence),
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)
    

def test_play_albums(self, display):
    test_cases = [
        {
            "name": "album1",
            "type_playing": "album",
            "songs": songs_from_catalog(
                CATALOG,
                album="album1",
            ),
        },
        {
            "name": "album2",
            "type_playing": "album",
            "songs": songs_from_catalog(
                CATALOG,
                album="album2",
            ),
        },
        {
            "name": "album3",
            "type_playing": "album",
            "songs": songs_from_catalog(
                CATALOG,
                album="album3",
            ),
        },
    ]

    for case in test_cases:
        with self.subTest(name=case["name"]):
            
            test_sentence = f"Met l'album {case['name']}"
            result = self.engine.understand(test_sentence)

            expected = expected_command(
                type_playing=case["type_playing"],
                requested_item=case["name"],
                songs=case["songs"],
                text=normalize(test_sentence)
            )

            debug_result(
                inspect.currentframe().f_code.co_name,
                result,
                test_sentence,
                display
            )
            assert_command_equal(self, result, expected)


def test_play_title_with_artist(self, display):
    test_sentences = [
        "Met la musique musique1 de artist1",
        "Met la musique musique1 de l'artiste artist1",
        "Met la musique musique1 de artist2",
        "Met la musique musique1 de l'artiste artist2"
    ]

    test_artist1 = songs_from_catalog(
        CATALOG,
        title="musique1",
        artist="artist1",
    )

    test_artist2 = songs_from_catalog(
        CATALOG,
        title="musique1",
        artist="artist2",
    )

    test_cases = [
        test_artist1,
        test_artist1,
        test_artist2,
        test_artist2
    ]

    for test_sentence, case in zip(test_sentences, test_cases):
        with self.subTest(sentence=test_sentence):
            result = self.engine.understand(test_sentence)

            expected = expected_command(
                type_playing="title",
                requested_item=case[0]['title'],
                type_source='artist',
                context_item=case[0]['artist'],
                songs=case,
                text=normalize(test_sentence),
            )

            debug_result(
                inspect.currentframe().f_code.co_name,
                result,
                test_sentence,
                display
            )
            assert_command_equal(self, result, expected)


def test_play_title_with_album(self, display):
    test_sentences = [
        "Met la musique musique1 de album1",
        "Met la musique musique1 de l'album album1",
    ]
    
    song = songs_from_catalog(
        CATALOG,
        title="musique1",
        album="album1",
    )

    for test_sentence in test_sentences:
        with self.subTest(sentence=test_sentence):
            result = self.engine.understand(test_sentence)

            expected = expected_command(
                type_playing="title",
                requested_item="musique1",
                type_source='album',
                context_item='album1',
                songs=song,
                text=normalize(test_sentence)
            )

            debug_result(
                inspect.currentframe().f_code.co_name,
                result,
                test_sentence,
                display
            )
            assert_command_equal(self, result, expected)


def test_unknown_title(self, display):

    test_sentence = "Met la musique pas musique"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_playing="title",
        requested_item="pas musique",
        songs=[],
        status="not_found",
        text=normalize(test_sentence)
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_unknown_album(self, display):

    test_sentence = "Met la l'album cette album n existe pas"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_playing="album",
        requested_item="pas d album",
        songs=[],
        status="not_found",
        text=normalize(test_sentence)
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_unknown_artist(self, display):

    test_sentence = "Met l'artiste pas d artiste"
    result = self.engine.understand(test_sentence)

    expected = expected_command(
        type_source='artist',
        context_item='pas d artiste',
        status="not_found",
        text=normalize(test_sentence),
    )

    debug_result(
        inspect.currentframe().f_code.co_name,
        result,
        test_sentence,
        display
    )
    assert_command_equal(self, result, expected)


def test_replay_music(self, display):
    test_sentences = [
        "Remets la musique",
        "Rejoue la musique",
        "encore",
    ]
    
    song = songs_from_catalog(
        CATALOG,
        title="musique1",
        album="album1",
    )

    for test_sentence in test_sentences:
        with self.subTest(sentence=test_sentence):
            result = self.engine.understand(test_sentence)

            expected = expected_command(
                replay=True,
                text=normalize(test_sentence)
            )
            debug_result(
                inspect.currentframe().f_code.co_name,
                result,
                test_sentence,
                display
            )
            assert_command_equal(self, result, expected)