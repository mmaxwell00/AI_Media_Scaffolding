"""Second pass: the heavier / more expressive engines, for contrast with Kokoro."""
import time, json, pathlib
import numpy as np, soundfile as sf
from mlx_audio.tts.utils import load_model

OUT = pathlib.Path(__file__).parent / "voicelab"
TEXT = ("Good morning. I pulled the overnight build logs — two tests are failing, "
        "both in the auth module. Want me to walk through them?")

JOBS = [
    ("Orpheus-3B",  "mlx-community/orpheus-3b-0.1-ft-4bit", 24000,
     [("tara", "US female, conversational"), ("leo", "US male, conversational"),
      ("jess", "US female, bright"), ("dan", "US male, laid-back")]),
    ("VibeVoice-0.5B", "mlx-community/VibeVoice-Realtime-0.5B-8bit", 24000,
     [("Alice", "streaming-optimized female")]),
    ("KittenTTS-mini", "mlx-community/kitten-tts-mini-0.8", 24000,
     [("expr-voice-2-f", "tiny model, female"), ("expr-voice-3-m", "tiny model, male")]),
]

results = []
for engine, repo, sr, voices in JOBS:
    try:
        model = load_model(repo)
    except Exception as e:
        print(f"SKIP {engine}: {e}", flush=True)
        continue
    for voice, desc in voices:
        try:
            t0 = time.time()
            chunks = [seg.audio for seg in model.generate(text=TEXT, voice=voice)]
            elapsed = time.time() - t0
            audio = np.concatenate([np.asarray(c).reshape(-1) for c in chunks])
            dur = len(audio) / sr
            name = f"{engine.split('-')[0].lower()}_{voice}.wav"
            sf.write(OUT / name, audio, sr)
            results.append(dict(engine=engine, voice=voice, desc=desc, file=name,
                                gen_s=round(elapsed, 2), audio_s=round(dur, 2),
                                realtime_x=round(dur / elapsed, 1)))
            print(f"{engine:16s} {voice:16s} {elapsed:6.2f}s gen / {dur:5.2f}s audio = {dur/elapsed:5.1f}x", flush=True)
        except Exception as e:
            print(f"FAIL {engine}/{voice}: {type(e).__name__}: {e}", flush=True)

(OUT / "manifest2.json").write_text(json.dumps(results, indent=2))
