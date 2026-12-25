"""
nlp/rules/intent.py
--------------
Intent detection using a list of keywords/trigger verbs.
Deliberately simple: a dictionary `{intent: [triggers]}` is more than
sufficient for an initial set of commands and has negligible CPU/RAM overhead.
"""

from reply.reply import REPLY
from nlp.utils import normalize

# Verbs / phrases that trigger the "play_music" intent
PLAY_MUSIC_TRIGGERS = [
    r"\bmets?(?:-moi)?\b",
    r"\bjoues?(?:-moi)?\b",
    r"\bje veux ecouter\b",
    r"\bpasse(?:-moi)?\b",
    r"\bencore\b",
    r"\bremet(?:s|tre|tez)?\b",
    r"\brejoue[rsz]?\b",
    r"\brelance[rsz]?\b",
    r"\brepete[rsz]?\b",
    r"\brecommence[rsz]?\b",
    r"\breecoute[rsz]?\b",
    r"\b(?:a|de) nouveau\b",
    r"\bune (?:nouvelle|autre) fois\b",
    r"\bpeux tu mettre\b",
    r"\bchanson\b",
    r"\bmusique\b",
    r"\btitre\b",
    r"\balbum\b",
    r"\bartistes?\b",
    r"\bgroupe\b",
]

# Verbs / phrases that trigger the "music_controls " intent
MUSIC_CONTROLE_TRIGGERS = [
    r"\bstop\b",
    r"\bpause\b",
    r"\breprend\b",
    r"\bcontinue\b",
    r"\bson\b",
    r"\bvolume\b",
    r"\bset\b",  
    r"\barrete\b",
    r"\bcoupe\b", 
]

EXIT_TRIGGERS = [
    r"\bau revoir\b",
    r"\bbye bye\b",
    r"\bciao\b", 
]

AI_AGENT_TRIGGERS = [
    r"\bdemande a ollama\b",
]

LAUNCH_PROGRAM_TRIGGERS = [
    r"\bapplication\b",
]

# Future intentions (roadmap): pause_music, next_track, volume_up, ...
# Simply add an entry here + a dedicated extractor if needed.
INTENTS = {
    'launch_program': LAUNCH_PROGRAM_TRIGGERS,
    'music_control': MUSIC_CONTROLE_TRIGGERS,
    'play_music': PLAY_MUSIC_TRIGGERS,
    'exit': EXIT_TRIGGERS,
    'reply': [rf"\b{x['quote']}\b" for x in REPLY()],
    'ai_agent': AI_AGENT_TRIGGERS,
}
