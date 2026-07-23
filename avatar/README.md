# Digital Avatar

A speaking, head-and-shoulders **digital avatar** for the AI assistant — a synthetic face
that lip-syncs in real time to the assistant's local [Kokoro voice](../voice-agent/). It's
the visual half of the same assistant, not a separate product: it consumes the voice
pipeline's audio and phoneme stream and adds a face.

> **Status:** design phase. This directory holds the architecture and the avatar-audition
> tooling used to choose the look. Implementation follows the build phases in the design
> doc.

## The look

Chosen through a local, on-device audition of nine concept portraits (one identity — a
25-year-old brunette — across three styles). Ranked preference, which doubles as a
**risk ladder**:

1. **Photoreal** — primary target (highest fidelity, hardest to run locally in real time)
2. **Ready Player Me / 3D** — guaranteed-real-time local fallback
3. **Stylized 2D** — alternate brand direction

## How it works

```
Kokoro voice ──▶ audio ─────────────▶ lip-sync engine ──▶ frames ──▶ display
             └─▶ phonemes ─▶ visemes ─┘        ▲
                                    source.png (neutral identity frame)
```

The renderer is **routed and degradable**, mirroring the voice agent's local↔cloud brain:
local photoreal (MuseTalk) by default, a guaranteed-local 3D rig as fallback if real-time
photoreal can't keep up, and an optional cloud avatar API when fidelity must be maximal.

**Read the full design → [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**

## The main risk, stated plainly

Real-time **photorealistic** lip-sync on Apple Silicon is unproven for this stack. The
design manages that with a cloud escalation for fidelity and a guaranteed-local 3D fallback
for latency — so the assistant always has a working face.

## Layout

```
docs/ARCHITECTURE.md      → the design document
tools/avatar_concepts/    → local FLUX audition harness that generated the concept looks
assets/source.png         → canonical neutral identity frame (produced in build Phase 1)
```
