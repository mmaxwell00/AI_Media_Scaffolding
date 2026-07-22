# Architecture

A wake-word voice agent that runs entirely on a MacBook. Speech in, speech out,
with a brain that routes between a local LLM for fast conversational turns and the
Claude Agent SDK for anything that needs real reasoning or tools.

This is a **design document**. It defines the components, their contracts, the data
flow, and the decisions behind them. It intentionally contains no implementation code —
that follows once the design is agreed.

---

## 1. Goals and non-goals

### Goals

- **Local-first.** Wake word, speech-to-text, and text-to-speech all run on-device.
  No audio leaves the machine unless a turn is explicitly routed to the cloud.
- **Conversational latency.** Time from end-of-speech to first spoken audio should sit
  under ~1 second for local turns, which is roughly human turn-taking.
- **Voice-first output.** The agent replies by speaking. Text is a transcript, not the
  primary channel.
- **Capable when it matters.** Simple turns stay local and instant; hard turns (code,
  file edits, tools, multi-step reasoning) escalate to the Claude Agent SDK — the same
  engine as Claude Code — as a library call.
- **Swappable parts.** STT, LLM, and TTS are modules behind stable contracts. Changing
  the TTS voice or the local model is a config change, not a code change.

### Non-goals (for the first version)

- Not a general smart-home hub or multi-user system.
- Not a phone/telephony bridge.
- No always-on cloud streaming — the cloud is opt-in per turn.
- No custom voice cloning in v1 (the chosen voices are Kokoro's built-in set).

---

## 2. Target environment

| Property | Value |
|---|---|
| Machine | MacBook, Apple Silicon (developed against an M4 Pro) |
| Memory | 24 GB unified |
| OS | macOS 26 |
| Accelerator | Apple Neural Engine + GPU via **MLX** |
| Runtime | Python 3.12 (3.14 breaks the g2p/tokenizer dependency chain) |
| Package manager | `uv` |
| Always-on cost | Wake-word detector only — everything else is idle until triggered |

Everything in the pipeline was chosen to run on this class of machine with headroom to
spare. Peak memory is dominated by whichever models are resident (see §9).

---

## 3. System overview

```mermaid
flowchart LR
    mic([Microphone]) --> ww[Wake-word<br/>detector]
    ww -- "wake" --> vad[VAD /<br/>endpointer]
    vad --> stt[STT<br/>Parakeet-MLX]
    stt -- transcript --> orch{Orchestrator}
    orch -- "simple turn" --> local[Local LLM<br/>Ollama]
    orch -- "hard turn / tools" --> cloud[Claude Agent SDK]
    local -- token stream --> seg[Sentence<br/>segmenter]
    cloud -- token stream --> seg
    seg -- sentence --> tts[TTS<br/>Kokoro-82M]
    tts -- audio --> play([Speaker])
    play -. "barge-in / cancel" .-> orch
```

The core idea is a **streaming spine**: audio and tokens flow through the system in
small chunks so that the agent starts *speaking* the first sentence while the rest of
the answer is still being generated. Nothing waits for a full response.

---

## 4. Turn lifecycle

A single interaction, from silence to spoken reply:

```mermaid
sequenceDiagram
    participant U as User
    participant WW as Wake word
    participant V as VAD
    participant S as STT
    participant O as Orchestrator
    participant B as Brain (local / cloud)
    participant T as TTS
    participant P as Playback

    U->>WW: "Hey Claude…"
    WW->>V: activate capture
    U->>V: "…what's failing in the build?"
    V->>V: detect end-of-speech (endpoint)
    V->>S: finalized audio segment
    S->>O: transcript
    O->>O: classify turn (local vs cloud)
    O->>B: dispatch prompt
    B-->>O: token stream
    O->>T: first complete sentence
    T->>P: audio chunk (speaking begins)
    B-->>O: remaining tokens
    O->>T: next sentence
    T->>P: audio chunk
    Note over U,P: If user speaks during playback,<br/>barge-in cancels B, T, and P.
```

The latency that matters is **end-of-speech → first audio out**, not
end-of-speech → full answer. Streaming makes those two numbers very different.

---

## 5. Components

Each component is a module behind a narrow contract. The contract — not the
implementation — is what the rest of the system depends on.

### 5.1 Audio I/O

Owns the microphone and the speaker. Captures mono PCM at 16 kHz for the recognition
path (wake word, VAD, STT all expect 16 kHz) and plays back 24 kHz audio from the TTS
stage. Runs capture and playback on independent streams so the agent can listen while
it speaks — the prerequisite for barge-in.

| Responsibility | Detail |
|---|---|
| Capture | Continuous 16 kHz mono, chunked into ~30 ms frames |
| Playback | Queue of 24 kHz float samples from TTS, cancellable mid-stream |
| Duplex | Capture never stops during playback (enables barge-in) |
| Device changes | Handle mic/speaker hot-swap without crashing the loop |

### 5.2 Wake-word detector

The only always-on model. Listens to the capture stream and fires when it hears the
chosen phrase. It must be cheap (it runs 100% of the time) and tunable for
false-accept vs false-reject.

- **Recommended:** [openWakeWord](https://github.com/dscripka/openWakeWord) — trainable
  custom phrases, small, runs comfortably on CPU.
- **Alternative:** Porcupine (proprietary, very low CPU) if a polished prebuilt phrase
  is preferred over an open one.
- Output: a single "wake" event with a timestamp. It does not capture speech itself —
  it hands control to the VAD/endpointer.

### 5.3 VAD / endpointer

After a wake event, decides where the user's utterance starts and — critically — where
it *ends*, so the transcript can be finalized without the user pressing anything.

- **Recommended:** [Silero VAD](https://github.com/snakers4/silero-vad) — accurate,
  tiny, frame-level speech probabilities.
- Endpointing rule: end the utterance after a configurable trailing silence
  (≈500–700 ms) below the speech threshold. This value is the main "feels snappy vs
  cuts me off" tuning knob.
- Also provides a barge-in signal during playback: sustained speech while the agent is
  talking triggers cancellation (see §6).

### 5.4 Speech-to-text (STT)

Turns the finalized audio segment into text.

- **Choice:** [`parakeet-mlx`](https://github.com/senstella/parakeet-mlx) — NVIDIA
  Parakeet running on MLX. On Apple Silicon it transcribes many times faster than
  realtime with accuracy at or above whisper-large-v3.
- **Why not Whisper:** Whisper is the reflex choice, but on Apple Silicon Parakeet is
  both faster and more accurate for English. Whisper remains a drop-in fallback behind
  the same contract if multilingual support is needed later.
- Contract: audio segment in → transcript string out. Streaming partials are optional
  and not required by the rest of the pipeline.

### 5.5 Orchestrator

The spine. Owns the turn lifecycle, decides where a turn goes, manages conversation
state, and coordinates cancellation. Everything else is a service it calls.

Responsibilities:

- Receive a transcript, classify the turn (§7), dispatch to the local model or the
  cloud SDK.
- Consume the brain's **token stream** and feed the sentence segmenter.
- Maintain conversation history and a running summary so context survives across turns
  without unbounded growth.
- Handle barge-in: on a cancel signal, stop generation, stop TTS, flush playback,
  and return to listening.
- Own the config: active voice, active local model, endpoint timings, routing policy.

### 5.6 Brain — routed generation

Two backends behind one "generate a streamed reply" contract.

**Local LLM (default path).**
- Served by [Ollama](https://ollama.com), already installed on the target machine.
- Candidate models: Qwen3-8B or Llama-3.1-8B (≈5 GB quantized) — fast, fully offline,
  free. Handles chitchat, quick facts, intent, short answers.
- Streams tokens so speaking can start immediately.

**Claude Agent SDK (escalation path).**
- The [`claude-agent-sdk`](https://pypi.org/project/claude-agent-sdk/) Python package —
  the same engine as Claude Code, driven programmatically via `ClaudeSDKClient`.
- Handles turns that need tools, file edits, code, web, or genuine multi-step
  reasoning. Also streams.
- This is the path that makes audio leave the machine, so it is gated by the router and
  surfaced to the user (§11).

Both backends expose the same shape to the orchestrator: prompt + history in, async
token stream out, cancellable. The orchestrator does not care which one answered.

### 5.7 Sentence segmenter

Sits between the token stream and TTS. Buffers tokens until it has a speakable unit —
a full sentence or a clause at a natural boundary — then emits it. This is the single
most important latency trick in the system: it lets TTS start on sentence one while the
model is still generating sentence three.

- Splits on sentence-final punctuation, with a max-length fallback so a long
  run-on still gets spoken in chunks.
- Strips or rewrites things that don't speak well (markdown, code fences, URLs) before
  they reach TTS.

### 5.8 Text-to-speech (TTS)

Turns each sentence into audio.

- **Engine:** [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via
  [`mlx-audio`](https://github.com/Blaizzy/mlx-audio), 4-bit quantized.
- **Performance on target hardware:** ~25× realtime — roughly 0.3 s to synthesize an
  8-second reply, warm. Effectively free relative to the rest of the turn.
- **Voices (selected during audition):** all three are Kokoro built-ins, so switching
  between them is a config value with zero code change:

  | Voice | Character | Code |
  |---|---|---|
  | Warm US female | Default; friendly, natural | `af_heart` |
  | Soft US female | Close-mic, gentle | `af_nicole` |
  | Measured UK female | Composed, British | `bf_emma` |

- Contract: text in → 24 kHz float audio out, produced fast enough that TTS is never the
  bottleneck. The engine is swappable — a higher-fidelity, slower engine (e.g.
  Orpheus-3B at ~1.3× realtime) can sit behind the same contract if the voice bar rises.

### 5.9 Playback

Consumes TTS audio chunks and plays them in order through the speaker stream. Must be
**interruptible**: on a cancel signal it stops immediately and drops any queued audio,
rather than finishing the current sentence. Reports "playback finished" so the
orchestrator knows when the agent has truly stopped talking.

---

## 6. Concurrency and interruption

The pipeline is a set of concurrent stages connected by bounded queues, not a
call-and-wait chain. Audio capture, generation, synthesis, and playback all run at
once.

```mermaid
flowchart TB
    subgraph always[Always running]
        cap[Capture stream] --> wwd[Wake word]
    end
    subgraph turn[Per active turn]
        direction LR
        gen[Generation] --> seg[Segmenter] --> syn[Synthesis] --> pb[Playback]
    end
    cap -. "speech during playback" .-> barge{Barge-in?}
    barge -- yes --> cancel[[Cancel token]]
    cancel --> gen
    cancel --> syn
    cancel --> pb
```

**Barge-in** is the defining concurrency requirement and the reason capture never
stops. While the agent is speaking, the VAD keeps watching the mic. Sustained user
speech raises a cancel signal that propagates to generation, synthesis, and playback
together; the agent goes quiet mid-sentence and starts listening to the new utterance.
Doing this cleanly requires a shared cancellation token threaded through every stage of
an active turn — it is designed in from the start, not bolted on.

---

## 7. Routing policy

The orchestrator classifies each transcript into **local** or **cloud** before
dispatching. The goal: keep conversation instant and private by default, escalate only
when the extra capability is worth the latency and the network round-trip.

```mermaid
flowchart TD
    t[Transcript] --> q{Needs tools, code,<br/>files, web, or<br/>multi-step reasoning?}
    q -- no --> loc[Local LLM<br/>instant, offline, free]
    q -- yes --> cl[Claude Agent SDK<br/>capable, networked]
    loc --> unsure{Local model<br/>signals low<br/>confidence?}
    unsure -- yes --> cl
    unsure -- no --> done[Speak reply]
    cl --> done
```

Classification options, cheapest first:

1. **Keyword / intent rules** — fast, transparent, good enough for obvious cases
   ("what time is it" → local; "edit my config" → cloud).
2. **Small local classifier** — the local model itself, given a tight prompt, judges
   whether it can answer well. One cheap call.
3. **Confidence backstop** — if the local model hedges or declines, transparently
   re-route the same turn to the cloud.

The policy is config-driven so the local/cloud boundary can move without code changes
as the local model improves.

---

## 8. Latency budget

Target for a **local** turn, end-of-speech to first audio:

| Stage | Budget | Notes |
|---|---|---|
| Endpoint detection | ~150 ms | Trailing-silence window; tunable |
| STT | ~200 ms | Parakeet, many× realtime on this hardware |
| Routing decision | ~0–50 ms | Rules are free; classifier adds one cheap call |
| First token (local LLM) | ~300 ms | Ollama, warm model |
| First sentence → first audio (TTS) | ~150 ms | Kokoro at ~25× realtime |
| **Total to first sound** | **~<1 s** | Comparable to human turn-taking |

Cloud turns add network latency and Claude's own time-to-first-token, so they will feel
slower — which is the point of keeping them off the default path. The streaming spine
means the *rest* of a long answer costs nothing extra in perceived latency: the user is
already listening while it generates.

---

## 9. Model and memory summary

| Role | Model | Approx. size | Speed on target | License |
|---|---|---|---|---|
| Wake word | openWakeWord | tens of MB | realtime, CPU | Apache-2.0 |
| VAD | Silero VAD | ~2 MB | realtime, CPU | MIT |
| STT | Parakeet (MLX) | ~0.6–2 GB | many× realtime | CC-BY-4.0 |
| Local LLM | Qwen3-8B / Llama-3.1-8B | ~5 GB (quantized) | fast, warm | Apache-2.0 / Llama |
| TTS | Kokoro-82M (4-bit) | ~80 MB | ~25× realtime | Apache-2.0 |
| Cloud | Claude via Agent SDK | — | networked | commercial |

With the local LLM (~5 GB) plus STT and the small always-on models resident, the
pipeline fits comfortably in 24 GB with room for the OS and apps. The local LLM
dominates footprint; everything else is comparatively tiny.

---

## 10. Configuration

A single config file is the control surface. No behavioral change should require
editing code. Illustrative shape (not final):

```yaml
wake_word:
  phrase: "hey claude"
  sensitivity: 0.5

endpointing:
  trailing_silence_ms: 600

stt:
  engine: parakeet-mlx

llm:
  local:
    provider: ollama
    model: qwen3:8b
  routing:
    policy: classifier        # rules | classifier | always_local | always_cloud
    escalate_on_low_confidence: true

tts:
  engine: kokoro
  voice: af_heart             # af_heart | af_nicole | bf_emma

interaction:
  barge_in: true
```

Swapping the voice, the local model, or the routing policy is a one-line edit here.

---

## 11. Privacy and trust

- **Local by default.** Wake word, VAD, STT, and TTS are all on-device. A turn that
  stays local never touches the network.
- **Explicit escalation.** When a turn routes to the Claude Agent SDK, that is the only
  time audio-derived text leaves the machine. The agent should make this observable —
  e.g. a distinct earcon or a spoken cue — so the user always knows when the cloud is in
  the loop.
- **No always-on recording.** Audio before the wake word is processed only by the local
  wake-word detector and is never stored or transmitted.
- **Tool actions are gated by the SDK's own permissioning.** File edits, shell, and
  other side-effectful tools inherit the Claude Agent SDK's approval model rather than
  running unchecked.

---

## 12. Directory layout

Intended module structure. Each directory is one contract from §5.

```
voice-agent/
├── README.md
├── docs/
│   └── ARCHITECTURE.md          # this document
├── config/
│   └── agent.yaml               # the control surface (§10)
├── src/
│   └── voice_agent/
│       ├── audio/               # capture + playback, duplex streams (§5.1, 5.9)
│       ├── wake/                # wake-word detector (§5.2)
│       ├── vad/                 # endpointing + barge-in signal (§5.3)
│       ├── stt/                 # Parakeet wrapper behind STT contract (§5.4)
│       ├── brain/
│       │   ├── local.py         # Ollama backend
│       │   ├── cloud.py         # Claude Agent SDK backend
│       │   └── router.py        # routing policy (§7)
│       ├── tts/                 # Kokoro wrapper behind TTS contract (§5.8)
│       ├── segment/             # token → sentence segmenter (§5.7)
│       └── orchestrator.py      # turn lifecycle + cancellation (§5.5, §6)
└── tools/
    └── voice_audition/          # the A/B voice-sampling harness used to pick voices
```

---

## 13. Build phases

A suggested order that keeps a working artifact at every step.

1. **Talking loop.** Text in → routed brain → streaming Kokoro out. Prove the streaming
   spine and the local/cloud router with the keyboard, no microphone yet.
2. **Ears.** Add capture → Silero VAD → Parakeet STT. Now it's push-to-talk-by-silence:
   speak, it transcribes, answers aloud.
3. **Wake word.** Add openWakeWord as the always-on trigger. Hands-free activation.
4. **Barge-in.** Make playback and generation cancellable; wire the VAD's during-playback
   signal to the cancel token. This is the step that makes it feel like a conversation.
5. **Polish.** Routing tuning, earcons for cloud escalation, config surface, conversation
   summarization, device hot-swap handling.

---

## 14. Open questions

- **Wake phrase.** "Hey Claude" or a custom phrase? Custom phrases in openWakeWord need
  a short training step.
- **Local model choice.** Qwen3-8B vs Llama-3.1-8B vs something smaller for lower
  latency — worth a head-to-head once the loop exists.
- **Conversation memory.** How much history to keep, and when to summarize vs truncate.
- **Multiple voices at once?** The three chosen voices could map to modes (e.g. UK voice
  for read-backs, warm US for conversation) rather than a single global pick.
- **Cloud earcon vs spoken cue.** How the agent signals that a turn went to the cloud.
