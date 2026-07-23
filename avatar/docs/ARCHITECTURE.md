# Architecture — Digital Avatar

A speaking, head-and-shoulders **digital avatar** for the AI assistant: a face that
lip-syncs, in real time, to the assistant's own [Kokoro voice](../../voice-agent/). The
avatar is the visual half of the same assistant — it consumes the voice pipeline's audio
(and the phonemes it already computes) rather than being a separate product.

This is a **design document**. It defines the components, their contracts, the data flow,
and the decisions behind them. It contains no implementation code — that follows once the
design is agreed.

---

## 1. Goals and non-goals

### Goals

- **One assistant, two channels.** The avatar is driven by the *same* turn the voice
  pipeline is already speaking. It adds a face; it does not add a second brain.
- **Lip-sync to the local voice.** The mouth (and ideally head, eyes, brows) move in sync
  with the Kokoro TTS audio.
- **Conversational, not cinematic.** Real-time responsiveness matters more than
  film-grade rendering. The avatar should start moving when the voice starts speaking.
- **Interruptible.** When the user barges in, the avatar stops with the voice — no
  talking head finishing a sentence nobody is hearing.
- **Local-first, with a fidelity escape hatch.** Default to on-device rendering to match
  the voice agent's ethos; allow an opt-in cloud path when maximum realism is worth it.

### Non-goals (v1)

- Not full-body, not gestures, not a virtual environment — head and shoulders only.
- Not a video-production tool. Making arbitrary talking-head clips from scripts is out of
  scope; this renders *the assistant, live*.
- No photoreal identity of a **real person**. The face is synthetic (see §3).

---

## 2. The decision this design encodes

The look was chosen through a local audition: nine concept portraits of one identity — a
25-year-old brunette — rendered on-device across three styles (harness in
[`tools/avatar_concepts/`](../tools/avatar_concepts/), the generated concepts in
[`assets/concepts/`](../assets/concepts/)). Ranked preference:

| Rank | Look | Style | Role in this design |
|---|---|---|---|
| **1** | **Photoreal C** | Photorealistic | **Primary target** — the identity we build toward |
| 2 | 3D B | Ready Player Me / 3D | **Fallback** — guaranteed real-time & local |
| 3 | 2D B | Stylized 2D | Second fallback / alt brand direction |

This ranking doubles as a **risk ladder**. Photoreal is the highest-fidelity look and the
least-certain to hit real-time on-device; the 3D option is the one that is *guaranteed* to
work cheaply and in real time. The architecture is therefore built to **degrade
gracefully down this ladder** rather than betting everything on photoreal.

> **Provenance of the chosen identity.** Photoreal C was generated locally with
> FLUX.1-schnell (4-bit, MLX), seed `33`, a "calm professional neutral expression,
> cool-gray background" prompt. Keeping *this exact face* is an identity-locking problem
> (§3), not something a re-prompt reproduces.

---

## 3. Identity pipeline — locking the face

A talking-head engine animates a **source frame**. Two properties matter:

1. **Neutral, closed-mouth, frontal.** Lip-sync engines synthesize mouth motion *onto* the
   source; a source caught mid-smile with teeth showing fights that and looks wrong. The
   chosen concept is mid-smile, so it must be converted to a neutral base.
2. **Identity stability.** The avatar must be the *same person* every session. FLUX
   text-to-image does not reproduce a face from a prompt; a different seed is a different
   person.

Both point to a **reference-based** step rather than re-generation:

- **Neutralize the expression** via image-to-image / inpainting on the mouth region of
  Photoreal C, or
- **Lock the identity** with an IP-Adapter / reference-image conditioning, or a small
  trained identity (LoRA / "Soul"), so the neutral frame — and any future variants
  (blinking, slight head turns) — stay on-model.

Output of this stage: a single canonical **`source.png`** (neutral, closed-mouth, frontal,
plain background) plus, optionally, a locked identity model for regeneration. Everything
downstream animates that frame.

**Why not a real person's face:** using a real individual's likeness raises consent and
impersonation problems. The identity here is fully synthetic and owned by the project.

---

## 4. How the avatar attaches to the voice agent

The avatar is a **consumer of the existing turn**, not a parallel pipeline. The voice
agent already produces two things the avatar needs: the **audio stream** and, because the
Kokoro path runs g2p through misaki, a **phoneme/timing stream**.

