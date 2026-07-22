# Local Voice Agent

A wake-word voice assistant that runs on a MacBook. You say a wake phrase, speak, and it
**speaks back** — with speech recognition, text-to-speech, and a fast conversational LLM
all running **on-device**. Harder turns escalate transparently to the
[Claude Agent SDK](https://pypi.org/project/claude-agent-sdk/) (the same engine as Claude
Code) for tools and real reasoning.

> **Status:** design phase. This repository currently holds the architecture and the
> voice-audition tooling used to choose the TTS voice. Implementation follows the build
> phases in the architecture doc.

## Why

Cloud voice assistants send everything you say to a server and cost money per word. On
Apple Silicon, the models are now good enough to keep the whole conversational loop
local — instant, private, and free — while still reaching for a frontier model when a
turn actually needs it.

## How it works

```
🎙  mic → wake word → VAD → speech-to-text → router → 🔊 speech out
                                              ├─ local LLM (Ollama)      ← fast, offline, default
                                              └─ Claude Agent SDK        ← tools & reasoning
```

The design streams the whole way through: the agent starts *speaking* the first sentence
of its answer while the rest is still being generated, so it feels like a conversation
rather than a request-response.

**Read the full design → [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**

## Stack

| Layer | Choice | Why |
|---|---|---|
| Wake word | openWakeWord | Trainable phrases, cheap, always-on |
| Endpointing | Silero VAD | Tiny, accurate speech detection |
| Speech-to-text | Parakeet (MLX) | Faster and more accurate than Whisper on Apple Silicon |
| Conversational LLM | Qwen3-8B / Llama-3.1-8B via Ollama | Instant, offline, free |
| Reasoning & tools | Claude Agent SDK | Frontier capability when a turn needs it |
| Text-to-speech | Kokoro-82M (MLX) | ~25× realtime, natural, Apache-2.0 |

Everything local runs through [MLX](https://github.com/ml-explore/mlx) on the Apple
Neural Engine and GPU.

## Target hardware

Developed against a MacBook with an Apple M4 Pro and 24 GB of unified memory. The whole
pipeline fits with room to spare; the local LLM (~5 GB) dominates the footprint.

## Voices

The three shortlisted voices from the audition are all Kokoro built-ins, so switching
between them is a one-line config change:

- `af_heart` — warm US female (default)
- `af_nicole` — soft, close-mic US female
- `bf_emma` — measured UK female

## Repository layout

```
docs/ARCHITECTURE.md   → the design document
tools/voice_audition/  → harness that generated local voice samples for A/B comparison
```

## License

[Apache-2.0](LICENSE). The on-device models carry their own licenses — see the model
table in the architecture document.
