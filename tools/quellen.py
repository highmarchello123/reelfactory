"""Quellen abrufen und Sätze zu Stichworten zeigen (zum Auswählen wörtlicher Belege)."""
import json
import re

from reelfactory import agents, config

URLS = [
    "https://de.wikipedia.org/wiki/Cornelis_Jacobszoon_Drebbel",
    "https://en.wikipedia.org/wiki/Cornelis_Drebbel",
    "https://en.wikipedia.org/wiki/Turtle_(submersible)",
    "https://www.history.com/this-day-in-history/september-7/worlds-first-submarine-attack",
    "https://de.wikipedia.org/wiki/Brandtaucher",
    "https://www.planet-wissen.de/technik/schifffahrt/geschichte_der_u_boote/index.html",
    "https://en.wikipedia.org/wiki/USS_Holland_(SS-1)",
    "https://www.history.navy.mil/research/histories/ship-histories/danfs/h/holland-i.html",
    "https://www.history.com/articles/9-groundbreaking-early-submarines",
]
KEYS = r"Drebbel.{0,80}(Leder|leather|1620|U-Boot|submarine)|leather|Turtle.{0,60}(1776|crank)|HMS Eagle|Brandtaucher.{0,80}1851|drei (Mann|Personen)|Holland.{0,80}1900|1900.{0,80}Holland"

pages = {}
for u in URLS:
    try:
        pages[u] = agents.fetch_text(u)
    except Exception as e:
        print("FEHLT", u, e)
(config.DATA / "uboot_pages.json").write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
for u, t in pages.items():
    print("\n###", u, len(t))
    hits = [s.strip() for s in re.split(r"(?<=[.!?]) ", t) if re.search(KEYS, s) and 30 < len(s) < 260]
    for s in hits[:7]:
        print(" -", s)
