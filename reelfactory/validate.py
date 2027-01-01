"""Technischer Export-Validator. Anforderungen pro Plattform konfigurierbar (data/platforms.json)."""
import json
import re
import subprocess

from . import config, subtitles

LIMITS = {
    # Vorsichtige Werte; bei Änderungen der Plattform hier anpassen.
    "youtube": {"max_seconds": 180, "min_seconds": 5, "max_mb": 1024},
    "instagram": {"max_seconds": 180, "min_seconds": 5, "max_mb": 300},
    "tiktok": {"max_seconds": 180, "min_seconds": 5, "max_mb": 287},
}


def limits():
    f = config.DATA / "platforms.json"
    data = {k: dict(v) for k, v in LIMITS.items()}
    if f.exists():
        for k, v in json.loads(f.read_text(encoding="utf-8")).items():
            data.setdefault(k, {}).update(v)
    return data


def ffprobe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def analyse(path):
    """Schwarzbilder, Standbilder, Stille und Lautheit in einem Durchlauf."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                          "-vf", "blackdetect=d=0.3:pix_th=0.08,freezedetect=n=0.001:d=2",
                          "-af", "silencedetect=n=-50dB:d=1.2,ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    summary = log[log.rfind("Summary:"):]
    loud = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
    peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
    return {
        "black": [float(x) for x in re.findall(r"black_duration:([\d.]+)", log)],
        "freeze": len(re.findall(r"freeze_start", log)),
        "silence": len(re.findall(r"silence_start", log)),
        "lufs": float(loud.group(1)) if loud else None,
        "peak": float(peak.group(1)) if peak else None,
    }


def validate(path, platforms, fps=30):
    """Liste von Prüfungen: {name, ok, detail, critical}."""
    checks = []

    def add(name, ok, detail, critical=True):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail), "critical": critical})

    info = ffprobe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    add("Videospur", v, "vorhanden" if v else "fehlt")
    add("Tonspur", a, "vorhanden" if a else "fehlt")
    if not v or not a:
        return checks
    dur = float(info["format"]["duration"])
    size = int(info["format"]["size"]) / 1e6
    num, den = v["r_frame_rate"].split("/")
    add("Auflösung 1080x1920", (v["width"], v["height"]) == (1080, 1920), f"{v['width']}x{v['height']}")
    add("Seitenverhältnis 9:16", v["width"] * 16 == v["height"] * 9 and v.get("sample_aspect_ratio", "1:1") == "1:1",
        v.get("display_aspect_ratio", "9:16"))
    add("Framerate", abs(int(num) / int(den) - fps) < 0.01, f"{int(num) / int(den):.2f} fps")
    add("Videocodec H.264", v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p", f"{v['codec_name']} {v['pix_fmt']}")
    add("Audiocodec AAC", a["codec_name"] == "aac", a["codec_name"])
    for p in platforms:
        lim = limits().get(p)
        if lim:
            add(f"Länge für {p}", lim["min_seconds"] <= dur <= lim["max_seconds"], f"{dur:.1f} s")
            add(f"Dateigrösse für {p}", size <= lim["max_mb"], f"{size:.1f} MB")
    r = analyse(path)
    add("Keine schwarzen Bilder", not r["black"], r["black"] or "keine")
    add("Keine Standbilder über 2 s", r["freeze"] == 0, r["freeze"], False)
    add("Keine langen Pausen", r["silence"] == 0, r["silence"], False)
    add("Lautheit -16 bis -12 LUFS", r["lufs"] is not None and -16 <= r["lufs"] <= -12, f"{r['lufs']} LUFS")
    add("Kein Übersteuern", r["peak"] is not None and r["peak"] <= -0.5, f"{r['peak']} dBFS")
    safe = subtitles.MARGIN_V >= 400 and subtitles.MARGIN_R >= 120 and subtitles.MARGIN_L >= 60
    add("Untertitel in sicherer Zone", safe, f"unten {subtitles.MARGIN_V}px, rechts {subtitles.MARGIN_R}px")
    return checks
