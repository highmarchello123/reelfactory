import json, re
from reelfactory import config
P = json.loads((config.DATA / "uboot_pages.json").read_text(encoding="utf-8"))
for u, pat in [("de.wikipedia.org/wiki/Brandtaucher", r"1851|Besatzung|Bauer|sank|Mann|auftauch"),
               ("planet-wissen", r"Brandtaucher|Bauer|Drebbel|1620"),
               ("Turtle_(submersible)", r"crank|screw|failed|drill|one-man|single"),
               ("history.com/this-day", r"screw|bore|failed|crank|copper|iron"),
               ("9-groundbreaking", r"Brandtaucher|Bauer|crank|Holland"),
               ("de.wikipedia.org/wiki/Cornelis", r"1620|Leder|Ruder")]:
    for url, t in P.items():
        if u in url:
            print("\n###", url)
            for s in [s for s in re.split(r"(?<=[.!?]) ", t) if re.search(pat, s) and 30 < len(s) < 300][:9]:
                print(" -", s.strip())
