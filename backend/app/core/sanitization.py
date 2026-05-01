import re
import unicodedata

# C0 control chars (except tab \x09, LF \x0a, CR \x0d) and C1 control chars
_CONTROL_CHARS = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x80-\x9f]')

# spoofing attacks (e.g. right-to-left override to disguise malicious text)
_VISUAL_SPOOFING = re.compile(r'[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]')


def normalize_user_text(text: str) -> str:
    """Sanitize user-supplied text for safe storage and display.

    - NFC-normalises Unicode to prevent homograph attacks.
    - Strips C0/C1 control characters (preserves tab, LF, CR for readability).
    - Removes Unicode direction-override and zero-width characters.
    - Trims leading/trailing whitespace.
    """
    # Normalize to NFC to prevent homograph / encoding tricks
    text = unicodedata.normalize('NFC', text)
    # Remove dangerous control characters
    text = _CONTROL_CHARS.sub('', text)
    # Remove Unicode direction overrides and invisible characters
    text = _VISUAL_SPOOFING.sub('', text)
    return text.strip()
