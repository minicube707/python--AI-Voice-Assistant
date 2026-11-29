
import json
import functools

from nlp.command import Command


def expected_command(
    *,
    type_playing="",
    requested_item="",
    type_source="",
    context_item="",
    songs=None,
    status="ok",
    text,
    replay=False,
):
    argument = {"replay": replay}

    if not replay:
        argument.update({
            "list_song": songs if songs is not None else [],
            "annonce": {
                "type_playing": type_playing,
                "requested_item": requested_item,
                "type_source": type_source,
                "context_item": context_item,
            },
        })

    return Command(
        intent="play_music",
        argument=argument,
        text=text,
        status=status,
    )


def songs_from_catalog(
        catalog,
        *,
        title=None,
        album=None,
        artist=None,
    ):


    songs = catalog

    if title is not None:
        songs = [
            song for song in songs
            if song["title"] == title
        ]

    if album is not None:
        songs = [
            song for song in songs
            if song["album"] == album
        ]

    if artist is not None:
        songs = [
            song for song in songs
            if song["artist"] == artist
        ]

    return songs


def debug_result(func, result, sentence, display):
    if display:
        print("\n" + "*" * 30)
        print(f"Test function: {func}:")
        print(f"Sentence: {sentence}")
        print(result)
