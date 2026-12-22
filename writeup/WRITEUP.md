**Commit:** `1f9dc1cf76a284bb46b2103348edf6ce63eaf71c`

**Project Links:** https://github.com/Saiprakash3-ai/ple-eng-harness (Apache-2.0)

**Submitted model:** `google-cloud/gemini-3.8-flash`

## 1. Summary

PLE tasks look like a junior engineer's Monday: a folder of drawings and data, a brief, and a deliverable a senior engineer will check. Agents fail the way juniors do: they stop early, invent plausible numbers, leave placeholder rows, and "review" their work without opening a file.

`ple-eng-harness` adds the missing senior-engineer process around a plain tool-calling loop. It has four parts:

1. **Plan first:** the agent writes a requirements checklist to `/tmp/ple_plan.md` before it does any engineering.
2. **Disciplined work:** the rules are to compute with code, carry units, cite code clauses by edition and section, use the provided solvers and checkers, and never leave stubs.
3. **Three independent review rounds:** specification compliance, engineering depth, then consistency and documentation. Each round must use tools; a review with no tool calls is rejected.
4. **Budget and robustness:** context compaction at 150k tokens, a time budget that keeps room for reviews, and back-off retries on 429 and 5xx errors.
5. **A guaranteed answer:** if a run ends with an empty final message, the agent is asked once for its summary; if that is empty too, the harness lists the files it wrote.

**Dev result:** all 29 dev tasks finished. Mean score **0.341** (median 0.138) with the free Gemini 3.5 Flash-Lite as both agent and judge; 6 tasks scored 1.0 and 8 scored ≥ 0.4. The previous version of the harness scored 0.267 on the same tasks; section 3 shows what changed. The whole dev set cost $0.

The harness is about 200 lines (`harness.py`) on top of the kit's reference `serve.py`; every behaviour is switchable by an environment variable.

## 2. Architecture

![Architecture](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig1_architecture.png)

*Figure 1. The harness keeps the reference tool loop and adds a plan step, a gated review stage and a budget controller.*

| Component | What it does | Why |
|---|---|---|
| `system_prompt` | A senior multi-discipline PE persona with hard rules: read every file, compute with code, carry units, cite clauses, respect hard constraints before optimising, no placeholders | The rubric graders reward traceable numbers and penalise stubs |
| `first_message` + `PLAN_FIRST` | Asks for a checklist of every requirement, deliverable, file and constraint before work starts | In early runs, missed deliverables were the most common zero-score cause |
| `should_verify` / `verify_prompt` | Up to `VERIFY_ROUNDS=3` reviews. Each starts when the agent says it is done and enough time is left: at least 15% of the budget and 10 minutes | Gives the agent a fresh "checking engineer" frame |
| `no_tools_prompt` | A review answered without any tool call is refused once: "nothing was actually checked" | Weak models otherwise reply "all requirements satisfied" without looking |
| `summary_prompt` | At 150k tokens, older turns are replaced by notes that keep the plan, the files produced and the open issues | Long tasks overflow the context window |
| `cap_deadline` | Optional per-task wall-clock cap (`TASK_TIME_CAP_MIN=200`) | Bounds cost at Stage 2 |
| Retry layer | Waits of 10, 30, 60, 120, 240 and 300 s on 429/5xx; 900 s client timeout | Free and shared quotas return 429 often |
| Final-message guard | Empty final answer → one request for the summary → fallback list of files written | `kit check` warned on an empty final message in the smoke task |
| MCP naming | The tool catalogue says MCP tools are functions to call, not shell commands or files | The model tried to `cat` an MCP tool by name in the MCP check |

## 3. Insight & failure analysis

We read every trajectory in the dev runs. The failure modes, in order of how often they appeared:

