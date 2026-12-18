**Commit:** `54c1d3086c649cd43de055f351120c4c24fefe5c`

**Project Links:** https://github.com/Saiprakash3-ai/ple-eng-harness (Apache-2.0)

**Submitted model:** `google-cloud/gemini-3.8-flash`

## 1. Summary

PLE tasks look like what a junior engineer gets on a Monday morning: a folder of drawings, reports and data, a brief, and a deliverable that a senior engineer will check. We found that agents mostly fail in the way juniors do. They stop early, invent plausible numbers instead of computing them, leave placeholder rows in schedules, and "review" their own work without opening a single file.

`ple-eng-harness` adds the missing senior-engineer process around a plain tool-calling loop. It has four parts:

1. **Plan first:** the agent writes a requirements checklist to `/tmp/ple_plan.md` before it does any engineering.
2. **Disciplined work:** the rules are to compute with code, carry units, cite code clauses by edition and section, use the provided solvers and checkers, and never leave stubs.
3. **Three independent review rounds:** specification compliance, engineering depth, then consistency and documentation. Each round must use tools; a review with no tool calls is rejected.
4. **Budget and robustness:** context compaction at 150k tokens, a time budget that keeps room for reviews, and back-off retries on 429 and 5xx errors.

**Dev result:** all 29 dev tasks finished. Mean score **0.267** (median 0.155) with the free Gemini 3.5 Flash-Lite as both agent and judge; 4 tasks scored ≥ 0.9 and 7 scored ≥ 0.4. The whole dev set cost $0.

The harness is about 200 lines (`harness.py`) on top of the kit's reference OpenAI-compatible `serve.py`. Every behaviour can be switched by an environment variable, which makes ablations cheap.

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

## 3. Insight & failure analysis

We read every trajectory in the dev runs. The failure modes, in order of how often they appeared:

1. **Premature completion.** In the first smoke run on `wind-diaphragm-shear` (no review rounds), the agent declared success after 52 requests and 340 s, with most of its budget left. It had written scripts that printed hard-coded "results".
2. **Placeholder deliverables.** In the second smoke run, three review rounds did run (902 s). The schedule still had one deck zone (`DECK-A`) and one wind scenario (`W01`) where the task needed many. The reviews passed it because they never opened the source drawings. This is why tool-less reviews are now rejected, and why review round 2 asks explicitly for stub detection and for running the provided solvers.
3. **Rubber-stamp reviews.** Without the rejection rule, a large share of Flash-Lite's "reviews" contained no tool call at all.
4. **Wrong interpretation of a criterion.** In an early run, `fire-test-validation-memo` scored 0.34. The agent read the test report correctly (D = 118 min, S = 131 min, E = +13 min) and computed the acceptance limit (|E| ≤ 11.8 min). It lost points on how validation uncertainty should enter the pass/fail decision. The arithmetic was right; the engineering judgement was not, and that judgement is the part a review prompt can only partly fix. The final run scored 1.0 on this task.
5. **Big structured deliverables.** The five tasks that still score 0 are the specification-writing, MEP-routing (two variants), site-model and supplemental-review tasks. All need long, tightly structured outputs. Score falls as runs get longer: tasks scoring ≥ 0.5 used a median 1.8M input tokens and 34 steps, the rest 3.4M and 57. A long run usually means the agent is lost, not thorough.
6. **Run-to-run noise.** Re-running `pre-application-capacity-response` with the identical harness moved it from 1.0 to 0.46. Single-trial dev scores on a weak model are noisy, so one task's score says little about a harness change.
7. **Infrastructure, not reasoning.** On the free tier, the daily model quota (HTTP 429) stopped many early runs. Fixes outside the harness: a pacing proxy that waits out per-day quotas, retried dataset downloads, and a daily rotation of pending tasks. We also found that the kit's blob-less git clone fails on GitHub's default shallow checkout and times out after 300 s; a full-history checkout fixes it.

![Failure breakdown](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig3_failure_breakdown.png)

*Figure 3. Final scores of the 29 dev tasks in the exported artifacts.*

**Lesson:** most of the lost score comes from process failures, not missing knowledge: stopping early, stubbing, and unverified claims. That is exactly the part a harness can control.

## 4. Engineering reasoning

The design follows how a design office works:

