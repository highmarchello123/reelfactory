"""Social-Media-Manager, Scheduling und Analytics. Es werden keine Zahlen erfunden."""
import re
import statistics
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config, db

METRIC_FIELDS = ["views", "avg_watch_s", "watch_time_s", "retention", "likes", "comments", "shares", "saves"]


def post_text(story, platform):
    tags = []
    for t in story.get("hashtags", []):
        t = "#" + re.sub(r"[^0-9A-Za-zÄÖÜäöü_]", "", str(t))
        if len(t) > 1 and t.lower() not in [x.lower() for x in tags]:
            tags.append(t)
    caption = f"{story['caption']}\n\n{' '.join(tags[:5])}".strip()
    return {"title": story["title"][:100], "caption": caption[:2200],
            "description": f"{story.get('description', '')}\n\n{' '.join(tags[:5])}".strip()[:5000]}


def samples(platform=None):
    """Aufrufe je Veröffentlichungs-Slot aus echten Messwerten."""
    tz = ZoneInfo(config.load()["timezone"])
    rows = db.q("SELECT p.published_at, p.platform, MAX(m.views) views FROM publications p "
                "JOIN metrics m ON m.reel_id=p.reel_id AND m.platform=p.platform "
                "WHERE p.published_at IS NOT NULL AND m.views IS NOT NULL GROUP BY p.id")
    out = {}
    for r in rows:
        if platform and r["platform"] != platform:
            continue
        t = datetime.fromisoformat(r["published_at"]).astimezone(tz)
        out.setdefault(f"{t:%H}:00", []).append(r["views"])
    return out


def choose_slot(slots, data, taken_count):
    """Erst jeden Testslot mindestens 3-mal messen, danach meist den besten, jedes 4. Mal testen."""
    unexplored = [s for s in slots if len(data.get(s, [])) < 3]
    if unexplored:
        least = min(len(data.get(s, [])) for s in unexplored)
        pool = [s for s in unexplored if len(data.get(s, [])) == least]
        return pool[taken_count % len(pool)]
    if taken_count % 4 == 3:
        return slots[taken_count // 4 % len(slots)]
    return max(slots, key=lambda s: statistics.median(data[s]))


def next_time(platform, now=None):
    cfg = config.load()
    tz = ZoneInfo(cfg["timezone"])
    now = now or datetime.now(timezone.utc)
    planned = [datetime.fromisoformat(r["planned_at"]) for r in
               db.q("SELECT planned_at FROM publications WHERE platform=? AND planned_at IS NOT NULL", (platform,))]
    gap = timedelta(days=7 / max(1, min(14, cfg["publish_per_week"])))
    taken = {t.astimezone(tz).strftime("%Y-%m-%d %H:%M") for t in planned}
    per_day = max(1, round(cfg["publish_per_week"] / 7))
    slot = choose_slot(cfg["publish_slots"], samples(platform), len(planned))
    order = [slot] + [s for s in cfg["publish_slots"] if s != slot]
    local = now.astimezone(tz)
    for day in range(0, 90):
        d = (local + timedelta(days=day)).date()
        on_day = [t for t in planned if t.astimezone(tz).date() == d]
        if len(on_day) >= per_day:
            continue
        if gap > timedelta(days=1) and any(abs(t.astimezone(tz).date() - d) < timedelta(days=int(gap.days)) for t in planned):
            continue
        for s in order:
            h, m = map(int, s.split(":"))
            cand = datetime(d.year, d.month, d.day, h, m, tzinfo=tz)
            if cand > local + timedelta(minutes=15) and cand.strftime("%Y-%m-%d %H:%M") not in taken:
                return cand.astimezone(timezone.utc).isoformat(timespec="seconds")
    raise RuntimeError("Kein freier Termin in 90 Tagen")


def add_metrics(reel_id, platform, values, source="manuell"):
    row = {}
    for k in METRIC_FIELDS:
        v = values.get(k)
        if v in (None, ""):
            continue  # fehlende Werte bleiben leer
        v = float(v)
        if v < 0:
            raise ValueError(f"{k} darf nicht negativ sein")
        row[k] = v if k in ("avg_watch_s", "watch_time_s", "retention") else int(v)
    if not row:
        raise ValueError("Keine Messwerte angegeben")
    return db.insert("metrics", reel_id=reel_id, platform=platform, source=source, measured_at=db.now(), **row)


def insights():
    """Kurze Zusammenfassung für die nächste Ideenrunde; ab 3 Videos mit Messwerten."""
    rows = db.q("SELECT r.title, r.duration, r.story, MAX(m.views) views FROM reels r "
                "JOIN metrics m ON m.reel_id=r.id WHERE m.views IS NOT NULL GROUP BY r.id ORDER BY views DESC")
    if len(rows) < 3:
        return ""
    median = statistics.median(r["views"] for r in rows)
    best = ", ".join(f"„{r['title']}“ ({r['views']} Aufrufe, {r['duration'] or 0:.0f} s)" for r in rows[:3])
    worst = ", ".join(f"„{r['title']}“ ({r['views']})" for r in rows[-2:])
    return f"Median {median:.0f} Aufrufe aus {len(rows)} Videos. Beste: {best}. Schwächste: {worst}."
