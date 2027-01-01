"""Hauptagent: Jobs, Wiederaufnahme, Korrekturschleife, Freigaben, Veröffentlichung, Wartung."""
import json
import shutil
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import claude, agents, config, db, produce, publish, qc, social

MAX_ATTEMPTS = 3
RETRY_MINUTES = (5, 30, 120)


# ---- Reels anlegen ----
def reel_from_story(story, idea_id=None):
    slug, n = story["slug"], 2
    while db.one("SELECT id FROM reels WHERE slug=?", (slug,)):
        slug, n = f"{story['slug']}-{n}", n + 1
    story = {**story, "slug": slug}
    return db.insert("reels", idea_id=idea_id, slug=slug, title=story["title"], topic=story["topic"],
                     status="script_checked", story=json.dumps(story, ensure_ascii=False), created=db.now())


def import_story(path):
    story = json.loads(Path(path).read_text(encoding="utf-8"))
    row = db.one("SELECT id, story FROM reels WHERE slug=?", (story["slug"],))
    if not row:
        return reel_from_story(story)
    if json.loads(row["story"]) != story:  # Datei wurde bearbeitet: alte Fassung und Freigabe verwerfen
        db.update("reels", row["id"], title=story["title"], topic=story["topic"], story=json.dumps(story, ensure_ascii=False),
                  status="script_checked", approved=0, score=None, discarded=0)
    return row["id"]


def reel_from_idea(idea_id, progress):
    cfg = config.load()
    idea = db.one("SELECT * FROM ideas WHERE id=?", (idea_id,))
    if not idea:
        raise KeyError("Idee gibt es nicht")
    claims, sources = [], []
    if idea["kind"] == "fact":
        progress(0.01, "Recherche läuft")
        claims, sources = agents.research(cfg, idea["title"])
        claims = [c for c in claims if c["verified"]]
        if not claims:
            raise RuntimeError("Gestoppt: keine Behauptung durch zwei unabhängige Quellen belegt")
    progress(0.02, "Drehbuch wird geschrieben")
    story = agents.write_script(cfg, idea["title"], idea["kind"], claims, sources)
    db.update("ideas", idea_id, state="used")
    return reel_from_story(story, idea_id)


# ---- Jobs ----
def enqueue(kind, reel_id=None):
    dup = db.one("SELECT id FROM jobs WHERE kind=? AND IFNULL(reel_id,0)=? AND state IN ('queued','running')",
                 (kind, reel_id or 0))
    return dup["id"] if dup else db.insert("jobs", kind=kind, reel_id=reel_id, created=db.now(), updated=db.now())


def recover():
    """Nach Absturz oder Neustart: Jobs weiterführen, unklare Uploads NICHT wiederholen."""
    db.run("UPDATE jobs SET state='queued' WHERE state='running'")
    db.run("UPDATE publications SET state='unclear', error='Abbruch während Upload: bitte auf der Plattform prüfen' "
           "WHERE state='uploading'")


def check_disk(min_gb=8):
    config.DATA.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(config.DATA).free / 1e9
    if free < min_gb:
        raise RuntimeError(f"Zu wenig Speicherplatz ({free:.1f} GB)")


def produce_and_check(reel_id, progress):
    """Produzieren, prüfen, bei behebbaren Fehlern bis zu zweimal überarbeiten."""
    check_disk()
    cfg = config.load()
    gain = 0.28
    for round_ in range(3):
        produce.produce(reel_id, progress, music_gain=gain)
        progress(0.95, "Qualitätskontrolle")
        report = qc.run(reel_id)
        if report["passed"]:
            break
        if round_ == 2:
            break
        r = db.reel(reel_id)
        out = produce.reel_dir(r["slug"])
        failed = set(report["critical"]) | {c["name"] for c in report["content"] if not c["ok"]}
        if "Stimme klar vor Musik" in failed:
            gain *= 0.6
        elif "Drehbuchregeln" in failed and r["story"]["scenes"][0].get("shot") == "generic":
            s = r["story"]
            detail = next(c["detail"] for c in report["content"] if c["name"] == "Drehbuchregeln")
            new = agents.write_script(cfg, s["topic"], s["kind"], s.get("claims"), s.get("sources"), detail)
            new["slug"] = s["slug"]
            db.update("reels", reel_id, title=new["title"], story=json.dumps(new, ensure_ascii=False))
        elif {"Videospur", "Auflösung 1080x1920"} & failed:
            shutil.rmtree(out / "frames", ignore_errors=True)
        else:
            break  # nichts, was sich automatisch beheben lässt
        db.log(f"Überarbeitung {round_ + 1}: {', '.join(sorted(failed))}", "warn", reel_id)
    r = db.reel(reel_id)
    export_video(cfg, r)
    if report["passed"] and not cfg["keep_frames"]:
        shutil.rmtree(produce.reel_dir(r["slug"]) / "frames", ignore_errors=True)
    db.log(f"Qualitätsscore {report['score']} ({'bestanden' if report['passed'] else 'nicht bestanden'})",
           "info" if report["passed"] else "error", reel_id)
    if report["passed"] and cfg["mode"] == "auto":
        auto_schedule(reel_id)
    return report


