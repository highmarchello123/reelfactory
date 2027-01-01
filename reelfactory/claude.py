"""Drehbuch und Schlusskontrolle über Claude Code auf diesem PC (Anmeldung des Nutzers, kein API-Key).

Claude bekommt keine Werkzeuge zum Schreiben oder Ausführen. Beim Prüfen darf es nur im Ordner
des Videos lesen. Die Antwort gilt als fremde Eingabe und wird vor der Verwendung geprüft.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import agents, config, db

SHOTS = {
    "knocking": "Bunkertür von innen, es klopft, Staub fällt",
    "peephole": "Blick durch den Spion auf Tom und seinen Sohn Ben",
    "latch": "eigene Hand am Riegel der Tür",
    "door_open": "Tür geht auf, Tom und Ben stehen im kalten Licht",
    "enter": "Tom und Ben kommen herein, Tür knallt zu",
    "count_cans": "zehn Dosen auf dem Tisch werden gezählt, Schrift 10 TAGE",
    "split_cans": "Dosen werden geteilt, aus 10 TAGE wird 5 TAGE",
    "child": "Mia sitzt neben der Matratze, schaut erst dich an, dann nach unten",
    "kids": "Mia und Ben auf der Matratze reden miteinander",
    "thief": "Nacht, Tom schleicht an die Vorratsregale",
    "caught": "Tom im Taschenlampenlicht mit einer Dose in den Händen",
    "fever": "Ben liegt krank, deine Hand hält eine Tablette",
    "vote_pill": "Abstimmungstafel JA oder NEIN (als letzte Szene)",
}
SFX = {"whoosh", "pop", "creak", "hit", "thud", "ding", "knock", "heartbeat", "boom", "drip"}
CAST = {
    "Mia": {"voice_provider": "edge", "edge_voice": "de-DE-TanjaNeural", "edge_pitch": "+45Hz"},
    "Ben": {"voice_provider": "edge", "edge_voice": "de-AT-IngridNeural", "edge_pitch": "+40Hz"},
    "Tom": {"voice_provider": "edge", "edge_voice": "de-DE-ChristophNeural", "edge_pitch": "-6Hz"},
}


def exe():
    found = shutil.which("claude") or Path.home() / ".local" / "bin" / "claude.exe"
    if not Path(found).exists():
        raise RuntimeError("Claude Code ist auf diesem PC nicht installiert")
    return str(found)


def run(system, prompt, cwd, tools=""):
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "CLAUDECODE")}
    cmd = [exe(), "-p", "--safe-mode", "--restricted", "--strict-mcp-config", "--no-session-persistence",
           "--permission-prompts", "none", "--model", "sonnet", "--tools", tools, "--system-prompt", system]
    if tools:
        cmd += ["--allowedTools", tools]
    r = subprocess.run(cmd, input=prompt, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise RuntimeError("Claude hat nicht geantwortet: " + (r.stderr or r.stdout).strip()[-300:])
    m = re.search(r"\{.*\}", r.stdout, re.S)
    if not m:
        raise RuntimeError("Claude hat kein lesbares Ergebnis geliefert")
    return json.loads(m[0])


def previous():
    out = []
    for f in sorted((config.ROOT / "stories").glob("9min*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        out.append(s["title"] + ": " + " ".join(l for sc in s["scenes"] for l in sc["lines"]))
    return "\n".join(out)


def build_story(data):
    """Nur bekannte Felder und Werte übernehmen."""
    scenes = []
    for s in data.get("scenes", []):
        if s.get("shot") not in SHOTS:
            raise RuntimeError(f"Unbekannte Szene: {str(s.get('shot'))[:40]}")
        lines = [str(l) for l in s.get("lines", [])]
        who = [str(v) for v in s.get("voices", [])][:len(lines)]
        scene = {"set": "studio" if s["shot"].startswith("vote") else "bunker", "shot": s["shot"],
                 "mood": s.get("mood") if s.get("mood") in ("tense", "none", "build") else "none", "lines": lines,
                 "keywords": [str(k) for k in s.get("keywords", [])][:3],
                 "sfx": [[n, float(at)] for n, at in s.get("sfx", []) if n in SFX]}
        if any(v in CAST for v in who):
            scene["voices"] = who
        if s["shot"].startswith("vote"):
            scene["subtitle_margin"] = 430
        scenes.append(scene)
    title = str(data.get("title", "")).strip()[:90]
    return {"kind": "fiction", "note": "Gedankenspiel – keine echte Warnung", "style": "drama",
            "voice_style": "documentary", "claims": [], "sources": [], "cast": CAST,
            "hashtags": ["#waswärewenn", "#9minuten", "#gedankenspiel", "#3danimation", "#serie"],
            "slug": agents.slugify(title), "topic": title, "title": title,
            "caption": str(data.get("caption", ""))[:500], "description": "Was würdest du tun? Animiertes Gedankenspiel.",
            "pinned_comment": str(data.get("pinned_comment", ""))[:150], "cover_time": 1.5, "scenes": scenes}


def write_episode(wish):
    system = ("Du schreibst Drehbücher für die deutsche 3D-Serie «9 Minuten»: Ich-Perspektive, eine Familie im "
              "Bunker, am Ende stimmen die Zuschauer in den Kommentaren ab. Schweizer Schreibweise (ss statt ß). "
              "Nichts Blutiges, Kinder werden nicht verletzt. Antworte nur mit einem JSON-Objekt.")
    prompt = f"""Bisherige Folgen:
{previous()}

