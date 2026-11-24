# MiniMax (platform.minimax.io)

Verified against the live API: base `https://api.minimax.io`, auth is a bearer header whose token is
`MINIMAX_API_KEY` (put the key in `$HERMES_HOME/.env`, build the header from the env var once per shell and
pass it by reference — never inline the key in a command you print).

Docs index: `https://platform.minimax.io/docs/llms.txt`; every page also resolves as markdown by appending
`.md`, e.g. `.../docs/api-reference/speech-t2a-http.md`.

Pay-as-you-go keys come from *API Keys*; **M Plan** subscription keys are a separate credential and are not
interchangeable.

## Discovery / auth check

- Language models: `GET /v1/models`
- System voices: `POST /v1/get_voice` with body `{"voice_type":"system"}` → 332 voices under `system_voice`
  (also returns `voice_cloning` and `voice_generation` capability blocks and `base_resp`).

`/v1/models` also lists ids that are already retired on the chat path (an older `MiniMax-M2` answers
`404 ... no longer available`), so confirm the id against the endpoint you will actually call.

## Language models

`MiniMax-M3.1-Flash`, `MiniMax-M3` — 1M context, OpenAI- and Anthropic-compatible SDKs. `MiniMax-M3.1-Flash`
is the cheap smoke-test target for `hermes -z --provider minimax -m <model>`.

## Images — `POST /v1/images/generations`

Body:

```json
{"model": "MiniMax-H3-Image-Highspeed", "prompt": "...", "n": 1, "size": "1024x1024"}
```

- Models: `MiniMax-H3-Image`, `MiniMax-H3-Image-Highspeed` (same parameters). `n` 1–10; prompt up to 32000 chars.
- `size`: either `WIDTHxHEIGHT` (area 655,360–20,000,000 px, aspect ratio within 1:3…3:1, never scaled) or
  `auto`/omitted plus `aspect_ratio` and `area` (default `4K`). With `disable_prompt_enhanced: true` you must
  give a size or an explicit aspect ratio.
- Server waits up to **600 s** and the endpoint is **not idempotent** — a client timeout still bills.
  Disable SDK retries (`max_retries=0`).
- Response: `data[].url`, `data[].size`, `data[].revised_prompt`, `usage.*_tokens`. `stream: true` returns SSE
  (`image_generation.completed` / `partial_succeeded` / `partial_failed` events).
- Editing accepts 1–16 reference images (`image-generation-h3-edits`); prompt enhancement alone is exposed as
  `h3-image-context-ir`.
- Measured: 1024×1024, one image, ~8.6 s, 7962 tokens (3866 in / 4096 out). The CDN object was **JPEG** —
  always `file` the download before attaching it.

## Speech (TTS) — `POST /v1/t2a_v2`

Body:

```json
{"model": "speech-2.8-turbo", "text": "...", "language_boost": "Russian", "output_format": "hex",
 "voice_setting": {"voice_id": "Russian_ReliableMan", "speed": 1, "vol": 1, "pitch": 0},
 "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1}}
```

- Models: `speech-2.8-hd|turbo` (also 2.6 / 02 / 01 series). Text < 10,000 chars; above 3,000 use streaming.
- `output_format`: `hex` returns audio in `data.audio`, `url` returns a link — hex decodes straight to a file.
- Pause control `<#x#>` (0.01–99.99 s); interjection tags `(sighs)`, `(laughs)` … only on 2.8 models.
- Response: `base_resp.status_code == 0` on success; `extra_info` carries `audio_length` (ms), `audio_size`,
  `usage_characters` — quote those as the cost/proof line.
- `audio_setting` bitrate is constrained by `sample_rate`: `32000/128000` works, `44100/192000` is rejected with
  `status_code 2013 invalid params: audio_setting bitrate`. When the clip must fit a fixed video length, tune
  `voice_setting.speed` (1.12 turned a 17.1 s read into 13.7 s) and shorten the `<#...#>` pauses rather than
  cutting the audio afterwards.
- Latin abbreviations come out right in Russian: `DNS` is voiced "дэ-эн-эс" (verified by transcribing the mp3 with
  local faster-whisper). Transcribe the result when pronunciation matters — it is the only cheap check.
