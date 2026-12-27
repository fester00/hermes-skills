---
name: local-generative-models
description: Use when running generative models on a local GPU.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [local, gpu, vram, video, avatar, comfyui, wan, ltx, lipsync]
    related_skills: [ai-image-generation, deploy-and-rollback]
---

# Generative models on the user's own hardware

Answers two questions with the same walk: "what can my card actually run" and "is local worth it instead of the API". Both are decided by three numbers — VRAM, system RAM, disk — and by wall clock, not by benchmark rankings.

## When to Use

- "What models can I run locally?", "потянет ли моя карта видео / аватар", or any brief that names a GPU and asks for a model list.
- The user is weighing local against a hosted API for video, avatars or image generation, and wants an opinion with numbers.
- Someone is about to buy or swap a GPU for generative work and needs the VRAM threshold that actually matters.
- Setting up (or debugging) a local pipeline — ComfyUI, WanGP, quantised weights, lip-sync tooling.

Not for choosing among hosted models or prompting one — that is `ai-image-generation` and the provider references.

## Procedure

1. **Verify the hardware before advising.** Never accept the card named in the request as fact; the box in front of you may hold something else entirely, and the machine with the matching RAM is the one that catches people out.

   ```bash
   lspci | grep -i vga                       # what is physically installed
   nvidia-smi --query-gpu=name,memory.total --format=csv   # VRAM, if the driver is up
   free -g; nproc; df -h /path/to/models
   ```

   If the installed card is not the one described, say so plainly and answer **for the described card as a separate build**, flagging what the current machine can and cannot do. Also check whether the driver is actually loaded (`ls /dev/nvidia*`, `lsmod | grep nvidia`) — an installed card with a dead driver runs nothing, and that is a setup item to name, not a reason to refuse the question.

2. **Treat VRAM / system RAM / disk as one budget.** VRAM decides what fits at full speed; system RAM decides how much of the weights can be offloaded and therefore how slow it gets; disk decides the switch cost, because each video model weighs tens of GB and loading from a slow drive adds minutes to every change. On a small card the system-RAM figure is frequently the binding constraint, not the VRAM one.

3. **Quote two numbers per model, never one.** Vendor-published VRAM floors assume the vendor's own offload flags; community quantised builds (GGUF / int8, via ComfyUI-GGUF or WanGP-style memory profiles that stream weights from RAM) run at roughly half the footprint at several times the wall clock. Give the fitted figure *and* the realistic time, or the user will believe the floor is the speed.

   | VRAM | What is realistic |
   |---|---|
   | 6–8 GB | light image-to-video tiers only, 480–768p, 5–10 s clips, quantised, minutes per clip |
   | 12–16 GB | the practical entry point: mid-size video models and audio-driven talking heads |
   | 24 GB | the larger open video models at their published settings |
   | 32 GB+ | full-precision large video models, or quantised with the text encoder resident |

4. **Check the weights exist before promising a local run.** Several of the newest and best models are API-only with no published weights; confirm on the model org's Hugging Face page or its ComfyUI node status, and say "API only" rather than suggesting a quantised download that does not exist.

5. **Split avatar work by task, not by product name.** Audio-driven lip-sync on existing footage (MuseTalk / LatentSync class — the low-VRAM tier of a model is a different checkpoint from its high-quality tier), photo-plus-driving-motion expression transfer (LivePortrait class, light, not audio-driven on its own), and video-model-backed talking heads (Wan-S2V / InfiniteTalk class, heavier). Read the licence before recommending: some popular weights are non-commercial, which kills them for brand work.

6. **Price the alternative in the same breath.** Cloud video runs roughly $0.02–0.90 per second depending on model and resolution. Local is free per clip and costs GPU minutes plus a setup evening, so the recommendation flips on volume, on privacy of the material, and on whether the hosted API refuses the content — name which of those applies instead of declaring a winner.

7. **Before offering to build the pipeline, state what is missing.** ComfyUI present? ffmpeg present? working driver? Those three answers decide whether "I can set it up" is honest.

## Pitfalls

- **Never plan a build around a card the machine does not have.** The request says "assume a 3070"; `lspci` says a 1 GB card from 2009 that supports no modern CUDA. Both facts are the answer: what the described build would do, and what this box can do today.
- **Vendor VRAM floors are marketing-shaped.** They are measured with model offloading and dtype conversion already on, and the same model card elsewhere states a much higher figure for a speed run. Quote the conditions with the number.
- **"Fits" is a promise about starting, not about speed.** A model that launches on 8 GB can take 5–20 minutes for a five-second clip, and a larger card mostly buys time back rather than unlocking quality.
- **An out-of-memory on a bigger card is usually the launcher, not the model.** ComfyUI loads weights until the card is full and leaves nothing for activations; a reserve/offload flag fixes runs that succeeded on a smaller card.
- **A quantised file size is not the run's peak memory** — the text encoder, VAE and per-frame working memory sit on top of the weights.
- **These numbers rot within months.** Families, floors and prices change every release cycle; re-verify against the model card and the vendor pricing page before quoting, and give the user the date you checked.

## Related

- `ai-image-generation` — hosted image generation (when the answer is "don't run it locally at all").
