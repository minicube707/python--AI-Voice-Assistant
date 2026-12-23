"""
main.py
-------
Main file
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

from voice_assistant.voice_assistant import VoiceAssistant
from parse.parse_file import parse_file
from nlp.neural.training import train_intent_classifier
from music.music_controls.training import train_music_controls

load_dotenv()


def setup_logging(cfg: dict):
    log_cfg = cfg.get("logging", {})

    log_file = log_cfg.get("file", "assistant.log")

    formatter = logging.Formatter(
        "%(asctime)s "
        "[%(levelname)s] "
        "%(name)s: %(message)s"
    )

    # Terminal: WARNING and higher only
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    handlers = [console_handler]

    # File : All logs
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(
            log_file,
            encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)

        handlers.append(file_handler)

   # The root logger must accept all levels
    logging.basicConfig(
        level=logging.DEBUG,
        handlers=handlers,
    )



def main():

    parser = argparse.ArgumentParser(description="Local voice assistant")

    parser.add_argument("--config", default="config/config.yaml")
    parser.add_argument("--parse", action="store_true", help="Parse the music file")
    parser.add_argument(
        "--train",
        nargs="?",
        const="all",
        choices=["all", "intents", "controls"],
        help="Train the neural models (default: all)",
    )
    parser.add_argument(
        "-f", "--force",
        action="store_true",
        help="Force a full rescan of the music folder (ignore the cache). Requires --parse",
    )

    args = parser.parse_args()

    # Reject --force on its own: it only modifies the behavior of --parse
    if args.force and not args.parse:
        parser.error("--force/-f can only be used together with --parse")

    # -------------------------------------------------------------
    # Configuration
    # -------------------------------------------------------------

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # -------------------------------------------------------------
    # Parse musique
    # -------------------------------------------------------------

    if args.parse:
        parse_file(
            cfg["music_library"]["catalog_path"],
            cfg["player"]["music_dir"],
            force=args.force)
        return

    # -------------------------------------------------------------
    # Train Neural Engine
    # -------------------------------------------------------------

    if args.train:
        if args.train in ("all", "intents"):
            train_intent_classifier()
        if args.train in ("all", "controls"):
            train_music_controls()
        return

    # -------------------------------------------------------------
    # Logging
    # -------------------------------------------------------------

    setup_logging(cfg)
    logger = logging.getLogger("main")

    # -------------------------------------------------------------
    # Assistant
    # -------------------------------------------------------------

    logger.info("Creating VoiceAssistant...")
    assistant = VoiceAssistant(cfg)

    # -------------------------------------------------------------
    # Run
    # -------------------------------------------------------------
    assistant.run()


if __name__ == "__main__":
    main()
