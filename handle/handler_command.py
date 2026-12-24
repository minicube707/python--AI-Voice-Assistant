"""
handle/handler_command.py
------------------------
Translates a structured Command (intent=play_music)
into a concrete action on the music player or other
intents (pause_music, next_track, volume_up, ...).
"""

from __future__ import annotations

import logging

from nlp.command import Command

from ai_agent.ai_agent import AIAgent
from exit_command.exit_command import exit_command
from music.music_controls.music_controls import music_controls
from music.music_player.music_player import MusicPlayer
from reply.reply import reply_to_the_quote
from speech.sentences import split_sentences
from speech.tts import TextToSpeech
from launch_program.launch_program import launch_program

logger = logging.getLogger("handle_command")


def handle_music_controls(command: Command, player: MusicPlayer) -> dict:
    return music_controls(command, player)


def handle_play_music(command: Command, player: MusicPlayer, tts: TextToSpeech) -> dict:

    if command.status == "ok" and command.argument['replay']:
        if player.last_command is None:
            tts.speak_french("Désolé, je n'ai rien à rejouer")
            return {"status": "ignored", "reason": "nothing to replay"}

        command = player.last_command

    annonce = command.argument.get("annonce", {})

    type_playing = annonce.get("type_playing")
    requested_item = annonce.get("requested_item")
    type_source = annonce.get("type_source")
    context_item = annonce.get("context_item")

    title = requested_item if type_playing == "title" else None
    album = requested_item if type_playing == "album" else None
    artist = None
    
    if type_source == 'album':
        album = context_item
    elif type_source == 'artist':
        artist = context_item

    if command.status == "ok":
        player.pause()

        tts.announce_play_music(
            title,
            album,
            artist
        )

        return player.play(command)

    elif command.status == "not_found":
        logger.warning(
            "Aucun morceau trouvé pour title=%s album=%s artist=%s",
            title,
            album,
            artist
        )

        was_playing = player._is_playing

        player.pause()
        tts.speak_french("Désolé, je n'ai pas trouve la musique")

        if was_playing:
            player.resume()

        return {
            "status": "ignored",
            "reason": f"music not found: {command.status}"
        }


def handle_exit_command(tts: TextToSpeech):
    exit_command(tts)


def handle_reply(command: Command, player: MusicPlayer, tts: TextToSpeech) -> dict:

    if command.status == "ok":
        return reply_to_the_quote(command, player, tts)

    logger.warning(
        "Aucune citation trouvé pour text=%s",
        command.text
    )

    was_playing = player._is_playing

    player.pause()
    tts.speak_french("Désolé, je ne connais pas cette citation")

    if was_playing:
        player.resume()

    return {"status": "ignored", "reason": f"citation non supporté: {command.intent}"}


def handle_error(command: Command,player: MusicPlayer, tts: TextToSpeech) -> dict:

    was_playing = player._is_playing
    
    logger.warning(
        "Aucune intent trouvé pour text=%s",
        command.text
    )

    player.pause()
    tts.speak_french("Désolé, je n'ai pas compris votre requête")
    
    if was_playing:
        player.resume()
    
    return {"status": "ignored", "reason": f"intent non supporté: {command.intent}"}


def handle_ai_agent(command: Command,
        player: MusicPlayer,
        tts: TextToSpeech,
        ai_agent: AIAgent
    ) -> dict:
    
    was_playing = player._is_playing
    player.pause()

    sentences = []

    try:
        # Each sentence is read while the model generates the next ones
        for sentence in split_sentences(ai_agent.call_agent(command.argument['query'])):
            sentences.append(sentence)
            tts.speak_french(sentence)

    except Exception as e:
        logger.exception("Désolé, je n'arrive pas à joindre l'agent: %s", e)

        tts.speak_french("Désolé, je n'arrive pas à joindre l'agent")

        if was_playing:
            player.resume()

        return {
            "status": "error",
            "reason": "Can't connect to the agent"
        }

    if was_playing:
        player.resume()

    return {
        "status": "call_agent",
        "query": command.argument['query'],
        "answer": " ".join(sentences)
    }


def handle_launch_program(command: Command,
        player: MusicPlayer,
        tts: TextToSpeech
    ) -> dict:
    return launch_program(command, player, tts)


def handler_command(
        command: Command,
        player: MusicPlayer,
        tts: TextToSpeech,
        ai_agent: AIAgent
    ) -> dict:
    """Apply the action to the differents module.

    Args:
        command (Command): Command containing the action to execute.
        player (MusicPlayer): Music player on which to apply the action.
        tts (TextToSpeech): Model that speech the action of the programm

    Returns:
        dict: A result dictionary containing the status of the operation.
            The exact contents depend on the selected control handler.
    """

    if command.intent == "play_music" :
       return handle_play_music(command, player, tts)

    if command.intent == 'music_control':
        return handle_music_controls(command, player)
    
    if command.intent == 'exit':
        player.pause()
        handle_exit_command(tts)

    if command.intent == 'reply':
        return handle_reply(command, player, tts)

    if command.intent == 'ai_agent':
        return handle_ai_agent(command, player, tts, ai_agent)

    if command.intent == 'launch_program':
        return handle_launch_program(command, player, tts)

    return handle_error(command, player, tts)