def export_dir(cfg):
    d = Path(cfg["export_dir"]) if cfg["export_dir"] else config.ROOT / "Fertige Videos"
    d.mkdir(parents=True, exist_ok=True)
    return d


def export_video(cfg, r):
    """Fertiges Video mit Caption unter lesbarem Namen ablegen."""
    video = produce.reel_dir(r["slug"]) / "final.mp4"
    if not video.exists():
        return
    name = "".join(c for c in r["title"] if c not in '<>:"/\\|?*').strip() or r["slug"]
    target = export_dir(cfg) / f"{name}.mp4"
    shutil.copyfile(video, target)
    target.with_suffix(".txt").write_text(social.post_text(r["story"], "tiktok")["caption"], encoding="utf-8")


# ---- Freigabe und Veröffentlichung ----
def publish_blockers(reel_id):
    r = db.reel(reel_id)
    out = []
    if r["discarded"]:
        out.append("Reel ist verworfen")
    qc = r["qc"]
    # Nach bestätigten Rechten darf die Lizenzprüfung aus dem alten Prüfbericht nicht mehr sperren
    only_rights = bool(qc) and qc.get("critical") == ["Lizenzen geklärt"] and qc["score"] >= config.load()["min_quality_score"]
    if not qc or not (qc["passed"] or only_rights):
        out.append("Qualitätskontrolle nicht bestanden")
    if r["story"].get("kind") == "fact" and not all(c.get("verified") for c in r["story"].get("claims") or [{}]):
        out.append("Fakten nicht belegt")
    if db.one("SELECT 1 FROM assets WHERE reel_id=? AND cleared=0", (reel_id,)):
        out.append("Ungeklärte Lizenz")
    return out


def confirm_rights(reel_id):
    """Der Nutzer erklärt ausdrücklich, die offenen Nutzungsrechte zu verantworten."""
    db.run("UPDATE assets SET cleared=1, license=license || ' – vom Nutzer bestätigt am ' || ? WHERE reel_id=? AND cleared=0",
           (db.now()[:10], reel_id))
    db.log("Nutzungsrechte vom Nutzer bestätigt", "warn", reel_id)


def upload_now(reel_id, platforms, rights_confirmed=False):
    if not platforms:
        raise RuntimeError("Keine Plattform gewählt")
    if rights_confirmed:
        confirm_rights(reel_id)
    return schedule(reel_id, platforms, datetime.now(timezone.utc).isoformat(timespec="seconds"))


def schedule(reel_id, platforms=None, when=None):
    """Nur nach Freigabe (oder im autonomen Modus). Pro Reel und Plattform genau ein Eintrag."""
    blockers = publish_blockers(reel_id)
    if blockers:
        raise RuntimeError("; ".join(blockers))
    planned = []
    for p in platforms or config.load()["platforms"]:
        if p not in publish.ADAPTERS:
            raise ValueError(f"Unbekannte Plattform {p}")
        if when:
            t = datetime.fromisoformat(when)
            if not t.tzinfo:
                from zoneinfo import ZoneInfo
                t = t.replace(tzinfo=ZoneInfo(config.load()["timezone"]))
            at = t.astimezone(timezone.utc).isoformat(timespec="seconds")
        else:
            at = social.next_time(p)
        try:
            db.insert("publications", reel_id=reel_id, platform=p, state="planned", planned_at=at)
        except sqlite3.IntegrityError:
            n = db.run("UPDATE publications SET planned_at=?, state='planned', error=NULL, attempts=0 WHERE "
                       "reel_id=? AND platform=? AND state IN ('planned','failed','manual')", (at, reel_id, p))
            del n
        planned.append((p, at))
    db.update("reels", reel_id, approved=1, status="scheduled")
    return planned


def auto_schedule(reel_id):
    ready = [p for p in config.load()["platforms"] if publish.configured(p)]
    if not ready:
        db.log("Autonom: kein verbundenes Konto, Reel bleibt Entwurf", "warn", reel_id)
        return
    try:
        schedule(reel_id, ready)
    except RuntimeError as e:
        db.log(f"Autonom gestoppt: {e}", "warn", reel_id)


