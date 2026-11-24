---
name: hosted-media-generation
description: Use when generating media via a hosted provider API.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [media, image-generation, tts, video, music, api, provider]
    related_skills: [heartmula, audiocraft, tts-selection]
---

# Hosted media generation (cloud provider APIs)

The class: the user wants an image, speech, music or video generated and the work runs on a **paid provider API**
(MiniMax, Replicate, Fal, OpenAI images/audio, HF Inference) rather than on local hardware. Provider-specific
endpoints and payloads live in `references/`; the procedure and the cost traps are here.

## When to Use

- "Generate an image / voice-over / song / clip" and no local model is installed or the box has no usable GPU.
- The user hands over a provider API key and asks what it can do or to wire it in.
- Comparing a hosted option against a local pipeline (local pipelines have their own skills: `heartmula`,
  `audiocraft-audio-generation`, `tts-selection`, `comfyui`).

## Procedure

1. **Find the docs machine-readably before browsing.** Most AI vendors publish an index at
   `<host>/llms.txt` or `<host>/docs/llms.txt`; individual pages then exist as clean markdown by appending
   `.md` to the page URL. `curl -sL <page>.md` beats a JS-rendered docs site, and a generic page extractor
   may be blocked by the vendor even when `curl` is not. Save the index once and grep it for
   `image|audio|speech|video|music` instead of walking the site.
2. **Keep the key in the environment, never in the transcript.** Server-side secrets go to
   `$HERMES_HOME/.env` (Hermes re-reads it per turn, no restart needed for the gateway); a standalone copy for
   ad-hoc calls can live in a `600` file in `$HOME`. Build the bearer header once from the env var and reuse it;
   never print the key, and verify with a masked prefix plus a length check instead.
3. **Prove the key before wiring anything.** Two cheap levels: an auth-only call (model or voice listing) and
   then one tiny real generation. A provider error such as "model not available" still proves the key works;
   an auth rejection means it does not. For Hermes itself the equivalent proof is one real turn:
   `hermes -z 'Reply with exactly: ok' --provider <name> -m <model>`.
4. **Call the endpoint with an explicit payload file.** Write the JSON body to a file and pass it by reference:
   quoting long prompts and nested objects inline is where these calls fail. Keep the client timeout above the
   provider's documented server-side wait.
5. **Fetch the artifact and check what it really is.** Generators return a URL (sometimes hex/base64 in the
   body). Download it, run `file`, and fix the extension — providers routinely hand back a JPEG under a
   `.png`/`.jpeg` name. Then attach the absolute path to the answer.
6. **Report cost evidence, not adjectives.** Say what was spent in the provider's own units (tokens,
   characters, seconds of audio) taken from the response body. Balance and pricing are the user's to check.

## Cost and idempotency traps

- **Generation endpoints are often non-idempotent with a long server-side timeout.** Once the request is
  accepted the provider finishes and bills even if your client gave up; a retry generates and bills a second
  time. Set a client timeout at or above the documented server wait and disable SDK auto-retries
  (`max_retries=0`) for these calls.
- **Lists lie, endpoints don't.** A model id can appear in the model listing and still be retired on the chat or
  generation path ("no longer available"). Probe the endpoint you will actually use.
- **Prompts may be rewritten server-side.** Many image models enhance the prompt and return the enhanced
  version; read that field rather than assuming your text was used verbatim, and know the switch that
  disables enhancement (it usually forces you to specify size/aspect explicitly).
- **Deprecations are announced in the docs, not in the API.** Music/audio endpoints in particular are
  commonly retired for new accounts; check the page banner before promising a capability, and point at the
  provider's open-weight alternative when the hosted one is being shut down.

## Voice choice for this user

Russian speech defaults to **local, fast CPU TTS** (piper, `ru_RU-dmitri-medium`): free, offline, no quota.
Reach for a hosted TTS when the user asks for quality/emotion/voice variety, when cloning is involved, or
when the local engine is unavailable — and say which one you used. Several providers ship native Russian
voices; list them from the provider's voice endpoint instead of guessing ids (see `references/minimax.md`).

## References

- `references/minimax.md` — MiniMax: verified endpoints for image, TTS, music and video, model ids, parameter
  limits, Russian voice ids, and the live-tested payloads.