```mermaid
flowchart LR
    subgraph voice[Voice agent -- existing]
        brain[Brain] --> seg[Sentence segmenter] --> tts[Kokoro TTS]
        tts --> audio[(Audio stream)]
        tts --> phon[(Phoneme + timing stream)]
        audio --> play([Speaker])
    end
    subgraph avatar[Avatar -- this design]
        phon --> viseme[Viseme mapper]
        audio --> lipsync[Lip-sync engine]
        src[(source.png)] --> lipsync
        viseme --> lipsync
        lipsync --> frames[Frame stream] --> disp([Display])
    end
    cancel[[Barge-in cancel]] -. stops .-> lipsync
    cancel -. stops .-> frames
```

The **phoneme stream is the gift here**: for the 3D and 2D fallbacks, visemes derived from
misaki phonemes drive mouth blendshapes directly, with near-zero latency and no extra
model. For photoreal, phonemes can still guide/stabilize the audio-driven model. Either
way, the avatar reuses data the voice stack already computes.

---

## 5. Rendering engine — a routed, degradable choice

Mirroring the brain's local↔cloud router, the avatar renderer is **routed by fidelity
need and degradable down the risk ladder**. All engines sit behind one contract:
`(source frame, audio, phonemes) → ordered frame stream, cancellable`.

```mermaid
flowchart TD
    turn[Assistant is speaking] --> mode{Render mode}
    mode -->|default, local| ms[MuseTalk -- real-time lip-sync<br/>CoreML/ONNX on Apple Silicon]
    mode -->|high fidelity, opt-in| cloud[Cloud avatar API<br/>Hedra / D-ID / HeyGen]
    ms -->|not real-time enough| fb1[Fallback: 3D rigged avatar<br/>viseme-driven, guaranteed real-time]
    fb1 --> disp([Display])
    ms --> disp
    cloud --> disp
```

