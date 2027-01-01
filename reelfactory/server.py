"""Dashboard-API. Nur 127.0.0.1; Schutz gegen DNS-Rebinding und fremde Webseiten."""
import json
import os
import re
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import agents, config, db, pipeline, produce, publish, social
from . import voice as voice_mod

WEB = config.ROOT / "web"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
MEDIA = {"final.mp4": "video/mp4", "cover.jpg": "image/jpeg", "contact.jpg": "image/jpeg", "sceneplan.json": "application/json"}
CSP = "default-src 'self'; img-src 'self'; media-src 'self'; object-src 'none'; frame-ancestors 'none'"


def gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout
        u, used, total = (int(x) for x in out.strip().split("\n")[0].split(","))
        return {"load": u, "vram_used": used, "vram_total": total}
    except Exception:
        return None


VOICES = {"de-DE-ChristophNeural": "Christoph (Deutschland, Mann)", "de-CH-JanNeural": "Jan (Schweiz, Mann)",
          "de-AT-JonasNeural": "Jonas (Österreich, Mann)", "de-DE-TanjaNeural": "Tanja (Deutschland, Frau)",
          "de-CH-LeniNeural": "Leni (Schweiz, Frau)", "de-AT-IngridNeural": "Ingrid (Österreich, Frau)",
          "piper": "Thorsten (lokal, Lizenz geklärt)"}


