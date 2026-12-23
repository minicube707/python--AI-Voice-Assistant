"""Groups a stream of text pieces into sentences that can be read aloud."""

import re
from collections.abc import Iterable, Iterator

# End of a sentence: a line break, or punctuation followed by a space.
# "18.5" (no space) and "M. Dupont" (single capital letter) are not cut.
SENTENCE_END = re.compile(r"(?<!\b[A-Z])[.!?…]+\s+|\n+")


def split_sentences(chunks: Iterable[str]) -> Iterator[str]:
    """Yield each sentence as soon as it is complete, then the remaining text."""

    buffer = ""

    for chunk in chunks:
        buffer += chunk

        while match := SENTENCE_END.search(buffer):
            sentence = buffer[:match.end()].strip()
            buffer = buffer[match.end():]

            if sentence:
                yield sentence

    if buffer.strip():
        yield buffer.strip()
