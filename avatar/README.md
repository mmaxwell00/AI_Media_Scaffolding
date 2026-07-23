# Digital Avatar

A speaking, head-and-shoulders **digital avatar** for the AI assistant — a synthetic face
that lip-syncs in real time to the assistant's local [Kokoro voice](../voice-agent/). It's
the visual half of the same assistant, not a separate product: it consumes the voice
pipeline's audio and phoneme stream and adds a face.

> **Status:** design phase. This directory holds the architecture and the avatar-audition
> tooling used to choose the look. Implementation follows the build phases in the design
> doc.

## The look

Chosen through a local, on-device audition of nine concept portraits — one identity, a
**25-year-old brunette**, rendered across three styles so the choice was about style, not
three different people. All nine are in [`assets/concepts/`](assets/concepts/).

The ranked preference doubles as a **risk ladder** (see the [architecture](docs/ARCHITECTURE.md#2-the-decision-this-design-encodes)):

| 1 · Photoreal C — primary target | 2 · 3D B — local fallback | 3 · 2D B — alt direction |
|:---:|:---:|:---:|
| ![Photoreal C](assets/concepts/photoreal_3.jpg) | ![3D B](assets/concepts/rpm_2.jpg) | ![2D B](assets/concepts/illus_2.jpg) |
| Highest fidelity; hardest to run locally in real time | Guaranteed real-time & local, near-zero compute | Brandable middle ground, art-gated |

**Photoreal C** is the identity we build toward; **3D B** is the guaranteed-to-work
fallback if real-time photoreal can't hold up on-device.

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
