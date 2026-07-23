# AI Media Scaffolding

Architecture plans, design documents, and ideas for AI media systems — voice, video,
and beyond. This repository is a home for the *scaffolding* behind AI media work: how
the pieces fit together, what runs where, and why — captured as design before code.

The through-line so far is a single **local-first AI assistant for a MacBook** (developed
against an Apple M4 Pro, 24 GB) — one assistant with a **voice** and a **face**, each
built as its own project but sharing one design philosophy: run on-device by default,
stream everything, and reach for the cloud only when it clearly earns its keep.

Each project lives in its own directory with a self-contained design document. Some will
grow into implementations; others stay as reference architectures and ideas worth
keeping.

## Projects

| Project | What it is | Status |
|---|---|---|
| [**voice-agent**](voice-agent/) | Wake-word voice assistant — on-device STT/TTS/LLM, escalating to the Claude Agent SDK for tools and reasoning | 🟢 Design complete |
| [**avatar**](avatar/) | Real-time talking-head avatar for the assistant — lip-synced on-device to the Kokoro voice, with a 3D fallback | 🟡 Design in progress |
| _other media_ | Additional AI media scaffolding — images, audio, multimodal | ⚪ Ideas |

## Where things stand

Both projects made their key choices by **auditioning real options on-device** — not by
reading spec sheets — so the decisions below are grounded in what actually runs on the
target hardware.

**voice-agent — design complete.** Wake-word interaction; the whole conversational loop is
local, escalating to Claude only when a turn needs tools or real reasoning.

- **Voice (TTS):** Kokoro-82M via MLX, ~25× realtime on the M4 Pro. Three shortlisted
  voices from a [local audition](voice-agent/tools/voice_audition/) — `af_heart` (warm US),
  `af_nicole` (soft US), `bf_emma` (measured UK) — swappable by config.
- **Ears (STT):** Parakeet-MLX (faster and more accurate than Whisper on Apple Silicon).
- **Brain:** local LLM via Ollama by default, routed to the Claude Agent SDK for hard turns.

**avatar — design in progress.** A synthetic head-and-shoulders face that lip-syncs to the
Kokoro voice, driven by the voice pipeline's audio and phoneme stream.

- **Identity:** a 25-year-old brunette, chosen from a [local FLUX audition](avatar/assets/concepts/)
  of nine concepts across three styles.
- **Ranked look (a risk ladder):** Photoreal C (primary) → 3D B (guaranteed-local fallback)
  → 2D B. The renderer degrades down this ladder — local photoreal by default, a 3D rig
  when latency must win, cloud escalation when fidelity must win.

```mermaid
flowchart LR
    mic([mic]) --> ww[wake word] --> stt[STT] --> brain{brain}
    brain -->|local| llm[Ollama]
    brain -->|hard turn| claude[Claude Agent SDK]
    llm & claude --> tts[Kokoro TTS]
    tts --> spk([voice out])
    tts -->|audio + phonemes| face[avatar lip-sync]
    face --> disp([face out])
```

## What "scaffolding" means here

The focus is **architecture, not just implementation**: component boundaries and their
contracts, data flow, the local-vs-cloud decisions, latency budgets, model choices, and
the tradeoffs behind each. A good scaffold is one someone else — or a future me — can
read and build from.

Recurring themes across these projects:

- **Local-first where it's viable.** Apple Silicon and MLX make a lot of on-device work
  practical; the cloud is reached for deliberately, not by default.
- **Streaming pipelines.** Media work lives and dies on perceived latency — start
  producing output before the input is fully processed.
- **Swappable modules behind stable contracts.** Models and engines change fast; the
  architecture shouldn't have to.
- **Decide by auditioning.** Choices (voices, avatar looks) are made from real, on-device
  samples, and the harnesses that produced them are kept in each project's `tools/`.
- **Design before code.** Each project starts as a document that can be reviewed and
  argued with before anything is built.

## Layout

```
AI_Media_Scaffolding/
├── README.md              → this index
├── LICENSE                → Apache-2.0
├── voice-agent/           → local wake-word voice assistant  (design complete)
│   ├── README.md
│   ├── docs/ARCHITECTURE.md
│   └── tools/voice_audition/     → local TTS audition harness
└── avatar/                → real-time talking-head avatar     (design in progress)
    ├── README.md
    ├── docs/ARCHITECTURE.md
    ├── assets/concepts/          → the 9 auditioned concept looks
    └── tools/avatar_concepts/    → local FLUX audition harness
```

New projects are added as sibling directories, each with its own README and design doc.

## License

[Apache-2.0](LICENSE). Individual projects may reference on-device models that carry
their own licenses — see each project's design document.