| Tier | Engine | Look | Real-time on M4 Pro | Network | When |
|---|---|---|---|---|---|
| **Primary (local)** | MuseTalk (CoreML port) | Photoreal | Target ~fps via CoreML; **unproven for this stack** | None | Default everyday use |
| **Escalation (cloud)** | Hedra / D-ID / HeyGen | Photoreal, top fidelity | Yes (streamed) | Yes | When realism must be maximal |
| **Fallback (local)** | 3D rigged (Ready Player Me + visemes) | Stylized 3D (look #2) | **Yes, trivially** | None | If local photoreal can't keep up |

The honest position: **photoreal real-time on Apple Silicon is the project's main technical
risk.** MuseTalk hits 30fps on NVIDIA and there is a third-party CoreML/ONNX port for
Apple Silicon, but real-time at usable resolution on *this* machine is not yet proven. The
design manages that risk two ways — a **cloud escalation** for when fidelity must win, and
a **guaranteed-local 3D fallback** (look #2) for when latency must win — so the assistant
always has a working face.

---

## 6. Frame delivery and the display surface

The lip-sync engine emits frames; something shows them. Options, cheapest integration
first:

- **Local web view** (recommended): render frames to a `<canvas>`/`<video>` in a small
  always-on window or a panel of the assistant UI. Trivial for the 3D path (it's a WebGL
  scene already) and straightforward for photoreal (push frames over a local socket).
- **Native window**: a lightweight macOS window driven directly by the engine.

The display is deliberately thin — it just consumes the frame stream. Keeping it separate
means the same renderer can feed a desktop window today and, say, a menu-bar popover later
without touching the engine.

---

## 7. Concurrency and barge-in

The avatar inherits the voice agent's **shared cancellation token**. A turn drives voice
and face together; a barge-in cancels both.

```mermaid
sequenceDiagram
    participant U as User
    participant V as Voice pipeline
    participant A as Avatar renderer
    participant D as Display
    V->>A: turn starts (audio + phonemes)
    A->>D: frames (mouth moving in sync)
    Note over U,D: User interrupts
    U-->>V: speech during playback
    V-->>A: cancel token fires
    A->>D: stop frames, return to idle (neutral loop)
    Note over A,D: Idle = subtle blink/breath loop on source.png
```

Between turns the avatar is **not frozen** — it plays a subtle **idle loop** (blinking,
tiny head/breath motion) so it reads as alive, then transitions into speech when a turn
starts and back to idle when it ends or is cancelled. For the 3D path idle animation is
free; for photoreal it's a short pre-rendered or procedurally-warped loop on the source
frame.

---

## 8. Latency budget

The avatar must not add perceptible lag to the voice. Because it is driven by the same
audio, the target is **frame output locked to audio playback** — the mouth leads or
matches the sound, never trails it.

| Stage | Target | Notes |
|---|---|---|
| Source frame | precomputed, 0 ms | `source.png` prepared once, offline |
| Viseme mapping (3D/2D) | ~0 ms | Reuses misaki phonemes already produced |
| Lip-sync inference (photoreal) | ≤ per-frame budget at target fps | The real-time risk; CoreML-dependent |
| First frame after voice starts | ≤ ~150 ms | Should feel simultaneous with first audio |

If photoreal inference can't hold the per-frame budget, the router drops to the 3D
fallback (§5) rather than letting the face lag the voice.

---

## 9. Model and tool summary

| Role | Tool | Local? | Notes |
|---|---|---|---|
| Concept/identity generation | FLUX.1-schnell (MLX / mflux) | Yes | Used for the audition; 4-bit, ~9 GB |
| Expression neutralize / identity lock | IP-Adapter / img2img / LoRA | Yes | Produces the canonical `source.png` |
| Photoreal lip-sync (primary) | MuseTalk (CoreML/ONNX port) | Yes | Real-time on NVIDIA; Apple-Silicon real-time unproven |
| High-fidelity lip-sync (escalation) | Hedra / D-ID / HeyGen | No | Streamed, top realism, per-use cost |
| 3D fallback | Ready Player Me + viseme rig (Three.js / TalkingHead) | Yes | Guaranteed real-time, negligible compute |
| Viseme source | misaki phonemes (from voice agent) | Yes | Already computed by the Kokoro path |

---

## 10. Integration points with the voice agent

The avatar depends on three things the [voice agent](../../voice-agent/docs/ARCHITECTURE.md)
must expose:

1. **Audio tap** — the same 24 kHz TTS stream that goes to the speaker, also forked to the
   lip-sync engine.
2. **Phoneme/timing tap** — the misaki phoneme sequence with timings, for viseme mapping.
3. **Cancellation token** — the existing barge-in signal, so the face stops with the voice.

These are additive: the voice agent works with or without the avatar attached, and the
avatar is a subscriber. This keeps the two projects independently buildable.

---

## 11. Build phases

1. **Static identity.** Produce the canonical `source.png` — neutralize Photoreal C's
   expression and lock the identity. Deliverable: a reusable, on-model neutral frame.
2. **Fallback first (de-risk).** Stand up the **3D rigged** path (look #2) driven by
   misaki visemes in a local web view. This guarantees a working talking face early and
   proves the audio/phoneme/cancel integration — independent of the photoreal risk.
3. **Photoreal local.** Bring up MuseTalk on the CoreML path against `source.png`; measure
   real fps and quality on the M4 Pro. This is the go/no-go on local photoreal.
4. **Route + escalate.** Wire the fidelity router (§5): local photoreal by default, 3D
   fallback when it can't keep up, optional cloud escalation for max realism.
5. **Aliveness.** Idle loop (blink/breath), smooth speech↔idle transitions, barge-in
   polish, display surface in the assistant UI.

Phase 2 before Phase 3 is deliberate: it means the assistant has a face that works *before*
we gamble on the hard part.

---

## 12. Directory layout

```
avatar/
├── README.md
├── docs/
│   └── ARCHITECTURE.md          # this document
├── assets/
│   └── source.png               # canonical neutral identity frame (produced in Phase 1)
├── tools/
│   └── avatar_concepts/         # the local audition harness used to choose the look
└── src/                         # (future) renderer, viseme mapper, router, display
```

---

## 13. Open questions

- **Local photoreal go/no-go.** Does MuseTalk-on-CoreML hit usable fps and resolution on
  the M4 Pro? Phase 3 answers this; everything about tier ordering depends on it.
- **Identity-lock method.** IP-Adapter reference conditioning vs a small trained LoRA/Soul
  for the face — which gives the more stable, reusable identity?
- **Cloud escalation provider.** If/when a cloud tier is added, which (Hedra, D-ID,
  HeyGen) — and is the trigger manual ("show me in HD") or automatic?
- **Display surface.** Standalone always-on window vs a panel inside the assistant UI vs a
  menu-bar popover.
- **Resolution strategy for photoreal.** MuseTalk's native output is low-res; upscale per
  frame (cost) or accept a smaller avatar window?