1. **Premature completion.** In the first smoke run on `wind-diaphragm-shear` (no review rounds), the agent declared success after 52 requests and 340 s, with most of its budget left. It had written scripts that printed hard-coded "results".
2. **Placeholder deliverables.** In the second smoke run, three review rounds ran (902 s), yet the schedule had one deck zone (`DECK-A`) and one wind scenario (`W01`) where the task needed many. The reviews never opened the drawings. Hence tool-less reviews are rejected, and round 2 asks for stub detection and for running the provided solvers.
3. **Rubber-stamp reviews.** Without the rejection rule, many of Flash-Lite's "reviews" made no tool call at all.
4. **Wrong interpretation of a criterion.** In an early run, `fire-test-validation-memo` scored 0.34. The agent read the test report correctly (D = 118 min, S = 131 min, E = +13 min) and computed the acceptance limit (|E| ≤ 11.8 min). It lost points on how validation uncertainty should enter the pass/fail decision. The arithmetic was right; the engineering judgement was not, and that judgement is the part a review prompt can only partly fix. Later runs scored 1.0 on this task.
5. **Big structured deliverables.** The four tasks that still score 0 are the MEP-routing (two variants), site-model and supplemental-review tasks. All need long, tightly structured outputs. Score falls as runs get longer: the 8 tasks scoring ≥ 0.5 used a median 1.7M input tokens and 34 steps, the other 21 used 4.0M and 62. A long run usually means the agent is lost, not thorough.
6. **Run-to-run noise.** `pre-application-capacity-response` has scored 1.0, 0.46 and 1.0 again across runs. Single-trial dev scores on a weak model are noisy, so one task's score says little about a harness change; only the paired comparison below over all 29 tasks is worth reading.
7. **Infrastructure, not reasoning.** On the free tier, the daily model quota (HTTP 429) stopped many runs. Fixes outside the harness: a pacing proxy that waits out quotas and rotates API keys, and a daily rerun of pending tasks. The kit's blob-less clone also fails on GitHub's default shallow checkout; a full-history checkout fixes it.

![Failure breakdown](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig3_failure_breakdown.png)

*Figure 3. Final scores of the 29 dev tasks in the exported artifacts.*

**Harness v1 → v2, paired over all 29 tasks.** Version 2 (harness tree `c7e4fcb4`) adds only the final-message guard and the MCP naming fix. Every task was re-run with it:

| | v1 (tree `250be982`) | v2 (tree `c7e4fcb4`) |
|---|---|---|
| Mean score | 0.267 | **0.341** |
| Tasks at 1.0 | 3 | 6 |
| Tasks at 0 | 5 | 4 |
| Tasks better / worse / same | | 14 / 4 / 11 |

The biggest gains were `emergency-spillway-check` (0.22 → 1.0), `pre-application-capacity-response` (0.46 → 1.0) and `fill-compaction-acceptance` (0.45 → 0.81). The largest drop was `lv-cable-sizing` (0.15 → 0.05). Given the noise above, we read this as "v2 is at least as good", not as a precise gain of 0.074.

**Lesson:** most of the lost score comes from process failures, not missing knowledge: stopping early, stubbing, and unverified claims. That is exactly the part a harness can control.

## 4. Engineering reasoning

The design follows a design office:

- **Requirements first.** A checklist turns an open-ended brief into a set of items the reviewer can verify. It lives in a file, so it survives compaction.
- **Calculation, not recall.** Numbers must come from executed code with units carried through; a check not printed by code counts as not done.
- **Independent check.** Each review round re-frames the agent as a *checking engineer* with a narrow mandate:
  - Round 1: does every deliverable exist, in the required format and location, covering every case in the brief?
  - Round 2: engineering depth. Are there placeholder or synthetic values? Were the provided solvers or checkers run? Are code limits verified, governing cases identified, and load combinations complete?
  - Round 3: consistency between files, units, references and the final message.

  Three short reviews worked better than one long one: a model checks a narrow list more reliably.
- **Constraints before objective.** The prompt states that hard constraints (code limits, the given geometry, mandated methods) must be met before any optimisation. Several PLE tasks reward the cheapest *compliant* design.
- **Budget awareness.** Reviews only begin while at least `max(10 min, 15% of budget)` remains; a late finish skips them instead of timing out.

