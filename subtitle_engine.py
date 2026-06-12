import os
import re
from typing import Dict, Iterable, List

from analyzer import segundos_para_tempo
from scorer import normalize_text


def _ass_time(seconds: float) -> str:
    stamp = segundos_para_tempo(seconds).replace(",", ".")
    hours, minutes, rest = stamp.split(":")
    whole, millis = rest.split(".")
    centis = int(round(int(millis) / 10))
    return f"{int(hours)}:{minutes}:{whole}.{centis:02d}"


def _escape_ass(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("\n", " ")
        .strip()
    )


def _highlight_keywords(text: str, keywords: Iterable[str]) -> str:
    escaped = _escape_ass(text.upper())
    normalized_keywords = {normalize_text(keyword).upper() for keyword in keywords}
    if not normalized_keywords:
        return escaped

    words = escaped.split()
    rendered_words = []
    for word in words:
        clean = normalize_text(re.sub(r"[^\w]", "", word)).upper()
        if clean in normalized_keywords:
            rendered_words.append(r"{\c&H00D4FF&\3c&H111111&\bord5}" + word + r"{\rPremium}")
        else:
            rendered_words.append(word)
    return " ".join(rendered_words)


def write_premium_ass(
    subtitles: List[Dict],
    output_path: str,
    duration: float,
    keywords: Iterable[str],
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Premium, Montserrat Black, 78, &H00FFFFFF, &H0000D4FF, &H00111111, &HAA000000, -1, 0, 0, 0, 100, 100, 0, 0, 1, 4, 3, 2, 72, 72, 260, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events = []
    for subtitle in subtitles:
        start = max(0.0, float(subtitle["start"]))
        end = min(duration, float(subtitle["end"]))
        if end <= start:
            continue

        text = _highlight_keywords(subtitle["text"], keywords)
        animated = r"{\fscx90\fscy90\t(0,100,\fscx100\fscy100)\blur0.6}" + text
        events.append(
            f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Premium,,0,0,0,,{animated}"
        )

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(header + "\n".join(events))

    return output_path
