"""Produktion: Voiceover -> Szenenplan -> Blender -> Ton -> Schnitt. Jede Stufe ist wiederaufnehmbar."""
import hashlib
import json
import math
import subprocess
import time
from pathlib import Path

from . import audio, config, db, subtitles, voice

LEAD, TAIL = 0.15, 0.25


def reel_dir(slug):
    d = config.DATA / "reels" / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def line_cfg(story, cfg, scene, j):
    who = (scene.get("voices") or [])[j:j + 1]
    return {**cfg, **story.get("cast", {}).get(who[0], {})} if who else cfg


def voiceover(story, cfg, out):
    vdir = out / "voice"
    vdir.mkdir(exist_ok=True)
    style = story.get("voice_style", cfg["voice_style"])
    result = []
    for i, scene in enumerate(story["scenes"]):
        clips = []
        for j, line in enumerate(scene["lines"]):
            c = line_cfg(story, cfg, scene, j)
            key = _hash([line, style, c["voice_provider"], c["piper_model"], c["edge_voice"], c["edge_pitch"]])
            path = vdir / f"{i:02d}_{j:02d}_{key}.wav"
            if path.exists():
                x = audio.read_wav(path)
                dur = len(x) / audio.SR
            else:
                dur = voice.speak(c, line, style, path)
            clips.append((path, dur, line))
        result.append(clips)
    return result


def scene_plan(story, cfg, clips):
    """Maschinenlesbarer Szenenplan; Timing kommt aus den echten Sprachaufnahmen."""
    fps = cfg["fps"]
    style = story.get("voice_style", cfg["voice_style"])
    plan = {"fps": fps, "samples": cfg["render_samples"], "drama": story.get("style") == "drama", "scenes": []}
    start = 0.0
    for i, (scene, sc) in enumerate(zip(story["scenes"], clips)):
        t, cues, lines = LEAD, [], []
        for path, dur, text in sc:
            cues.append(round(t, 3))
            lines.append({"text": text, "file": str(path), "start": round(start + t, 3), "duration": round(dur, 3)})
            t += dur + voice.pause(style)
        tail = 0.8 if i == len(clips) - 1 else TAIL
        length = t + tail
        length = max(length, 2.2 if scene.get("shot") == "dive" else 1.5)
        frames = math.ceil(length * fps)
        plan["scenes"].append({
            **scene, "number": i + 1, "start": round(start, 3), "end": round(start + frames / fps, 3),
            "frames": frames, "cues": cues, "spoken": lines,
        })
        start += frames / fps
    return plan


def render(plan, out, cfg, progress, stills=False):
    """Frames mit Blender rendern. Ändert sich der Plan oder der Blender-Code, wird neu gerendert."""
    code = "".join(p.read_text(encoding="utf-8") for p in sorted((config.ROOT / "blender").glob("*.py")))
    keys = ("shot", "set", "frames", "cues", "objects", "camera_move")
    sig = _hash([code, [[s.get(k) for k in keys] for s in plan["scenes"]], cfg["render_scale"], plan["samples"]])
    frames = out / ("stills" if stills else "frames") / sig
    frames.mkdir(parents=True, exist_ok=True)
    plan_file = out / "sceneplan.json"
    plan_file.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    cmd = [str(config.blender_exe()), "-b", "--factory-startup", "--python-exit-code", "1",
           "-P", str(config.ROOT / "blender" / "render.py"), "--", str(plan_file), str(frames),
           "--scale", str(cfg["render_scale"])] + (["--stills"] if stills else [])
    # Das engere Limit gilt: Renderzeit oder Stromkosten
    by_cost = cfg["max_render_cost_chf"] / (cfg["watt"] / 1000 * cfg["chf_per_kwh"]) * 3600
    limit = min(cfg["max_render_minutes"] * 60, by_cost)
    t0, tail, ok = time.time(), [], False
    with open(out / "blender.log", "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
        try:
            for line in proc.stdout:
                logf.write(line)
                tail = (tail + [line])[-15:]
                if line.startswith("PROGRESS"):
                    _, done, total, sec = line.split()
                    progress(int(done) / int(total), f"Frame {done}/{total} ({sec}s)")
                elif line.startswith("RENDER_OK"):
                    ok = True
                if time.time() - t0 > limit:
                    raise RuntimeError("Maximale Renderzeit oder Renderkosten überschritten")
        finally:
            if proc.poll() is None and not ok:
                proc.kill()
            proc.wait()
    if not ok:
        raise RuntimeError("Blender-Render fehlgeschlagen:\n" + "".join(tail))
    return frames, time.time() - t0


def edit(story, plan, frames, out):
    """Frames, Ton und Untertitel zum fertigen MP4 zusammensetzen."""
    lines = [(l["start"], l["duration"], l["text"], s.get("subtitle_margin", 0)) for s in plan["scenes"] for l in s["spoken"]]
    keywords = [k for s in plan["scenes"] for k in s.get("keywords", [])]
    total = plan["scenes"][-1]["end"]
    note = story.get("note") or ("Erfundene Geschichte" if story.get("kind") == "fiction" else None)
    (out / "subtitles.ass").write_text(subtitles.build(lines, keywords, total, note), encoding="utf-8")
    seq = out / "seq.txt"
    rows = []
    for i, s in enumerate(plan["scenes"]):
        for f in range(s["frames"]):
            p = frames / f"s{i:02d}" / f"{f:05d}.png"
            if not p.exists():
                raise RuntimeError(f"Frame fehlt: {p}")
            rows.append(f"file '{p.as_posix()}'\nduration {1 / plan['fps']:.8f}")
    seq.write_text("\n".join(rows) + "\n", encoding="utf-8")
    final = out / "final.mp4"
    tmp = out / "final.tmp.mp4"
    punch = ""
    if plan.get("drama"):  # Ruck bei jedem Schnitt, Wackeln beim Einschlag
        cuts = [s["start"] for s in plan["scenes"]]
        booms = [s["start"] + at for s in plan["scenes"] for n, at in s.get("sfx", []) if n == "boom"]
        zoom = "1.035" + "".join(f"+0.09*gte(t,{c:.3f})*exp(-9*max(0,t-{c:.3f}))" for c in cuts)
        shake = "+".join(f"26*gte(t,{b:.3f})*exp(-2.5*max(0,t-{b:.3f}))" for b in booms) or "0"
        punch = (f"scale=w='2*trunc(540*({zoom}))':h='2*trunc(960*({zoom}))':eval=frame,"
                 f"crop=1080:1920:x='(iw-1080)/2+min((iw-1080)/2,{shake})*sin(t*71)':"
                 f"y='(ih-1920)/2+min((ih-1920)/2,{shake})*sin(t*53)',vignette=PI/5,setsar=1,")
    vf = (f"scale=1080:1920:flags=lanczos,{punch}eq=saturation=1.08:contrast=1.03,"
          f"fade=t=out:st={total - 0.35:.2f}:d=0.35,subtitles=subtitles.ass,format=yuv420p")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "seq.txt", "-i", "mix.wav",
           "-vf", vf, "-r", str(plan["fps"]), "-c:v", "libx264", "-preset", "slow", "-crf", "18",
           "-maxrate", "12M", "-bufsize", "24M", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{total:.3f}",
           "-movflags", "+faststart", "final.tmp.mp4"]
    subprocess.run(cmd, cwd=out, check=True)
    tmp.replace(final)
    return final


