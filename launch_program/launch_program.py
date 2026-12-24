import os
import re
import subprocess

from dotenv import dotenv_values

from nlp.command import Command
from speech.tts import TextToSpeech
from music.music_player.music_player import MusicPlayer

APPLICATION = ["chrome", "brave", "discord", "vscodium"]
WEBSITE = ["youtube", "github"]


def extract_launch_program(text: str) -> Command:

    application = ""
    website = ""

    for item in APPLICATION:

        if re.search(
            rf"\b{re.escape(item)}\b",
            text,
            re.IGNORECASE
        ):
        
            application = item

    for item in WEBSITE:

        if re.search(
            rf"\b{re.escape(item)}\b",
            text,
            re.IGNORECASE
        ):
        
            website = item

    if website or application:
        return Command(
            argument={'application': application, 'website': website},
            status="ok"
        )

    return Command(status="error")



def launch_program(command: Command,
        player: MusicPlayer,
        tts: TextToSpeech
    ) -> dict:

    if not command.argument:

        resume = player._is_playing
        player.pause()

        tts.speak_french("Désolé, je ne connais pas cette application")

        if resume:
            player.resume()

        return {
            "status": "error",
            "description": f"Application unknow"
        }
    
    program_path = [value for key, value in dotenv_values(".env").items() if key == f"{command.argument['application'].upper()}_PATH"]
    program_path = program_path[0] if program_path else ""

    website = command.argument['website']
    website_url = f"https://www.{website}.com" if website else ""

    if website and not program_path:
        program_path = os.environ["CHROME_PATH"]


    if not os.path.exists(program_path):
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
        return {
            "status": "error",
            "description": "Application not found"
        }

    except Exception as e:
        return {
            "status": "error",
            "description": str(e)
        }