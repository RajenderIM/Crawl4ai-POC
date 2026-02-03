import hashlib
import re

# we can select content based on our preference
def select_content_for_hash(result) -> str:
    if result.cleaned_html:
        return result.markdown

    return result.html or ""


# TO compute hash for Markdown to detect changes
def compute_hash(content: str) -> str:
    """
    Incrementally enhanced hash function.
    - Preserves meaningful data (dates, IDs, numbers)
    - Removes volatile time / countdown / UI noise
    - Designed for continuous R&D extension
    """

    if not content:
        return ""

    text = content.lower()

    # ==================================================
    # 1️⃣ Existing time-related phrases (KEEPING yours)
    # ==================================================
    TIME_PHRASES = [
        r"time\s*left",
        r"time\s*remaining",
        r"days?\s*left",
        r"days?\s*remaining",
        r"hours?\s*left",
        r"minutes?\s*left",
        r"bid\s*closes\s*in",
        r"closing\s*in",
        r"expires?\s*in",
    ]

    for pattern in TIME_PHRASES:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # ==================================================
    # 2️⃣ Existing duration formats (KEEPING yours)
    # ==================================================
    DURATION_PATTERNS = [
        r"\b\d+\s*d\s*\d*\s*h?\s*\d*\s*m?\b",   # 35d 06h 03m
        r"\b\d+\s*days?\s*\d*\s*hours?\b",     # 2 days 4 hours
        r"\b\d+\s*h\s*\d*\s*m\b",               # 12h 30m
        r"\b\d+:\d+:\d+\b",                     # 01:23:45
        r"\b\d+:\d+\b",                         # 12:30
    ]

    for pattern in DURATION_PATTERNS:
        text = re.sub(pattern, "", text)

    # ==================================================
    # 3️⃣ NEW: remove mixed duration phrases
    #     (your new case)
    # ==================================================
    ENHANCED_DURATION_PATTERNS = [
        r"\b\d+\s*(days?|hours?|minutes?|seconds?)\b",
        r"\b\d+:\d+\s*(hours?|minutes?)\b",
        r"\b\d+\s*[dhms]\b",
        r"\b\d+\s*[dhms]\s*\d+\s*[dhms]\b",
        r"\b(?:\d+\s*[dhms]\s*){1,5}\b"
    ]

    for pattern in ENHANCED_DURATION_PATTERNS:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # ==================================================
    # 4️⃣ NEW: remove volatile UI rows
    # ==================================================
    VOLATILE_LINES = [
        r"version\s+current\s+record.*",
    ]

    for pattern in VOLATILE_LINES:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # ==================================================
    # 5️⃣ NEW: cleanup timer separators
    # ==================================================
    text = re.sub(r"\s*[|•·→←]\s*", " ", text)

    # ==================================================
    # 6️⃣ KEEP: normalize whitespace (your original step)
    # ==================================================
    text = re.sub(r"\s+", "", text)

    # ==================================================
    # 7️⃣ KEEP: stable hash
    # ==================================================
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


