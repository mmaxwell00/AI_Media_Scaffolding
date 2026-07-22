"""Build the voice audition page: inline every sample as a data URI + waveform envelope."""
import base64, json, pathlib
import numpy as np, soundfile as sf

HERE = pathlib.Path(__file__).parent
LAB = HERE / "voicelab"

rows = json.loads((LAB / "manifest.json").read_text()) + json.loads((LAB / "manifest2.json").read_text())

ENGINE_META = {
    "Kokoro-82M": dict(params="82M", license="Apache 2.0", clone=False,
                       note="Tiny StyleTTS2-lineage model. Ships 50+ fixed voices."),
    "Orpheus-3B": dict(params="3B", license="Apache 2.0", clone=True,
                       note="Llama-3B backbone over SNAC codec. Understands emotive tags."),
}

def envelope(wav_path, buckets=72):
    a, _ = sf.read(wav_path, dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    pad = (-len(a)) % buckets
    a = np.concatenate([a, np.zeros(pad, dtype="float32")])
    rms = np.sqrt((a.reshape(buckets, -1) ** 2).mean(axis=1))
    rms = rms / (rms.max() or 1)
    return [int(round(v * 100)) for v in rms]

out = []
for r in rows:
    stem = pathlib.Path(r["file"]).stem
    m4a, wav = LAB / f"{stem}.m4a", LAB / f"{stem}.wav"
    if not m4a.exists():
        continue
    r["audio"] = "data:audio/mp4;base64," + base64.b64encode(m4a.read_bytes()).decode()
    r["env"] = envelope(wav)
    r["engine"] = r["engine"].replace("Orpheus-3B", "Orpheus-3B")
    out.append(r)

(HERE / "voices.json").write_text(json.dumps(dict(voices=out, engines=ENGINE_META)))
print(f"{len(out)} voices, {len(json.dumps(out))/1e6:.2f} MB payload")