- Other speech endpoints: WebSocket streaming, bidirectional streaming (pipe LLM output into speech), async
  long-form TTS (up to 1M chars per task), ASR with diarization/subtitles, voice cloning
  (`uploadcloneaudio` → `clone`; an unused cloned voice is deleted after 7 days), voice design.
- Russian system voices (8 of 332): `Russian_ReliableMan`, `Russian_AmbitiousWoman`, `Russian_BrightHeroine`,
  `Russian_AttractiveGuy`, `Russian_HandsomeChildhoodFriend`, `Russian_CrazyQueen`, `Russian_PessimisticGirl`,
  `Russian_Bad-temperedBoy`. Measured: 88-character Russian sentence → 6.7 s mp3 in ~3 s wall time.

## Music — `POST /v1/music_generation`

`model` `music-3.0` | `music-2.6`, plus `prompt`, `lyrics`, `audio_setting` (`mp3`/`wav`), output `url`/`hex`.

> Doc banner: from 20.08.2026 the paid Music/Lyrics APIs are closed to **new** users and the free music APIs
> (`music-3.0-free`, `music-2.6-free`, `music-cover-free`) are discontinued; existing paying users keep
> access. Alternatives: open weights `MiniMaxAI/MiniMax-Music3` on Hugging Face, or the local `heartmula` skill.

## Video — `POST /v2/video_generation` (v2 create task)

`MiniMax-H3`, `-Highspeed`, `-Lite`, `-Max`, `-Max-Turbo`, `-MG`, `-NC` (legacy Hailuo 2.3 / 02). Required:
`model`, `content`, `resolution`, `duration`. 480P/768P/2K (H3 only for 2K), `duration` 4–15 s (5–15 for `-Max`),
`ratio` (`16:9`, `9:16`, `1:1`, `adaptive`…), `generate_audio` (bool, **default true**).

Content array: one required `text` item plus optional inputs, each with a `role`:

```json
[{"type":"text","text":"..."},
 {"type":"image_url","image_url":{"url":"https://..."},"role":"first_frame"}]
```

Image input accepts a public URL — so chain image generation straight into video by feeding the CDN url returned
by `/v1/images/*` (no re-upload needed). `last_frame`, `reference_video`, `reference_audio` roles exist too;
`reference_audio` is how you steer a character's voice timbre when you want the model to speak.

Task flow: create → `GET /v2/query/video_generation/{task_id}` → `task.status` (`running` → `succeeded`) →
`task.content.url`. Measured: 15 s at 768P, 1344×768, 24 fps, took **~4.8 minutes** and billed
`output_seconds: 15`, `total_tokens: 501255`.

The output mp4 carries an **aac stereo track even when the prompt asks for no dialogue** — with `"music and sound
effects only, no dialogue"` the track came back as pure score (whisper transcribed nothing but the word "Music").
That makes the standard recipe: generate picture+score with the model, synthesise the voice separately with
`t2a_v2`, then mux and duck the bed:

```bash
ffmpeg -y -i video.mp4 -i vo.mp3 -filter_complex \
 "[0:a]volume=0.42,afade=t=out:st=13.9:d=1.2[bed]; \
  [1:a]adelay=500:all=1,aformat=channel_layouts=stereo,volume=1.9,acompressor=threshold=-16dB:ratio=2.5[vox]; \
  [bed][vox]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.97[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart out.mp4
```

## Character from a photo (image → video)

`/v1/images/edits` takes `images: [{"image_url": ...}]` (1–16 refs; public URL, `mm_file://{file_id}`, or a
`data:image/jpeg;base64,...` URI — a ~250 KB crop is ~340 KB of base64, well under the 64 MiB body cap). Crop the
photo first when it arrives as a chat screenshot: the phone UI bars burn tokens and confuse the edit.
A prompt that names the identity features explicitly ("bald crown with short grey hair at the sides, rimless
rectangular glasses, light stubble") keeps the likeness; the returned image is then the `first_frame` for video.
Always inspect the still and a 4-frame contact sheet (`select='eq(n\,24)+…',tile=2x2`) before delivering — the
model drifts the face as soon as the character turns away.

## Pitfalls specific to this provider

- The docs are plain HTML+markdown; a generic page extractor can be refused while `curl` works.
- `model` ids churn between H3 / Hailuo generations — read the current `models-intro` page instead of reusing
  an id from an older session.
- Image `size` is never clamped: an out-of-range area or aspect ratio is a 400, not a silent resize.