def stories():
    out = []
    for f in sorted((config.ROOT / "stories").glob("*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        out.append({"file": f.name, "title": s["title"], "scenes": len(s["scenes"]), "first": s["scenes"][0]["lines"][0]})
    return out


def sample(voice):
    """Kurze Hörprobe mit der gewählten Stimme."""
    if voice not in VOICES:
        raise ValueError("Unbekannte Stimme")
    cfg = config.load()
    cfg.update({"voice_provider": "piper"} if voice == "piper" else {"voice_provider": "edge", "edge_voice": voice})
    target = config.DATA / "hoerproben" / f"app_{voice}.wav"
    target.parent.mkdir(parents=True, exist_ok=True)
    voice_mod.speak(cfg, "Wähl falsch, und ihr seht den Morgen nicht.", cfg["voice_style"], target)


def uploads():
    out = []
    for r in db.q("SELECT id,title,slug FROM reels WHERE discarded=0 ORDER BY id DESC"):
        folder = produce.reel_dir(r["slug"])
        if not (folder / "final.mp4").exists() or db.one("SELECT 1 FROM jobs WHERE reel_id=? AND kind='produce' AND state IN ('queued','running')", (r["id"],)):
            continue
        full = db.reel(r["id"])
        check = folder / "claude.json"
        blockers = [b for b in pipeline.publish_blockers(r["id"]) if b != "Ungeklärte Lizenz"]
        rights = [a["name"] for a in db.q("SELECT name FROM assets WHERE reel_id=? AND cleared=0", (r["id"],))]
        out.append({"id": r["id"], "title": r["title"], "blockers": blockers, "rights": rights,
                    "claude": json.loads(check.read_text(encoding="utf-8")) if check.exists() else None,
                    "caption": social.post_text(full["story"], "tiktok")["caption"]})
    return out


LOGIN = threading.Lock()


def connect_account(platform, client_id, secret):
    """Zugangsdaten gehen nur verschlüsselt auf die Platte und nie zurück an die Oberfläche."""
    if platform not in publish.ADAPTERS or not client_id or not secret:
        raise ValueError("Beide Felder ausfüllen")
    if platform == "instagram":
        publish.save_account(platform, {"user_id": client_id, "access_token": secret})
        return

    if not LOGIN.acquire(blocking=False):
        raise RuntimeError("Es läuft schon eine Anmeldung: bitte im offenen Fenster abschliessen (max. 5 Minuten)")

    def run():  # wartet bis zu 5 Minuten auf die Anmeldung im Browser
        try:
            publish.connect(platform, client_id, secret)
            db.log(f"{platform} verbunden", "warn")
        except Exception as e:
            db.log(f"{platform} verbinden fehlgeschlagen: {e}", "error")
        finally:
            LOGIN.release()

    threading.Thread(target=run, daemon=True).start()


def state():
    stats = db.one("SELECT COUNT(*) reels, SUM(duration IS NOT NULL) finished, "
                   "SUM(render_seconds) render_seconds, SUM(cost_chf) cost FROM reels WHERE discarded=0")
    pubs = db.q("SELECT p.*, r.title FROM publications p JOIN reels r ON r.id=p.reel_id ORDER BY planned_at")
    views = db.one("SELECT SUM(v) n FROM (SELECT MAX(views) v FROM metrics GROUP BY reel_id, platform)")["n"]
    return {
        "stats": {**stats, "views": views, "scheduled": sum(p["state"] == "planned" for p in pubs),
                  "published": sum(p["state"] == "published" for p in pubs)},
        "reels": db.q("SELECT id,title,status,score,approved,discarded,duration,render_seconds,cost_chf,created FROM reels ORDER BY id DESC"),
        "ideas": db.q("SELECT * FROM ideas ORDER BY state='new' DESC, priority DESC, id DESC LIMIT 100"),
        "jobs": db.q("SELECT * FROM jobs ORDER BY id DESC LIMIT 15"),
        "errors": db.q("SELECT * FROM events WHERE level!='info' ORDER BY id DESC LIMIT 10"),
        "publications": pubs, "claude": True, "log": db.q("SELECT at,level,message FROM events ORDER BY id DESC LIMIT 6"),
        "labels": dict(zip(db.STATUSES, db.STATUS_LABELS)),
        "settings": config.load(), "stories": stories(), "voices": VOICES, "uploads": uploads(),
        "accounts": {p: publish.configured(p) for p in publish.ADAPTERS},
        "gpu": gpu(), "disk_free_gb": round(shutil.disk_usage(config.ROOT).free / 1e9),
        "insights": social.insights(),
    }


def detail(reel_id):
    r = db.reel(reel_id)
    out = produce.reel_dir(r["slug"])
    return {**r, "files": [f for f in MEDIA if (out / f).exists()],
            "texts": {p: social.post_text(r["story"], p) for p in publish.ADAPTERS} if r["story"] else {},
            "assets": db.q("SELECT * FROM assets WHERE reel_id=?", (reel_id,)),
            "publications": db.q("SELECT * FROM publications WHERE reel_id=?", (reel_id,)),
            "metrics": db.q("SELECT * FROM metrics WHERE reel_id=? ORDER BY id DESC LIMIT 20", (reel_id,)),
            "blockers": pipeline.publish_blockers(reel_id) if r["story"] else ["Kein Drehbuch"]}


def action(path, body):
    if path == "/api/settings":
        return config.save(body)
    if path == "/api/stories/make":
        name = str(body.get("file", ""))
        if name not in {s["file"] for s in stories()}:
            raise KeyError("Geschichte gibt es nicht")
        return {"job": pipeline.enqueue("produce", pipeline.import_story(config.ROOT / "stories" / name))}
    if path == "/api/voice":
        voice = str(body.get("voice", ""))
        if voice not in VOICES:
            raise ValueError("Unbekannte Stimme")
        config.save({"voice_provider": "piper"} if voice == "piper" else {"voice_provider": "edge", "edge_voice": voice})
        return {"ok": True}
    if path == "/api/voice/sample":
        sample(str(body.get("voice", "")))
        return {"ok": True}
    m = re.fullmatch(r"/api/(jobs|publications)/(\d+)/cancel", path)
    if m:
        (pipeline.cancel_job if m[1] == "jobs" else pipeline.cancel_publication)(int(m[2]))
        return {"ok": True}
    if path == "/api/claude/story":
        wish = str(body.get("wish", "")).strip()[:600]
        if len(wish) < 10:
            raise ValueError("Beschreib kurz, was in der Folge passieren soll")
        idea = db.insert("ideas", title=wish, kind="fiction", created=db.now())
        return {"job": pipeline.enqueue("claude_story", idea)}
    m = re.fullmatch(r"/api/reels/(\d+)/claude", path)
    if m:
        db.reel(int(m[1]))
        return {"job": pipeline.enqueue("claude_check", int(m[1]))}
    if path == "/api/connect":
        connect_account(str(body.get("platform", "")), str(body.get("id", "")).strip(), str(body.get("secret", "")).strip())
        return {"ok": True}
    m = re.fullmatch(r"/api/reels/(\d+)/upload", path)
    if m:
        return {"planned": pipeline.upload_now(int(m[1]), body.get("platforms"), body.get("rights") is True)}
    if path == "/api/open":
        os.startfile(pipeline.export_dir(config.load()))
        return {"ok": True}
    if path == "/api/topic":
        i = agents.add_idea(str(body.get("title", "")), kind="fiction", priority=9)
        return {"job": pipeline.enqueue("idea_reel", i)}
    if path == "/api/ideas":
        return {"id": agents.add_idea(str(body.get("title", "")), kind=body.get("kind", "fiction"),
                                      priority=int(body.get("priority", 5)))}
    if path == "/api/ideas/find":
        return {"job": pipeline.enqueue("find_ideas")}
    m = re.fullmatch(r"/api/ideas/(\d+)/(accept|reject|up|down|produce)", path)
    if m:
        i, what = int(m[1]), m[2]
        if what in ("accept", "reject"):
            db.update("ideas", i, state=what + "ed")
        elif what in ("up", "down"):
            db.run("UPDATE ideas SET priority=priority+? WHERE id=?", (1 if what == "up" else -1, i))
        else:
            return {"job": pipeline.enqueue("idea_reel", i)}
        return {"ok": True}
    m = re.fullmatch(r"/api/reels/(\d+)/(schedule|rerender|discard|metrics|published)", path)
    if m:
        i, what = int(m[1]), m[2]
        db.reel(i)
        if what == "schedule":  # der Klick ist die Freigabe
            return {"planned": pipeline.schedule(i, body.get("platforms"), body.get("when") or None)}
        if what == "rerender":
            shutil.rmtree(produce.reel_dir(db.reel(i)["slug"]) / "frames", ignore_errors=True)
            return {"job": pipeline.enqueue("produce", i)}
        if what == "discard":
            db.update("reels", i, discarded=1, approved=0)
            db.run("DELETE FROM publications WHERE reel_id=? AND state IN ('planned','manual','failed')", (i,))
        elif what == "metrics":
            social.add_metrics(i, body["platform"], body)
        else:  # manuell hochgeladen
            n = db.one("SELECT id FROM publications WHERE reel_id=? AND platform=?", (i, body["platform"]))
            values = {"state": "published", "published_at": db.now(), "url": str(body.get("url", ""))[:500], "error": None}
            if n:
                db.update("publications", n["id"], **values)
            else:
                db.insert("publications", reel_id=i, platform=body["platform"], **values)
            db.update("reels", i, status="published")
        return {"ok": True}
    raise KeyError("Unbekannter Pfad")


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json", extra=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "text" in ctype or "json" in ctype else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if not self.local():
            return self.send(403, {"error": "verboten"})
        path = self.path.split("?")[0]
        try:
            if path in STATIC:
                name, ctype = STATIC[path]
                return self.send(200, (WEB / name).read_bytes(), ctype)
            if path == "/api/state":
                return self.send(200, state())
            m = re.fullmatch(r"/sample/([\w-]+)", path)
            if m and m[1] in VOICES:
                return self.media(config.DATA / "hoerproben" / f"app_{m[1]}.wav", "audio/wav")
            m = re.fullmatch(r"/api/reels/(\d+)", path)
            if m:
                return self.send(200, detail(int(m[1])))
            m = re.fullmatch(r"/live/(\d+)", path)
            if m:  # zuletzt fertig geschriebenes Einzelbild
                pngs = (produce.reel_dir(db.reel(int(m[1]))["slug"]) / "frames").glob("*/s*/*.png")
                done = sorted(pngs, key=lambda p: p.stat().st_mtime)[-2:]
                if not done:
                    return self.send(404, {"error": "noch kein Bild"})
                return self.media(done[0], "image/png")
            m = re.fullmatch(r"/media/(\d+)/([\w.]+)", path)
            if m and m[2] in MEDIA:
                return self.media(produce.reel_dir(db.reel(int(m[1]))["slug"]) / m[2], MEDIA[m[2]])
            self.send(404, {"error": "nicht gefunden"})
        except (KeyError, FileNotFoundError):
            self.send(404, {"error": "nicht gefunden"})
        except (BrokenPipeError, ConnectionError):
            pass

    def media(self, file, ctype):
        size = file.stat().st_size
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        start, end, code = 0, size - 1, 200
        if m and (m[1] or m[2]):
            code = 206
            if m[1]:
                start, end = int(m[1]), min(int(m[2] or size - 1), size - 1)
            else:
                start = max(0, size - int(m[2]))
            if start > end:
                return self.send(416, b"", ctype, {"Content-Range": f"bytes */{size}"})
        with open(file, "rb") as f:
            f.seek(start)
            data = f.read(end - start + 1)
        extra = {"Accept-Ranges": "bytes"}
        if code == 206:
            extra["Content-Range"] = f"bytes {start}-{end}/{size}"
        self.send(code, data, ctype, extra)

    def do_POST(self):
        # Eigener Header: fremde Webseiten können ihn ohne CORS-Freigabe nicht setzen
        if not self.local() or self.headers.get("X-ReelFactory") != "1":
            return self.send(403, {"error": "verboten"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 100_000:
                return self.send(413, {"error": "zu gross"})
            body = json.loads(self.rfile.read(n) or b"{}")
            self.send(200, action(self.path, body))
        except (KeyError, ValueError, RuntimeError, TypeError) as e:
            self.send(400, {"error": str(e)})

    def log_message(self, *args):
        pass


def serve(port=8420, work=True):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)  # schlägt fehl, falls schon eine Instanz läuft
    stop = threading.Event()
    if work:
        pipeline.recover()
        for target in (pipeline.worker_loop, pipeline.scheduler_loop):
            threading.Thread(target=target, args=(stop,), daemon=True).start()
    print(f"ReelFactory: http://127.0.0.1:{port}", flush=True)
    try:
        srv.serve_forever()
    finally:
        stop.set()
