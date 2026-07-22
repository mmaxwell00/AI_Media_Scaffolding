"""Generate local TTS samples so we can A/B voices before committing to one."""
import sys, time, json, pathlib
import numpy as np
import soundfile as sf
from mlx_audio.tts.utils import load_model

OUT = pathlib.Path(__file__).parent / "voicelab"
OUT.mkdir(exist_ok=True)

TEXT = ("Good morning. I pulled the overnight build logs — two tests are failing, "
        "both in the auth module. Want me to walk through them?")

VOICES = [
    ("af_heart",    "US female, warm"),
    ("af_bella",    "US female, expressive"),
    ("af_nicole",   "US female, soft/close-mic"),
    ("af_aoede",    "US female, bright"),
    ("af_sarah",    "US female, neutral"),
    ("am_michael",  "US male, warm"),
    ("am_fenrir",   "US male, deep"),
    ("am_puck",     "US male, energetic"),
    ("am_onyx",     "US male, low/calm"),
    ("bf_emma",     "UK female, measured"),
    ("bf_isabella", "UK female, crisp"),
    ("bm_george",   "UK male, mature"),
    ("bm_fable",    "UK male, storyteller"),
    ("bm_lewis",    "UK male, casual"),
]

model = load_model("mlx-community/Kokoro-82M-4bit")
results = []

for voice, desc in VOICES:
    t0 = time.time()
    chunks = [seg.audio for seg in model.generate(text=TEXT, voice=voice, speed=1.0, lang_code="a" if voice[0] == "a" else "b")]
    elapsed = time.time() - t0
    audio = np.concatenate([np.asarray(c).reshape(-1) for c in chunks])
    dur = len(audio) / 24000
    path = OUT / f"kokoro_{voice}.wav"
    sf.write(path, audio, 24000)
    rtf = dur / elapsed
    results.append(dict(engine="Kokoro-82M", voice=voice, desc=desc,
                        file=path.name, gen_s=round(elapsed, 2),
                        audio_s=round(dur, 2), realtime_x=round(rtf, 1)))
    print(f"{voice:12s} {elapsed:5.2f}s gen / {dur:5.2f}s audio = {rtf:5.1f}x realtime", flush=True)

(OUT / "manifest.json").write_text(json.dumps(results, indent=2))
