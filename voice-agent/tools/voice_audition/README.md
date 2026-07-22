# Voice audition harness

The scripts used to choose the agent's TTS voice. They generate the **same test
sentence** across many local (MLX) voices on your own machine, then build a self-contained
HTML page for A/B listening — so the decision is made on real on-device audio, not cloud
demos.

## What each script does

| Script | Role |
|---|---|
| `gen_samples.py` | Generates the Kokoro-82M voices (US + UK, male + female) and times each one |
| `gen_samples2.py` | Generates the heavier engines for contrast (Orpheus-3B, etc.) |
| `build_page.py` | Inlines every sample as a base64 data-URI and computes a waveform envelope |
| `template.html` | The audition page — click to play, star favorites, shortlist collects at the bottom |

## Running it

Requires Python 3.12 (3.14 breaks the g2p/tokenizer chain) and `uv`:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python mlx-audio "misaki[en]" soundfile
.venv/bin/python gen_samples.py        # → voicelab/*.wav
.venv/bin/python gen_samples2.py       # → more voicelab/*.wav
.venv/bin/python build_page.py         # → voices.json
# inject voices.json into template.html's /*__DATA__*/ marker → open in a browser
```

Generated `.wav`/`.m4a` samples and the built page are git-ignored; regenerate them
locally.

## Outcome

The audition selected three Kokoro-82M voices — `af_heart`, `af_nicole`, `bf_emma` — all
running at ~25× realtime. See [`../../docs/ARCHITECTURE.md`](../../docs/ARCHITECTURE.md) §5.8.
