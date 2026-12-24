import logging
import os
import re
import subprocess

from dotenv import dotenv_values

from nlp.command import Command
from speech.tts import TextToSpeech
from music.music_player.music_player import MusicPlayer

logger = logging.getLogger("launch_program")

# Name -> pattern: the speech-to-text may write some names in two words
APPLICATION = {
    "chrome": r"chrome",
    "brave": r"brave",
    "discord": r"discord",
    "vscodium": r"vs ?codium",
}
WEBSITE = {
    "youtube": r"you ?tube",
    "github": r"git ?hub",
}


def find_name(names: dict[str, str], text: str) -> str:
    """Return the first name whose pattern is in the text, or an empty string."""

    for name, pattern in names.items():
        if re.search(rf"\b{pattern}\b", text, re.IGNORECASE):
            return name

    return ""


def extract_launch_program(text: str) -> Command:

    application = find_name(APPLICATION, text)
    website = find_name(WEBSITE, text)

    if website or application:
        return Command(
            argument={'application': application, 'website': website},
            status="ok"
        )

    return Command(status="error")


def speak_error(player: MusicPlayer, tts: TextToSpeech, sentence: str):
    """Pause the music while the error is read aloud."""

    resume = player._is_playing
    player.pause()

    tts.speak_french(sentence)

    if resume:
        player.resume()


def launch_program(command: Command,
        player: MusicPlayer,
        tts: TextToSpeech
    ) -> dict:

    if not command.argument:

        speak_error(player, tts, "Désolé, je ne connais pas cette application")

        return {
            "status": "error",
            "description": f"Application unknow"
        }
    
    program_path = [value for key, value in dotenv_values(".env").items() if key == f"{command.argument['application'].upper()}_PATH"]
    program_path = program_path[0] if program_path else ""

    website = command.argument['website']
    website_url = f"https://www.{website}.com" if website else ""

    if website and not program_path:
        program_path = os.environ.get("CHROME_PATH", "")


    if not os.path.exists(program_path):

        speak_error(player, tts, "Désolé, je ne trouve pas le chemin de cette application")

        return {
            "status": "error",
            "description": f"The PATH {program_path} is not set or the program doesn't exist"
        }

    try:
        subprocess.Popen([
            program_path,
            website_url
        ])

        
        return {
            "status": "ok",
            "launch": f"Application {program_path   } launched"
        }

    except FileNotFoundError:
        logger.exception("Program not found: %s", program_path)
        speak_error(player, tts, "Désolé, je ne trouve pas cette application")

        return {
            "status": "error",
            "description": "Application not found"
        }

    except Exception as e:
        logger.exception("Can't launch the program: %s", program_path)
        speak_error(player, tts, "Désolé, je n'arrive pas à lancer cette application")

        return {
            "status": "error",
            "description": str(e)
        }