"""Quality-Control-Agent: Technik, Ton, Dramaturgie, Fakten und Rechte; Score 0-100.

Was diese Prüfung NICHT kann: beurteilen, ob das Bild schön oder die Geschichte wirklich witzig ist.
Dafür gibt es den Kontaktbogen und deine Freigabe.
"""
import json
import subprocess

from . import agents, config, db, llm, subtitles, validate


def content_checks(story, plan, stats):
    out = []

    def add(name, ok, detail, points, critical=False):
        out.append({"name": name, "ok": bool(ok), "detail": str(detail), "points": points, "critical": critical})

    problems = agents.check_script(story)
    add("Drehbuchregeln", not problems, "; ".join(problems) or "erfüllt", 15, True)
    first = plan["scenes"][0]["spoken"][0]
    add("Hook beginnt in 0.5 s", first["start"] <= 0.5, f"{first['start']} s", 5)
    add("Hook-Satz unter 3 s", first["duration"] <= 3.0, f"{first['duration']} s", 5)
    longest = max(s["frames"] / plan["fps"] for s in plan["scenes"])
    add("Keine Szene über 9 s", longest <= 9, f"längste {longest:.1f} s", 5)
    total = plan["scenes"][-1]["end"]
    add("Gesamtlänge 20-60 s", 20 <= total <= 60, f"{total:.1f} s", 5)
    lines = [(l["start"], l["duration"], l["text"]) for s in plan["scenes"] for l in s["spoken"]]
    cps = max(len(" ".join(w)) / max(0.01, e - s) for s, e, w in subtitles.events(lines))
    add("Untertitel lesbar", cps <= 28, f"max. {cps:.0f} Zeichen/s", 5)
    ratio = stats["voice_to_bed_db"]
    add("Stimme klar vor Musik", ratio >= 8, f"{ratio:.1f} dB Abstand", 10, ratio < 4)
    add("Ende mit Call-to-Action", plan["scenes"][-1]["lines"][-1].endswith("?"), plan["scenes"][-1]["lines"][-1], 3)
    add("Abwechslung der Schauplätze", len({s["set"] for s in plan["scenes"]}) >= 2,
        sorted({s["set"] for s in plan["scenes"]}), 2)
    return out


def rights_checks(reel_id):
    assets = db.q("SELECT * FROM assets WHERE reel_id=?", (reel_id,))
    bad = [a["name"] for a in assets if not a["cleared"]]
    return {"name": "Lizenzen geklärt", "ok": bool(assets) and not bad, "detail": ", ".join(bad) or "alle geklärt",
            "points": 5, "critical": True}


def llm_review(cfg, story):
    text = "\n".join(l for s in story["scenes"] for l in s["lines"])
    try:
        r = llm.ask(cfg, agents.SYSTEM, "Bewerte streng von 0-10 (hook, verstaendlich, unterhaltung, ende) und nenne "
                    'die grösste Schwäche. Format {"hook":0,"verstaendlich":0,"unterhaltung":0,"ende":0,"schwaeche":""}\n' + text, timeout=120)
        avg = sum(float(r[k]) for k in ("hook", "verstaendlich", "unterhaltung", "ende")) / 4
        return {"available": True, "score": round(min(10, max(0, avg)), 1), "note": str(r.get("schwaeche", ""))}
    except Exception as e:
        return {"available": False, "note": f"Sprachmodell nicht erreichbar: {e}"}


def contact_sheet(video, out, duration):
    path = out / "contact.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf",
                    f"fps=12/{duration},scale=270:480,tile=6x2", "-frames:v", "1", "-q:v", "3", str(path)], check=True)
    return path


def run(reel_id, use_llm=True):
    from . import produce

    cfg = config.load()
    r = db.reel(reel_id)
    out = produce.reel_dir(r["slug"])
    video = out / "final.mp4"
    plan = json.loads((out / "sceneplan.json").read_text(encoding="utf-8"))
    stats = json.loads((out / "audio_stats.json").read_text(encoding="utf-8"))
    db.update("reels", reel_id, status="qc")

    tech = validate.validate(video, cfg["platforms"], plan["fps"])
    content = content_checks(r["story"], plan, stats) + [rights_checks(reel_id)]
    review = llm_review(cfg, r["story"]) if use_llm else {"available": False, "note": "übersprungen"}
    tech_points = 40 * sum(c["ok"] for c in tech) / len(tech)
    earned = tech_points + sum(c["points"] for c in content if c["ok"])
    possible = 40 + sum(c["points"] for c in content)
    if review["available"]:
        earned += review["score"] * 2
        possible += 20
    score = round(100 * earned / possible)
    failed = [c["name"] for c in tech + content if c["critical"] and not c["ok"]]
    passed = not failed and score >= cfg["min_quality_score"]
    report = {"score": score, "passed": passed, "critical": failed, "technical": tech, "content": content,
              "review": review, "not_checked": ["Bildästhetik", "Animationsfehler", "ob es wirklich witzig ist"]}
    contact_sheet(video, out, stats["duration"])
    (out / "qc.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    db.update("reels", reel_id, qc=json.dumps(report, ensure_ascii=False), score=score,
              status="done" if passed else "qc")
    return report
