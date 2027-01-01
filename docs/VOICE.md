# Voice: getting a real, high-quality, on-device voice

GitSovereign uses [Piper](https://github.com/OHF-Voice/piper1-gpl), an
open-source neural TTS engine — meaningfully more natural than classic
formant/robotic system voices, and it runs entirely on-device via
`onnxruntime-web`. No API key, no per-character billing, no cloud call.

## 1. Vendor onnxruntime-web (once)
Download the official ONNX Runtime Web build and place it at
`frontend/voice/vendor/ort.min.js`. Vendoring it (rather than pulling
from a CDN at runtime) is what keeps the "no third-party fetch at
runtime" guarantee true, not just documented.

## 2. Pick a voice and download the model
Piper publishes voice models (`.onnx` + `.onnx.json`) across many
Languages and quality tiers (x-low/low/medium/high). Pick one, download
both files, and place them at:
```
frontend/voice/models/<voice-name>.onnx
frontend/voice/models/<voice-name>.onnx.json
```
Higher quality tiers sound noticeably more natural at the cost of a
larger model file and slightly higher inference latency — that trade-off
is yours to make per device.

## 3. Vendor a phonemizer
Piper models expect phoneme sequences, not raw text. The reference
phonemizer is `espeak-ng`. Build or download an `espeak-ng` WASM port and
wire it to expose `window.__espeakPhonemize(text, voiceCode)` — see the
hook already expected in `frontend/voice/piper-engine.js`.

## 4. Update the engine config
In `frontend/voice/piper-engine.js`, set `modelPath` to your chosen
voice's `.onnx` path (or pass it into `new PiperEngine({ modelPath })`
from `dashboard.js`).

## Why speech-to-text isn't wired to a default
Browser-native `SpeechRecognition` in Chromium sends audio to Google's
servers for transcription in most builds — that's excluded here on
principle, not oversight. If you want voice input, vendor a local model
(a WASM build of Coqui or the Piper iOS app both work fully offline) and
wire it into the `mic-toggle` handler in `piper-engine.js`. Until you do,
the mic button tells you plainly that it isn't configured — it will never
silently fall back to a cloud recognizer.