Wunsch für die neue Folge: {wish}

Verwende nur diese Szenenbilder: {json.dumps(SHOTS, ensure_ascii=False)}
Geräusche: {", ".join(sorted(SFX))}. Stimmung: tense, none oder build.
Sprecher je Zeile in "voices": "E" (Erzähler, spricht in Du-Form), "Mia", "Ben" oder "Tom".
7 bis 9 Szenen, insgesamt 60 bis 100 Wörter, jede Zeile höchstens 60 Zeichen.
Die erste Zeile ist ein Hook mit höchstens 9 Wörtern. Letzte Szene: vote_pill mit einer Ja/Nein-Frage
und der Bitte, die Antwort in die Kommentare zu schreiben.
Format: {{"title":"9 Minuten – Folge N: ...","caption":"","pinned_comment":"","scenes":[{{"shot":"","mood":"",
"lines":[""],"voices":["E"],"keywords":[""],"sfx":[["hit",0.2]]}}]}}"""
    story = build_story(run(system, prompt, config.ROOT / "stories"))
    problems = agents.check_script(story)
    if problems:
        raise RuntimeError("Drehbuch von Claude nicht brauchbar: " + "; ".join(problems))
    return story


def save_episode(wish):
    story = write_episode(wish)
    path = config.ROOT / "stories" / f"{story['slug']}.json"
    if path.exists():
        raise RuntimeError(f"Diese Folge gibt es schon: {story['title']}")
    path.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
    return story


def review(reel_id):
    from . import produce

    r = db.reel(reel_id)
    folder = produce.reel_dir(r["slug"])
    story = json.loads(r["story"])
    lines = "\n".join(f"{i + 1}. {' / '.join(s['lines'])}" for i, s in enumerate(story["scenes"]))
    data = run("Du bist die strenge Schlusskontrolle für kurze 3D-Videos. Antworte nur mit einem JSON-Objekt.",
               f"Lies das Bild contact.jpg (Einzelbilder des fertigen Videos) und vergleiche mit dem Sprechertext:\n"
               f"{lines}\n\nPrüfe: passt das Bild zum Text, ist etwas kaputt, abgeschnitten, unlesbar oder "
               f"unfreiwillig komisch? Kurze, konkrete Sätze auf Deutsch.\n"
               f'Format: {{"ok": true, "fazit": "", "punkte": [""]}}', folder, "Read")
    result = {"ok": bool(data.get("ok")), "fazit": str(data.get("fazit", ""))[:400],
              "punkte": [str(p)[:250] for p in data.get("punkte", [])][:6]}
    (folder / "claude.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
