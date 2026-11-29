"""Shared fakes: nothing here touches the audio devices, VLC or the network."""

from unittest.mock import Mock, patch

from music.music_player.music_player import MusicPlayer


def fake_audio(test_case) -> MusicPlayer:
    """Return a real MusicPlayer whose VLC backend and files are faked."""

    vlc = patch("music.music_player.music_player.vlc").start()
    patch("music.music_player.music_player.os.path.isfile", return_value=True).start()
    test_case.addCleanup(patch.stopall)

    vlc.MediaList.return_value.count.return_value = 1
    media_player = vlc.MediaListPlayer.return_value.get_media_player.return_value
    media_player.audio_get_volume.return_value = 50

    return MusicPlayer("music_dir")


def fake_tts() -> Mock:
    return Mock(spec=["speak_french", "speak_english", "speak_mixed", "announce_play_music"])