def cover(video: Path, at, out):
    path = out / "cover.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                    "-q:v", "2", str(path)], check=True)
    return path


def register_assets(reel_id, cfg, story=None):
    """Rechteverzeichnis für alles, was im Video steckt."""
    db.run("DELETE FROM assets WHERE reel_id=?", (reel_id,))
    items = [
        ("3D-Modelle, Materialien, Animationen", "ReelFactory (prozedural)", "eigenes Werk", "frei nutzbar", "alle", "blender/", 1),
        ("Musik und Soundeffekte", "ReelFactory (synthetisiert)", "eigenes Werk", "frei nutzbar", "alle", "reelfactory/audio.py", 1),
        ("Schrift Arial (ins Bild gerendert)", "Windows", "Windows-Schriftlizenz", "Nutzung zur Darstellung in Medien", "alle", "System", 1),
    ]
    used = [line_cfg(story or {}, cfg, sc, j) for sc in (story or {}).get("scenes", []) for j in range(len(sc["lines"]))] or [cfg]
    for c in {(c["voice_provider"], c["edge_voice"] if c["voice_provider"] != "piper" else c["piper_model"]): c for c in used}.values():
        if c["voice_provider"] == "piper":
            items.append(("Stimme " + c["piper_model"], "Piper / Thorsten-Voice", "Datensatz CC0 (MODEL_CARD prüfen)",
                          "Software piper-tts: GPL-3.0", "alle", "https://huggingface.co/rhasspy/piper-voices", 1))
        else:
            items.append(("Stimme " + c["edge_voice"], "Microsoft Edge Read-Aloud über edge-tts",
                          "ungeklärt für Veröffentlichung", "inoffizieller Zugriff", "-", "https://github.com/rany2/edge-tts", 0))
    for name, origin, lic, terms, platforms, source, cleared in items:
        db.insert("assets", reel_id=reel_id, name=name, origin=origin, license=lic, terms=terms,
                  platforms=platforms, source=source, acquired=db.now(), cleared=cleared)


def produce(reel_id, progress=lambda p, m: None, stills=False, music_gain=0.28):
    cfg = config.load()
    r = db.reel(reel_id)
    story = r["story"]
    if not story:
        raise RuntimeError("Reel hat noch kein Drehbuch")
    out = reel_dir(r["slug"])

    def stage(name, frac, msg):
        db.update("reels", reel_id, status=name)
        progress(frac, msg)

    stage("voice", 0.02, "Voiceover")
    clips = voiceover(story, cfg, out)
    stage("scenes", 0.08, "Szenenplan")
    plan = scene_plan(story, cfg, clips)
    stage("rendering", 0.1, "Blender rendert")
    frames, seconds = render(plan, out, cfg, lambda p, m: progress(0.1 + 0.75 * p, m), stills)
    if stills:
        return frames
    stage("sound", 0.86, "Sounddesign")
    voice_clips = [(l["start"], l["file"]) for s in plan["scenes"] for l in s["spoken"]]
    stats = audio.mix(plan, voice_clips, out / "mix.wav", variant=reel_id - 1, music_gain=music_gain)
    (out / "audio_stats.json").write_text(json.dumps(stats), encoding="utf-8")
    stage("editing", 0.9, "Videoschnitt")
    final = edit(story, plan, frames, out)
    cover(final, min(float(story.get("cover_time", 1.0)), stats["duration"] - 0.5), out)
    register_assets(reel_id, cfg, story)
    total_seconds = (r["render_seconds"] or 0) + seconds
    db.update("reels", reel_id, duration=stats["duration"], render_seconds=total_seconds,
              cost_chf=round(total_seconds / 3600 * cfg["watt"] / 1000 * cfg["chf_per_kwh"], 4))
    return final
