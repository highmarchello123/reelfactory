import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("REELFACTORY_DATA", ROOT / "data"))

DEFAULTS = {
    "mode": "manual",                      # manual | semi | auto
    "platforms": ["youtube", "instagram", "tiktok"],
    "publish_per_week": 7,
    "publish_slots": ["11:00", "15:00"],   # Testzeiten, werden durch Messwerte ersetzt
    "timezone": "Europe/Zurich",
    "voice_provider": "piper",             # piper | edge
    "voice_style": "storyteller",
    "piper_model": "de_DE-thorsten-high",
    "edge_voice": "de-DE-ChristophNeural",
    "edge_pitch": "+0Hz",
    "export_dir": "",
    "llm_provider": "ollama",              # ollama | openai | anthropic
    "llm_model": "qwen2.5:14b",
    "llm_base_url": "http://127.0.0.1:11434",
    "video_style": "comedy",
    "render_scale": 1.0,
    "render_samples": 32,
    "fps": 30,
    "max_render_minutes": 240,
    "max_render_cost_chf": 2.0,
    "watt": 350,
    "chf_per_kwh": 0.30,
    "min_quality_score": 75,
    "topics": ["Verrückte Erfindungen", "Erfundene Produkte", "Was wäre, wenn ...?", "Alltagstechnik erklärt"],
    "keep_frames": False,
    "youtube_privacy": "private",          # erst nach erfolgreichem Test auf public stellen
}


def blender_exe():
    env = os.environ.get("BLENDER_EXE")
    if env:
        return Path(env)
    found = sorted((ROOT / "tools").glob("blender-*/blender.exe"))
    if not found:
        raise RuntimeError("Blender fehlt: portable Version nach tools/ entpacken oder BLENDER_EXE setzen")
    return found[-1]


def load():
    cfg = dict(DEFAULTS)
    f = DATA / "settings.json"
    if f.exists():
        cfg.update(json.loads(f.read_text(encoding="utf-8")))
    return cfg


def save(changes):
    """Nur bekannte Schlüssel mit passendem Typ übernehmen."""
    cfg = load()
    for k, v in changes.items():
        if k not in DEFAULTS:
            raise ValueError(f"Unbekannte Einstellung: {k}")
        d = DEFAULTS[k]
        if isinstance(d, float) and isinstance(v, int) and not isinstance(v, bool):
            v = float(v)
        if type(v) is not type(d):
            raise ValueError(f"Falscher Typ für {k}")
        cfg[k] = v
    if cfg["mode"] not in ("manual", "semi", "auto"):
        raise ValueError("mode muss manual, semi oder auto sein")
    if not 0.2 <= cfg["render_scale"] <= 1.0 or cfg["fps"] not in (30, 60):
        raise ValueError("render_scale 0.2-1.0, fps 30 oder 60")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "settings.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg
