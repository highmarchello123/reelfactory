"""Text-to-Speech. piper läuft lokal; edge nutzt einen inoffiziellen Microsoft-Dienst."""
import asyncio
import subprocess
import time
import wave

from . import config

# Tempo, Variation (nur piper), Pause nach jeder Zeile in Sekunden
STYLES = {
    "documentary": (1.05, 0.55, 0.22),
    "comedy": (0.95, 0.80, 0.16),
    "storyteller": (1.0, 0.70, 0.20),
    "presenter": (0.90, 0.70, 0.12),
    "calm": (1.12, 0.50, 0.30),
}
_PIPER = {}


def _piper(cfg, text, style, path):
    from piper import PiperVoice, SynthesisConfig

    name = cfg["piper_model"]
    if name not in _PIPER:
        model = config.DATA / "voices" / f"{name}.onnx"
        if not model.exists():
            raise RuntimeError(f"Stimme fehlt: python -m piper.download_voices {name} --data-dir {model.parent}")
        _PIPER[name] = PiperVoice.load(model)
    speed, noise, _ = STYLES[style]
    with wave.open(str(path), "wb") as w:
        _PIPER[name].synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=speed, noise_scale=noise))


def _edge(cfg, text, style, path):
    import edge_tts

    speed = STYLES[style][0]
    mp3 = path.with_suffix(".mp3")

    async def go():
        voices = {v["ShortName"] for v in await edge_tts.list_voices()}
        if cfg["edge_voice"] not in voices:  # sonst fällt der Dienst still auf eine andere Stimme zurück
            raise RuntimeError(f"Unbekannte Stimme {cfg['edge_voice']}")
        await edge_tts.Communicate(text, cfg["edge_voice"], rate=f"{round((1 / speed - 1) * 100):+d}%",
                                  pitch=cfg["edge_pitch"]).save(str(mp3))

    for attempt in range(5):  # der Dienst bricht gelegentlich ab
        try:
            asyncio.run(go())
            break
        except Exception:
            mp3.unlink(missing_ok=True)
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", "48000", str(path)], check=True)
    mp3.unlink()


PROVIDERS = {"piper": _piper, "edge": _edge}


def speak(cfg, text, style, path):
    """Erzeugt eine WAV-Datei und gibt ihre Länge in Sekunden zurück."""
    style = style if style in STYLES else "storyteller"
    PROVIDERS[cfg["voice_provider"]](cfg, text, style, path)
    from . import audio

    x = audio.read_wav(path)
    loud = (abs(x) > 0.01).nonzero()[0]
    if not len(loud):
        raise RuntimeError(f"Voiceover ist stumm: {text!r}")
    # Stille an den Rändern kappen, damit Untertitel und Animation exakt sitzen
    x = x[max(0, loud[0] - 960): loud[-1] + 2400]
    audio.write_wav(path, x)
    return len(x) / audio.SR


def pause(style):
    return STYLES.get(style, STYLES["storyteller"])[2]