def publish_due(now=None):
    now = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
    for pub in db.q("SELECT * FROM publications WHERE state='planned' AND planned_at<=?", (now,)):
        with db.connect() as c:  # atomar beanspruchen: nie doppelt hochladen
            claimed = c.execute("UPDATE publications SET state='uploading' WHERE id=? AND state='planned'",
                                (pub["id"],)).rowcount
        if claimed:
            publish_one(pub)


def publish_one(pub):
    rid, platform = pub["reel_id"], pub["platform"]
    r = db.reel(rid)
    video = produce.reel_dir(r["slug"]) / "final.mp4"
    text = social.post_text(r["story"], platform)
    blockers = publish_blockers(rid)
    if blockers:
        db.update("publications", pub["id"], state="failed", error="; ".join(blockers))
        return
    if not publish.configured(platform):
        export_draft(r, platform, text, video)
        db.update("publications", pub["id"], state="manual", error="Kein Konto verbunden: Entwurf liegt bereit")
        db.log(f"{platform}: Entwurf zum manuellen Hochladen bereit", "warn", rid)
        return
    try:
        res = publish.ADAPTERS[platform](video, text, r["story"])
    except publish.ApiError as e:
        attempts = pub["attempts"] + 1
        if e.status in (429, 500, 502, 503, 504) and attempts < MAX_ATTEMPTS:
            at = datetime.now(timezone.utc) + timedelta(minutes=RETRY_MINUTES[attempts - 1])
            db.update("publications", pub["id"], state="planned", attempts=attempts, error=str(e)[:500],
                      planned_at=at.isoformat(timespec="seconds"))
        else:
            db.update("publications", pub["id"], state="failed", attempts=attempts, error=str(e)[:500])
        db.log(f"{platform}: {e}", "error", rid)
        return
    except Exception as e:  # Ausgang unbekannt: nicht automatisch wiederholen
        db.update("publications", pub["id"], state="unclear", error=str(e)[:500])
        db.log(f"{platform}: Ausgang unklar: {e}", "error", rid)
        return
    db.update("publications", pub["id"], state=res["state"], remote_id=res["remote_id"], url=res["url"],
              published_at=db.now() if res["state"] == "published" else None, error=None)
    if res["state"] == "published":
        db.update("reels", rid, status="published")
    db.log(f"{platform}: {res['state']}", "info", rid)


def export_draft(r, platform, text, video):
    folder = config.DATA / "drafts" / r["slug"] / platform
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(video, folder / f"{r['slug']}.mp4")
    (folder / "caption.txt").write_text(f"{text['title']}\n\n{text['caption']}\n\n"
                                        f"Angepinnter Kommentar: {r['story'].get('pinned_comment', '')}\n", encoding="utf-8")


def fetch_metrics():
    """Nur Instagram liefert hier automatisch Werte; andere Plattformen werden von Hand erfasst."""
    if not publish.configured("instagram"):
        return
    for p in db.q("SELECT * FROM publications WHERE platform='instagram' AND state='published'"):
        try:
            values = publish.instagram_insights(p["remote_id"])
            if values:
                social.add_metrics(p["reel_id"], "instagram", values, "instagram-api")
        except Exception as e:
            db.log(f"Insights: {e}", "warn", p["reel_id"])


# ---- Wartung ----
def backup(keep=14):
    folder = config.DATA / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"factory-{datetime.now():%Y-%m-%d}.db"
    if target.exists():
        return target
    with db.connect() as src:
        dst = sqlite3.connect(target)
        src.backup(dst)
        dst.close()
    for old in sorted(folder.glob("factory-*.db"))[:-keep]:
        old.unlink()
    return target


def cleanup(days=7):
    limit = time.time() - days * 86400
    for d in (config.DATA / "reels").glob("*/*"):
        if d.is_dir() and d.name in ("frames", "stills") and d.stat().st_mtime < limit:
            shutil.rmtree(d, ignore_errors=True)


# ---- Autonomie ----
def autopilot():
    """semi/auto: Vorrat an fertigen Reels auffüllen. Veröffentlicht wird nur im Modus auto."""
    cfg = config.load()
    if cfg["mode"] == "manual":
        return
    pending = db.one("SELECT COUNT(*) n FROM reels WHERE discarded=0 AND status!='published'")["n"]
    busy = db.one("SELECT COUNT(*) n FROM jobs WHERE state IN ('queued','running')")["n"]
    recent_fail = db.one("SELECT COUNT(*) n FROM jobs WHERE state='failed' AND updated>?",
                         ((datetime.now(timezone.utc) - timedelta(hours=6)).isoformat(),))["n"]
    if busy or recent_fail >= 2 or pending >= min(3, cfg["publish_per_week"]):
        return
    idea = db.one("SELECT id FROM ideas WHERE state IN ('accepted','new') ORDER BY state='accepted' DESC, priority DESC, id LIMIT 1")
    if idea:
        db.insert("jobs", kind="idea_reel", reel_id=idea["id"], created=db.now(), updated=db.now())
    else:
        enqueue("find_ideas")


class Cancelled(Exception):
    pass


def cancel_job(job_id):
    """Wartende Aufträge sofort, laufende beim nächsten Fortschrittsschritt (beim Rendern: nach dem Bild)."""
    job = db.one("SELECT * FROM jobs WHERE id=? AND state IN ('queued','running')", (job_id,))
    if not job:
        raise RuntimeError("Dieser Auftrag läuft nicht mehr")
    db.update("jobs", job_id, state="cancelled", message="Abgebrochen", updated=db.now())
    if job["kind"] == "produce":
        db.update("reels", job["reel_id"], status="script_checked")


def cancel_publication(pub_id):
    """Nur was noch nicht unterwegs ist. Bereits Hochgeladenes löscht man auf der Plattform."""
    with db.connect() as c:
        n = c.execute("DELETE FROM publications WHERE id=? AND state IN ('planned','failed','manual')", (pub_id,)).rowcount
    if not n:
        raise RuntimeError("Schon hochgeladen oder gerade unterwegs: bitte auf der Plattform löschen")


def run_job(job):
    def progress(p, message):
        if db.one("SELECT state FROM jobs WHERE id=?", (job["id"],))["state"] == "cancelled":
            raise Cancelled()
        db.update("jobs", job["id"], progress=round(p, 3), message=message, updated=db.now())

    kind = job["kind"]
    if kind == "produce":
        produce_and_check(job["reel_id"], progress)
    elif kind == "idea_reel":  # reel_id trägt hier die Ideen-ID
        enqueue("produce", reel_from_idea(job["reel_id"], progress))
    elif kind == "claude_story":  # reel_id trägt hier die Ideen-ID
        progress(0.3, "Claude schreibt das Drehbuch")
        idea = db.one("SELECT * FROM ideas WHERE id=?", (job["reel_id"],))
        story = claude.save_episode(idea["title"])
        db.update("ideas", idea["id"], state="used")
        db.log(f"Drehbuch fertig: {story['title']}. Unter Erstellen ansehen und starten.", "warn")
    elif kind == "claude_check":
        progress(0.3, "Claude prüft das Video")
        result = claude.review(job["reel_id"])
        db.log(f"Claude-Prüfung: {result['fazit']}", "warn", job["reel_id"])
    elif kind == "find_ideas":
        progress(0.1, "Neue Ideen")
        if not agents.find_ideas(config.load(), insights=social.insights()):
            raise RuntimeError("Keine neue Idee erhalten")
    else:
        raise RuntimeError(f"Unbekannter Job {kind}")


def work_once():
    job = db.one("SELECT * FROM jobs WHERE state='queued' ORDER BY id LIMIT 1")
    if not job:
        return False
    db.update("jobs", job["id"], state="running", attempts=job["attempts"] + 1, updated=db.now())
    try:
        run_job(job)
        db.run("UPDATE jobs SET state='done', progress=1.0, message='Fertig', updated=? WHERE id=? AND state='running'",
               (db.now(), job["id"]))
    except Cancelled:
        if job["kind"] == "produce":
            db.update("reels", job["reel_id"], status="script_checked")
        db.log("Auftrag abgebrochen", "info")
    except Exception as e:
        again = job["attempts"] + 1 < MAX_ATTEMPTS and not job["kind"].startswith("claude")
        db.update("jobs", job["id"], state="queued" if again else "failed", message=str(e)[:500], updated=db.now())
        db.log(f"Job {job['kind']}: {e}", "error", job["reel_id"] if job["kind"] == "produce" else None)
    return True


def worker_loop(stop):
    """Produktion in einem Thread; Uploads laufen getrennt, damit ein Render sie nicht verspätet."""
    while not stop.is_set():
        try:
            autopilot()
            if not work_once():
                stop.wait(3)
        except Exception as e:
            db.log(f"Worker: {e}", "error")
            stop.wait(10)


def scheduler_loop(stop):
    last_daily = None
    while not stop.is_set():
        try:
            publish_due()
            if last_daily != datetime.now().date():
                last_daily = datetime.now().date()
                backup()
                cleanup()
                fetch_metrics()
        except Exception as e:
            db.log(f"Scheduler: {e}", "error")
        stop.wait(30)
