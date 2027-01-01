"""Untertitel als ASS: kurze Wortgruppen, aktuelles Schlüsselwort hervorgehoben."""

# Sichere Zone für 1080x1920: unten und rechts liegen die Bedienelemente der Plattformen.
MARGIN_L, MARGIN_R, MARGIN_V, SIZE = 90, 150, 520, 92

HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Arial,{SIZE},&H00FFFFFF,&H00FFFFFF,&H00141414,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,2,{MARGIN_L},{MARGIN_R},{MARGIN_V},1
Style: Note,Arial,38,&H00FFFFFF,&H00FFFFFF,&H80000000,&H80000000,0,0,0,0,100,100,0,0,3,8,0,7,48,48,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(s):
    cs = int(round(s * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def chunks(words, max_words=3, max_chars=18):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or len(" ".join(cur + [w])) > max_chars):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


def events(lines):
    """lines: [(start, dauer, text)] -> [(start, ende, [wörter])]. Zeit nach Zeichenanteil."""
    out = []
    for start, dur, text, *_ in lines:
        parts = chunks(text.split())
        total = sum(len(" ".join(p)) + 1 for p in parts)
        t = start
        for p in parts:
            d = dur * (len(" ".join(p)) + 1) / total
            out.append((t, t + d, p))
            t += d
    return out


def build(lines, keywords, total, note=None):
    keys = {k.lower() for k in keywords}
    rows = []
    # Optionales 4. Feld: eigener Randabstand, damit der Text nichts Wichtiges verdeckt
    timed = [(e, l[3] if len(l) > 3 else 0) for l in lines for e in events([l])]
    for (start, end, words), margin in timed:
        text = " ".join(
            r"{\c&H2DD7FF&}" + w + r"{\c&HFFFFFF&}" if w.strip(".,:;!?„“\"").lower() in keys else w
            for w in (w.replace("{", "").replace("}", "").replace("\\", "") for w in words))
        pop = r"{\fscx80\fscy80\t(0,90,\fscx100\fscy100)}"
        rows.append(f"Dialogue: 0,{ts(start)},{ts(end)},Main,,0,0,{margin},,{pop}{text}")
    if note:
        rows.append(f"Dialogue: 1,{ts(0)},{ts(total)},Note,,0,0,0,,{note}")
    return HEADER + "\n".join(rows) + "\n"
