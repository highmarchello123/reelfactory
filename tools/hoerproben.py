"""Denselben Satz mit mehreren Stimmen sprechen, zum Vergleichen."""
import asyncio
import subprocess
import sys
import wave

import edge_tts
from piper import PiperVoice, SynthesisConfig

from reelfactory import config

TEXT = ("Wähl falsch, und ihr seht den Morgen nicht. Neun Minuten vorher. "
        "Du trinkst Kaffee auf dem Balkon. Dann schreit dein Handy. Raketenalarm. Keine Übung.")
OUT = config.DATA / "hoerproben"
OUT.mkdir(parents=True, exist_ok=True)
VOICES = config.DATA / "voices"

# Microsoft (edge): Nummer, Stimme, Tempo, Tonhöhe
EDGE = [("2_andrew_dramatisch", "en-US-AndrewMultilingualNeural", "-4%", "-4Hz"), ("3_brian", "en-US-BrianMultilingualNeural", "-4%", "-4Hz"),
        ("4_jan_schweizer", "de-CH-JanNeural", "-4%", "-4Hz")]


async def edge():
    known = {v["ShortName"] for v in await edge_tts.list_voices()}
    for name, voice, rate, pitch in EDGE:
        if voice not in known:
            print("fehlt:", voice)
            continue
        await edge_tts.Communicate(TEXT, voice, rate=rate, pitch=pitch).save(str(OUT / f"{name}.mp3"))
        print(name)


def piper(name, model, speaker=None):
    path = VOICES / f"{model}.onnx"
    if not path.exists():
        subprocess.run([sys.executable, "-m", "piper.download_voices", model, "--data-dir", str(VOICES)], check=True)
    v = PiperVoice.load(path)
    ids = v.config.speaker_id_map or {}
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        v.synthesize_wav(TEXT, w, syn_config=SynthesisConfig(speaker_id=ids.get(speaker) if speaker else None,
                                                             length_scale=1.02, noise_scale=0.75))
    print(name, sorted(ids) if ids else "")


asyncio.run(edge())
