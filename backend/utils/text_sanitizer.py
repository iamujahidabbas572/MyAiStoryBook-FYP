"""
Sanitize LLM output from Ollama to ensure valid JSON parsing.

Ollama sometimes injects ANSI escape codes and outputs unescaped control
characters (literal newlines, tabs) inside JSON string values, which causes
json.loads() to fail with "Invalid control character" errors.
"""
import re


# Matches ANSI escape sequences (colors, cursor movement, etc.)
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")


def strip_ansi(text: str) -> str:
    """Remove all ANSI escape sequences from text."""
    return _ANSI_RE.sub("", text)


def fix_json_control_chars(text: str) -> str:
    """
    Escape illegal control characters that appear *inside* JSON string values.

    JSON spec only allows \\n, \\r, \\t, etc. as escaped sequences — literal
    control chars (0x00-0x1F) except already-escaped ones are invalid.
    This function replaces them with their proper JSON escape sequences.
    """
    # Strategy: replace raw control characters (except legitimate ones)
    # that Ollama leaves unescaped inside string values.

    def _escape_control(match):
        ch = match.group(0)
        # Map common ones to their readable escape
        mapping = {
            "\n": "\\n",
            "\r": "\\r",
            "\t": "\\t",
            "\b": "\\b",
            "\f": "\\f",
        }
        if ch in mapping:
            return mapping[ch]
        # For other control chars, use unicode escape
        return f"\\u{ord(ch):04x}"

    # We need to only fix control chars INSIDE JSON string values.
    # Approach: find all JSON string literals and fix control chars within them.
    # A JSON string is delimited by unescaped double quotes.

    result = []
    in_string = False
    i = 0
    while i < len(text):
        ch = text[i]

        if ch == '"' and (i == 0 or text[i - 1] != '\\'):
            # Toggle string state
            in_string = not in_string
            result.append(ch)
            i += 1
        elif in_string and ord(ch) < 0x20:
            # This is an illegal control character inside a JSON string
            mapping = {
                "\n": "\\n",
                "\r": "\\r",
                "\t": "\\t",
                "\b": "\\b",
                "\f": "\\f",
            }
            result.append(mapping.get(ch, f"\\u{ord(ch):04x}"))
            i += 1
        else:
            result.append(ch)
            i += 1

    return "".join(result)


def sanitize_llm_json(raw: str) -> str:
    """
    Full sanitization pipeline for LLM output that should be JSON:
    1. Strip ANSI escape codes
    2. Fix control characters inside JSON string values
    """
    text = strip_ansi(raw)
    text = fix_json_control_chars(text)
    return text
