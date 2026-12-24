import re

from nlp.command import Command

MAX_VOLUME = 100
MIN_VOLUME = 0

VOLUME_PATTERN = re.compile(r"(\d+)\s*(?:%|pour cent)?")
MAX_PATTERN = re.compile(r"\b(?:maximum|max|a fond)\b")
MIN_PATTERN = re.compile(r"\b(?:minimum|mini)\b")

# "monte a 30" gives the volume to reach, "monte de 30" gives a step
TARGET_PATTERN = re.compile(r"\b(?:a|sur) \d+")


def extract_volume(sentence: str) -> int | None:
    """Return the first number found in the sentence, or None.

    Without a number, "maximum" and "minimum" are converted to a volume.
    """

    match = VOLUME_PATTERN.search(sentence)

    if match:
        return int(match.group(1))

    if MAX_PATTERN.search(sentence):
        return MAX_VOLUME

    if MIN_PATTERN.search(sentence):
        return MIN_VOLUME

    return None


def create_volume_command(action: str, sentence: str) -> Command:
    """Build the Command of a volume action, with the value of the sentence.

    Args:
        action: ``"volume"``, ``"increase_volume"`` or ``"decrease_volume"``.
        sentence: The normalized sentence.

    Returns:
        Command: ``volume`` holds the volume to reach (``"volume"`` action),
            ``step`` how much to add or remove (the two other actions).
    """

    value = extract_volume(sentence)

    if action == "volume":
        return Command(argument={"action": "volume", "volume": value})

    if value is None:
        return Command(argument={"action": action})

    # No number means that the value comes from "maximum" or "minimum"
    has_number = VOLUME_PATTERN.search(sentence)

    if TARGET_PATTERN.search(sentence) or not has_number:
        return Command(argument={"action": "volume", "volume": value})

    return Command(argument={"action": action, "step": value})
