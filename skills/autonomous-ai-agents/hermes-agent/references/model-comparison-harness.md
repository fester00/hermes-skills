# Comparing two models on one task

Two questions land here: "is model X available, and how do I reach it?" and "which of these two models is better for my work?". Both are answerable in one session with the same harness, and both hinge on measuring the run instead of trusting a self-report.

## 1. Establish availability from the provider, not from the config

A model id missing from every configured `models` list is a **configuration gap, not an absence**. Two probes, cheapest first, separate the two answers you might have to give:

- The local registries: `ollama list` for cloud models the CLI knows, and the `providers` block of `config.yaml` for what Hermes is set up with (or `hermes model --refresh` to re-read every provider live).
- The vendor's own model catalogue — authoritative. A plain GET against it answers "does this model exist" independently of how this box is configured; for MiniMax that endpoint is `https://api.minimax.io/v1/models`.

When the vendor lists a model the local lists omit, the usual cause is configuration, and a built-in provider profile often still runs it after one short round trip: `hermes chat --oneshot -q "ping" -m <Model-ID> --provider <profile> -Q`. Confirm that round trip before spending a task on it, and never answer "this model is not available" from the config alone.

## 2. The harness: identical brief, isolated directory, one background job per model

Write the brief to a single file and pass it to both runs unchanged — `--query-file` also survives quotes, `<tags>` and metre signs that a shell would mangle:

```bash
cd <workdir>/<slug> && hermes chat --oneshot --query-file ../task.txt \
  -m "<Model-ID>" --provider <profile> --max-turns 40 --run-budget 600 -Q > run.log 2>&1
```

- Launch each model with `terminal(background=True, notify=True)` in its **own** directory; the two agents must not share output paths.
- Same default toolsets, same instructions, and do not pre-create any artefact the model is supposed to produce.
- Give a finite `--run-budget` (a slow model must not hold the session open) and a `--max-turns` cap; a model that hits the cap can still deliver, so read the log before calling it a failure.

## 3. Measure from the agent log, not from the redirected stdout

`-Q` output can stay buffered for the whole run (a 0-byte `run.log` while the agent is visibly working), so progress comes from the per-session lines in the agent log under `~/.hermes/logs/`, filtered by session id:

```
agent.conversation_loop: API call #3: model=X provider=Y in=... out=... total=... latency=Ns
```

Summarise per session: number of calls, the latency distribution (lowest, average, highest), and the usage figures that log line already carries. Take wall clock from the wrapper (`echo "exit=$? elapsed=$(( $(date +%s) - start ))s" >> run.log`) — that is the number the user cares about.

## 4. Report the shape of the work, not just the winner

- Equally complete models differ in *pattern*: a step-wise model burns dozens of short calls (and can hit `--max-turns`), while a one-shot architect returns the whole deliverable in a single very long completion. Report calls, slowest single call and wall clock.
- The slow single call is the production risk (it will time out behind a gateway); the many-call pattern is the cost risk. Name both.
- Verify the artefacts yourself — open the file, render it, inspect the image, count the objects the brief required. A child's "done, verified in a browser" is a claim.
- **Deliver each model's artefacts the moment that run ends**, do not hold both back for the final comparison — this user asks for the finished half in the middle of the wait, and an early file plus a two-line summary reads as progress while the second model is still generating.
- Finish with which model you would pick for which use case, and the honest gaps on both sides.

## Pitfalls

- **A budget wrap-up notice is data about the model, not a failure.** A one-call model can spend its entire budget inside a single completion and still finish cleanly.
- **Never compare models across different briefs, toolsets or directories** — harness differences mask the model difference and the comparison becomes an opinion.
- **Probe the endpoint first.** One short `-q` round trip proves routing and model id; skipping it means a 20-minute run dying on a setup error you could have seen in five seconds.
- **Non-zero exit with a complete deliverable is normal** when the run ended on `--max-turns`; check the produced files and the report text before reporting a failure.
