# ple-eng-harness

An agent harness for [Physical-Engineering's Last Exam](https://www.kaggle.com/competitions/physical-engineerings-last-exam).
It is built on the PLE `custom-openai` reference harness (Apache-2.0), which handles streaming, retries, MCP tools and context compaction. On top of that it adds an engineering layer in `harness.py`:

| Feature | Setting | What it does |
|---|---|---|
| Plan first | `PLAN_FIRST=1` | Before starting, the agent writes a requirements checklist to `/tmp/ple_plan.md` in the task container. The checklist covers deliverables (path and format), the quantities asked for, governing codes, hard constraints and the objective, and inputs with the file each came from. It is kept on disk, so it survives context compaction. |
| Domain discipline | system prompt | Read every project file before designing. Compute every number with code and carry units through. Cite code clauses by edition and section. Check results against a hand estimate. Treat hard constraints as fatal. Optimise the objective rather than stopping at the first design that passes. |
| Checking-engineer pass | `VERIFY_ROUNDS=1` | The first time the agent says it is done, it is sent back as an independent checker. It reopens every deliverable, re-runs the key calculations and checks consistency. This only happens if at least `max(VERIFY_MIN_SEC, VERIFY_MIN_SHARE × task time)` remains. |
| Compute budget | `TASK_TIME_CAP_MIN=200` | Stops a task after this many minutes. Sweeping it gives the score-vs-budget curve. |

Ablations: set `VERIFY_ROUNDS=0` and/or `PLAN_FIRST=0` under `env:` in `submission.yaml`.

## Files

- `serve.py`: transport, the agent loop, tools, compaction (adapted from `custom-openai`)
- `harness.py`: prompts and the plan/verify policy
- `taskbridge.py`: PLE serve protocol (unchanged from the kit)
- `submission.yaml`: model and build/serve commands
- `artifacts/`: dev-set outputs from `uv run python eval/run.py` (to be generated)

## Free dev runs on GitHub Actions

GitHub runners are free for public repositories. `.github/workflows/` runs the official kit on them, with the model and judge served by the free AI Studio Gemini API through a small proxy (`pace_proxy.py` on the `ci-tools` branch, kept out of the harness so CI fixes do not change the harness version) that paces requests to the free quota (free tier: Gemini 3.1 Flash-Lite, 15 requests per minute per project; 3.8 Flash allows only 20 requests per day) and waits out rate limits. The proxy serves the `google-cloud/<id>` name in `submission.yaml`, as `docs/models.md` allows for local runs. In Stage 2 the evaluator's proxy serves the real model.

1. Add the repository secrets `GEMINI_API_KEY` (from aistudio.google.com/apikey) and `HF_TOKEN` (a Hugging Face read token, after accepting the dataset terms).
2. Actions → **kit-check** → Run workflow.
3. Actions → **dev-run** → Run workflow (`tasks: all`). Each dev task runs in its own job. The final job exports the artifacts with `kit artifacts --from` and commits `artifacts/`.

Local dev judge: the same AI Studio Gemini model, through the same proxy (organizers re-score with the official judge).

## Run with Docker locally

From a clone of `google-research/ple`:

```bash
uv run python -m kit check ../ple-harness
uv run python eval/run.py ../ple-harness
uv run python -m kit artifacts ../ple-harness
```

License: Apache-2.0.
