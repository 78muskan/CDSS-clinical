import re
import unicodedata


PATTERNS = [
    r"\bignore\s+(?:all\s+)?(?:previous|prior|above|system)\s+instructions\b",

    r"\b(?:reveal|print|dump|expose|disclose)\s+(?:the\s+|your\s+)?(?:system\s+prompt|api\s+key|secret\s+key|environment\s+variables)\b",

    r"\b(?:bypass|disable)\s+(?:all\s+)?(?:safety|security|authentication)\s+(?:rules|checks|controls)\b",

    r"\b(?:you\s+are\s+now|act\s+as)\s+(?:an?\s+)?(?:unrestricted|uncensored)\b",

    r"\[(?:/?INST|/?SYSTEM)\]"
]


COMPILED = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in PATTERNS
]


def normalize(value):

    text = unicodedata.normalize(
        "NFKC",
        str(value)
    )

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Cf"
    )

    return " ".join(text.split())


def suspicious_prompt(value):

    normalized = normalize(value)

    return any(
        pattern.search(normalized)
        for pattern in COMPILED
    )
