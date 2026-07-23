# Avatar concept audition

The tooling used to choose the assistant's look. It generates head-and-shoulders concept
portraits of **one fixed identity** across the three candidate styles, entirely
**on-device** (FLUX.1-schnell via MLX / mflux), then assembles them into a self-contained
gallery for side-by-side comparison — the visual counterpart to the
[voice audition](../../../voice-agent/tools/voice_audition/).

## What each file does

| File | Role |
|---|---|
| `gen_avatars.sh` | Generates 9 looks (3 photoreal, 3 Ready-Player-Me-style 3D, 3 stylized 2D), same 25-year-old brunette throughout |
| `build_avatars.py` | Compresses each PNG to JPEG (via `sips`), inlines as data URIs, builds the gallery |
| `template_avatars.html` | The gallery page — click to enlarge, star favorites, shortlist collects at the bottom |

## Running it

Requires Python 3.12 and `uv`, on Apple Silicon:

```bash
uv venv --python 3.12 .venv-img
uv pip install --python .venv-img/bin/python mflux
# First run downloads FLUX.1-schnell 4-bit (~9 GB, one-time)
./gen_avatars.sh                       # → avatarlab/*.png
python build_avatars.py                # → avatar-concepts.html
```

Generated images and the built page are git-ignored; regenerate locally. Peak memory on
an M4 Pro is ~16 GB, well within 24 GB.

## Outcome

Ranked preference: **Photoreal C** (primary) → **3D B** (fallback) → **2D B**. The chosen
photoreal look becomes the identity that the [architecture](../../docs/ARCHITECTURE.md)
neutralizes into a `source.png` and drives with a lip-sync engine.
