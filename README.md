# AI Media Scaffolding

Architecture plans, design documents, and ideas for AI media systems — voice, video,
and beyond. This repository is a home for the *scaffolding* behind AI media work: how
the pieces fit together, what runs where, and why — captured as design before code.

Each project lives in its own directory with a self-contained design document. Some will
grow into implementations; others stay as reference architectures and ideas worth
keeping.

## Projects

| Project | What it is | Status |
|---|---|---|
| [**voice-agent**](voice-agent/) | Wake-word voice assistant for a MacBook — on-device STT/TTS/LLM, escalating to the Claude Agent SDK for tools and reasoning | 🟢 Design complete |
| [**avatar**](avatar/) | Real-time photorealistic talking-head avatar for the assistant — lip-synced on-device to the Kokoro voice, with a 3D fallback | 🟡 Design in progress |
| _other media_ | Additional AI media scaffolding — images, audio, multimodal | ⚪ Ideas |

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
- **Design before code.** Each project starts as a document that can be reviewed and
  argued with before anything is built.

## Layout

```
AI_Media_Scaffolding/
├── README.md              → this index
├── LICENSE                → Apache-2.0
├── voice-agent/           → local wake-word voice assistant
│   ├── README.md
│   ├── docs/ARCHITECTURE.md
│   └── tools/voice_audition/
└── avatar/                → real-time talking-head avatar for the assistant
    ├── README.md
    ├── docs/ARCHITECTURE.md
    └── tools/avatar_concepts/
```

New projects are added as sibling directories, each with its own README and design doc.

## License

[Apache-2.0](LICENSE). Individual projects may reference on-device models that carry
their own licenses — see each project's design document.