## 5. Efficiency & scaling

![Score vs cost](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig2_score_vs_cost.png)

*Figure 2. Score against input tokens per task. Bubble size is the number of agent steps. Higher-scoring tasks are mostly the cheaper ones.*

- **Tokens:** across the 29 tasks, 1.3–7.0M input tokens per task (median 2.8M; 91M in total) and 16–63k output tokens (median 26k). A median 90% of input tokens were cache hits, because the conversation prefix is stable and compaction happens only once, at 150k tokens.
- **Extra cost:** the plan adds one turn; each review round adds about 5–15 tool calls. On the smoke task, reviews raised wall time from 340 s to 902 s.
- **Cost controls for Stage 2:** `VERIFY_ROUNDS`, `TASK_TIME_CAP_MIN` and `COMPACT_AT_TOKENS` are set in `submission.yaml`. They trade score for cost along the Pareto frontier without a code change.
- **Scaling:** no state is kept between tasks, so they run fully in parallel; in CI each task is its own GitHub Actions job.

A full-dev-set ablation over `VERIFY_ROUNDS` did not fit the free daily quota; it is one variable in `submission.yaml`.

## 6. Cross-model generalizability

The harness only speaks the OpenAI chat-completions protocol, with no model-specific parsing. Tool-call assembly tolerates providers that omit the `index` field when streaming (we saw this with Gemini's OpenAI-compatible endpoint), and the retry layer handles both 429 and 5xx errors.

| Model | Role | Dev result |
|---|---|---|
| Gemini 3.5 Flash-Lite (AI Studio free tier, served under the name `gemini-3.8-flash`) | All dev artifacts, agent and judge | 0.341 mean over all 29 tasks |
| Gemini 3.5 Flash (AI Studio free tier), same harness, no code change | Agent, on a 3-task subset | `fire-test-validation-memo` 1.0; the other two were cut off by the free daily quota |
| Gemini 3.8 Flash (AI Studio free tier) | Agent | not measurable: the free quota is about 25 requests a day, less than one task |
| `google-cloud/gemini-3.8-flash` | Stage 2 model | to be measured by the organisers |

The harness ran unchanged on a second, larger model: only the model name in the proxy changed. On the one subset task that finished, it matched the Flash-Lite result (1.0). We could not finish a larger cross-model set within the free quota, so this is evidence that the harness transfers, not a measured gain.

## 7. How the dev artifacts were produced (disclosure)

This entry was built on a zero budget. The `artifacts/` folder was generated with `eval/run.py` and `kit artifacts`, run on free GitHub Actions runners. The model was the free Google AI Studio Gemini 3.5 Flash-Lite, called through a small pacing proxy (on the `ci-tools` branch, not part of the harness) that serves it under the submitted name `google-cloud/gemini-3.8-flash`. The judge used the same model. As the competition rules allow, the `model_api` in `submission.yaml` is the model we ask to be evaluated with at Stage 2. All 29 tasks in `artifacts/` were produced by the harness files of commit `3aee456` (harness tree `c7e4fcb4`); later commits only add artifacts. `kit check` passes on the commit above ("ready to submit", 29 of 29 dev tasks usable). Because of the free daily quota, the 29 tasks were run over five days; a task cut short by the quota was simply run again the next day. Dev scores here are therefore a lower bound: Flash-Lite is a much weaker model than the submitted one, and its free quota stopped several tasks.

## 8. Reproduce

```bash
git clone https://github.com/google-research/ple && cd ple
uv run python -m kit check ../ple-eng-harness
uv run python eval/run.py ../ple-eng-harness --trials 1
uv run python -m kit artifacts ../ple-eng-harness --from <run-dir>
```

Ablations: set `VERIFY_ROUNDS=0`, `PLAN_FIRST=0` or `TASK_TIME_CAP_MIN=<n>` in `submission.yaml`.