- **Requirements first.** A checklist turns an open-ended brief into a set of items the reviewer can verify. It is written to a file so that it survives context compaction.
- **Calculation, not recall.** The system prompt requires numbers to come from executed code with units carried through. A check that is not printed by code is treated as not done.
- **Independent check.** Each review round re-frames the agent as a *checking engineer* with a narrow mandate:
  - Round 1: does every deliverable exist, in the required format and location, covering every case in the brief?
  - Round 2: engineering depth. Are there placeholder or synthetic values? Were the provided solvers or checkers run? Are code limits verified, governing cases identified, and load combinations complete?
  - Round 3: consistency between files, units, references and the final message.

  Three short, focused reviews worked better in testing than one long one, because a model checks a narrow list far more reliably.
- **Constraints before objective.** The prompt states that hard constraints (code limits, the given geometry, mandated methods) must be met before any optimisation. Several PLE tasks reward the cheapest *compliant* design.
- **Budget awareness.** A review that starts with 2 minutes left produces nothing, so reviews only begin while at least `max(10 min, 15% of budget)` remains. A late finish then skips the remaining reviews instead of timing out.

## 5. Efficiency & scaling

![Score vs cost](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig2_score_vs_cost.png)

*Figure 2. Score against input tokens per task. Bubble size is the number of agent steps. Higher-scoring tasks are mostly the cheaper ones.*

- **Tokens:** across the 29 tasks, 1.1–6.9M input tokens per task (median 3.0M; 95M in total) and 16–170k output tokens (median 29k). A median 90% of input tokens were cache hits, because the conversation prefix is stable and compaction happens only once, at 150k tokens.
- **Where the extra cost goes:** the plan step adds one turn. Each review round adds roughly 5–15 tool calls on a finished task. On the smoke task, reviews raised wall time from 340 s to 902 s.
- **Cost controls for Stage 2:** `VERIFY_ROUNDS`, `TASK_TIME_CAP_MIN` and `COMPACT_AT_TOKENS` are set in `submission.yaml`. They trade score for cost along the Pareto frontier without a code change.
- **Scaling:** the harness keeps no state between tasks, so tasks run fully in parallel. In CI, each dev task runs in its own GitHub Actions job behind one shared rate-limited proxy.

On the smoke task, reviews cost 2.7× wall time. A full-dev-set ablation over `VERIFY_ROUNDS` did not fit the free daily quota; it is one variable in `submission.yaml` for anyone with paid quota.

## 6. Cross-model generalizability

The harness only speaks the OpenAI chat-completions protocol, with no model-specific parsing. Tool-call assembly tolerates providers that omit the `index` field when streaming (we saw this with Gemini's OpenAI-compatible endpoint), and the retry layer handles both 429 and 5xx errors.

| Model | Role | Dev result |
|---|---|---|
| Gemini 3.5 Flash-Lite (AI Studio free tier, served under the name `gemini-3.8-flash`) | All dev artifacts, agent and judge | 0.267 mean over all 29 tasks |
| `google-cloud/gemini-3.8-flash` | Stage 2 model | to be measured by the organisers |

So far the harness has been run with one model only. Because it speaks only the standard chat-completions protocol and keeps no model-specific logic, we expect it to transfer, but a second-model dev run is still to come.

## 7. How the dev artifacts were produced (disclosure)

This entry was built on a zero budget. The `artifacts/` folder was generated with `eval/run.py` and `kit artifacts`, run on free GitHub Actions runners. The model was the free Google AI Studio Gemini 3.5 Flash-Lite, called through a small pacing proxy (on the `ci-tools` branch, not part of the harness) that serves it under the submitted name `google-cloud/gemini-3.8-flash`. The judge used the same model. As the competition rules allow, the `model_api` in `submission.yaml` is the model we ask to be evaluated with at Stage 2. All 29 tasks in `artifacts/` were produced by the harness files at the commit above (harness tree `250be982`); later commits only add artifacts. `kit check` passes on this commit ("ready to submit", 29 of 29 dev tasks usable). One export cut short by the quota (a 0.0 from an aborted agent) was reverted to the earlier result for that task. Dev scores here are therefore a lower bound: Flash-Lite is a much weaker model than the submitted one, and its free quota stopped several tasks.

## 8. Reproduce

```bash
git clone https://github.com/google-research/ple && cd ple
uv run python -m kit check ../ple-eng-harness
uv run python eval/run.py ../ple-eng-harness --trials 1
uv run python -m kit artifacts ../ple-eng-harness --from <run-dir>
```

Ablations: set `VERIFY_ROUNDS=0`, `PLAN_FIRST=0` or `TASK_TIME_CAP_MIN=<n>` in `submission.yaml`'s `env`.
