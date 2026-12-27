# Process, not knowledge: a review-gated agent harness for engineering tasks

**Commit:** `fbea5015e41ed4a20b7abf43f663b41872a46a78` (passes `kit check`; all 29 dev tasks have usable `artifacts/`). Dev scores below come from the complete v2 run at commit `1f9dc1c` (tree `c7e4fcb4`); v1 is tree `250be982`. This commit differs from v2 only in `model_api` and budget settings; its 29-task artifact rerun is under way.

**Project Links:** https://github.com/Saiprakash3-ai/ple-eng-harness (Apache-2.0)

**Submitted model (Stage 2):** `google-cloud/claude-opus-5-5`

**Judge model for all dev scores:** gemini-3.5-flash-lite, also the dev agent unless stated.

**Headline finding.** Most of the score our agent lost on the 29 dev tasks came from failures of process (stopping early, placeholder rows, self-approval without checking), not from missing engineering knowledge.

Supporting results: two small process fixes moved the dev mean from 0.267 to 0.341, and swapping only the model moved an 8-task subset from 0.16 to 0.67 (with a judge caveat below).

## What the harness does

![Architecture](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig1_architecture.png)

*Figure 1. The harness keeps the kit's reference tool loop and adds a plan step, a gated review stage and a budget controller.*

`harness.py` wraps the reference loop (`serve.py`) with: a plan-first requirements checklist; work rules (compute in code, carry units, cite clauses, no stubs); up to three tool-using review rounds; budget control (compaction, time cap, HTTP 429 retries); and a final-message guard.

## Insight & Failure Analysis

![Failure breakdown](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig3_failure_breakdown.png)

*Figure 2. Final scores of the 29 dev tasks in the exported artifacts.*

**Real dev-set failures.** We read every trajectory.

- **Stopping early.** On `wind-diaphragm-shear` with no reviews, the agent declared success after 52 requests and 340 s, with most of its budget unused. Its scripts printed hard-coded "results" instead of computing them.
- **Placeholder rows and rubber-stamp reviews.** With three reviews (902 s), the schedule still listed one deck zone (`DECK-A`) and one wind scenario (`W01`). Reviews never opened the drawings; many made no tool call. We now reject tool-free reviews.
- **Wrong reading of a criterion.** `fire-test-validation-memo` asks whether a fire-resistance test agrees with a simulation. The agent extracted the numbers correctly (118 vs 131 min, error +13 min, allowed 11.8 min) but mishandled validation uncertainty and scored 0.34; later runs scored 1.0.
- **Geometry deliverables.** The four tasks still at 0 need routed layouts or models (see Engineering Reasoning).

We did not tag unit errors or misread callouts as categories, so we make no claim about their frequency.

**Controlled ablation: v1 → v2, paired over all 29 tasks.** We added two changes, bundled: a final-message guard (if the final answer is empty, ask once for a summary, then fall back to a list of files written), and an MCP naming fix. MCP (Model Context Protocol) tools are functions the kit exposes to the agent; v1's tool list let the model think they were files to `cat`.

| | v1 (`250be982`) | v2 (`c7e4fcb4`) |
|---|---|---|
| Mean | 0.267 | 0.341 |
| Tasks at 1.0 | 3 | 6 |
| Tasks at 0 | 5 | 4 |
| Better / worse / same (exact comparison) | | 15 / 5 / 9 |

The biggest gains were `emergency-spillway-check` (0.22 → 1.0), `pre-application-capacity-response` (0.46 → 1.0) and `fill-compaction-acceptance` (0.45 → 0.81). The biggest drops were `lv-cable-sizing` (0.155 → 0.052) and `foundation-strategy` (0.209 → 0.138).

**Noise floor.** We have not yet re-run tasks enough times to give a standard deviation. The one task repeated three times, `pre-application-capacity-response`, scored 1.0, 0.46 and 1.0, so single-run noise on one task can exceed the +0.074 mean effect. We therefore claim only that v2 is not worse than v1, and we cannot separate the guard from the MCP fix.

**A non-obvious lesson, tested and weakened.** Across tasks, long runs look like a symptom: the 8 tasks scoring ≥ 0.5 used a median of 1.75M input tokens and 34 steps, and the other 21 used 3.98M and 62. That is confounded by difficulty, so we checked within tasks: of 19 tasks run in v1 and v2 with different step counts and scores, the shorter run scored higher in only 9. Long runs mark hard tasks; they do not predict failure within a task.

**Partial ablation: VERIFY_ROUNDS=0 (incomplete).** With reviews off, `fire-test` and `landscape` scored 1.0, `eor-review` fell 0.116 → 0.048, `mv-conveyance` 0.102 → 0.053, and two data-hall tasks scored 0. Other tasks hit quota and we cancelled. Easy tasks survive without reviews; what reviews add is unmeasured.

**Ideas that failed:** tool-free review prompts (the model self-approves); more reviews to fix judgement errors (only partly fixed fire-test); full-dev ablations on the free tier (HTTP 429 quota errors, despite a pacing proxy).

## Engineering Reasoning

**Pass: `emergency-spillway-check` (civil, 1.0).** A detention basin is a pond that holds back storm runoff. Its emergency spillway is a low notch in the surrounding embankment (berm) that lets extreme floods overflow safely. County comment G-4 asks, for sheet C-9, for the freeboard (vertical margin between the 100-year flood level and the berm top), the spillway size, and apron details (the erosion-proof pad below it). Evidence is spread across a 9-sheet PDF, a QA/QC workbook, the master drainage study and agency letters.

| Licensed engineer's step | Agent trajectory (37 steps, 1.95M input tokens) | Verdict |
|---|---|---|
| Pull every record the comment touches | Extracted text from every PDF and workbook (steps 4–11) before drafting | Held up |
| Write down what must be answered | 4-question checklist in `/tmp/ple_plan.md` (step 13), revised 5 times | Held up |
| Check freeboard | 2,859.20 ft berm − 2,857.91 ft 100-yr level = 1.29 ft, above the 1.00 ft minimum | Held up |
| Confirm design still matches the study | Cross-checked 40.0 ac, 42% impervious, 6.4 ac-ft storage and the Q100 ≤ 78 cfs outfall cap against study Table 4-1 and the acceptance letter | Held up |
| Reject superseded files | Found a preliminary sheet assuming 65% impervious and explained why it does not govern | Held up (the task's trap) |
| Size spillway with the weir equation Q = C·L·H^1.5 | Quoted the 20.0 ft crest and 0.70 ft head, never computed capacity | **Shortcut** |
| Trace the overflow path | Crest → rip-rap apron → Parcel "E" swale → Windmill Lane gutter, no lots affected | Held up |

**The shortcut, computed.** With a typical broad-crested coefficient C ≈ 3.0: Q = 3.0 × 20 × 0.70^1.5 ≈ 35 cfs (cubic feet per second). That is under half the 78 cfs outfall cap. If the spillway must pass the full 100-year outflow, the drawn geometry is short and an engineer would flag it; if it only carries excess beyond the outlet, 35 cfs may suffice. The agent never asked. The rubric did not request the number, so the task still scored 1.0.

**Fail: `data-hall-mep-routing` (0, 83 steps, 4.08M tokens).** MEP routing means laying out ducts, pipes and cable trays through a building without clashes. An engineer would load the floor plan as geometry, place equipment, route each system with clearances, and check for collisions. Our agent has only text extraction from CAD/PDF, which keeps labels but loses coordinates. It spent 83 steps re-reading drawings it could not turn into numbers and produced no gradable layout. `data-hall-mep-routing-offset` (59 steps) and `data-center-site-model` (53 steps) failed the same way.

**The fourth zero, `solar-supplemental-review`** (1.76M tokens, 50 steps), is a document review, not geometry. It completed without a gradable deliverable; we have not diagnosed why.

**What separated passes from failures.** All six 1.0 tasks used 1.27–1.96M tokens and 25–45 steps, and four (`emergency-spillway-check`, `fire-test-validation-memo`, `landscape-sheet-revision`, `fire-solve-convergence`) are document-reconciliation memos built from extracted PDF and spreadsheet text. Three of four zeros need drawing-to-geometry, which the harness lacks. On this dev set, that gap matters more than code-table lookup or solver use.

## Cross-Model Generalizability

Same harness (tree `c7e4fcb4`, reviews on), 8-task dev subset, judge gemini-3.5-flash-lite. **All three models are Gemini, so this is one model family.**

| Task | 3.5-flash-lite | 3.1-flash-lite | 2.5-flash |
|---|---|---|---|
| fire-test | 1.000 | 0.173 | 0.308 |
| shoring | 1.000 | 0.033 | 0.213 |
| emergency-spillway | 1.000 | 0.216 | 0.189 |
| fill-compaction | 0.806 | 0.194 | 0.194 |
| solar-witness | 0.731 | 0.254 | 0.000 (agent exit) |
| les-mesh | 0.341 | 0.134 | quota fail |
| footing | 0.274 | 0.177 | quota fail |
| frame-extension | 0.234 | 0.131 | quota fail |
| **Mean, 8 tasks** | **0.67** | **0.16** | n/a |
| **Mean, matched 5 tasks** | **0.91** | **0.17** | **0.18** |
| Mean input tokens / task | 2.18M (v2 runs) | not matched | not recorded |

**Accuracy.** On the matched 5 tasks, 3.5-flash-lite scored 0.91 against 0.17 and 0.18. Those 5 are the easier ones, so the 8-task means (0.67 vs 0.16, about four times) are fairer. Older models often produced the right files with wrong numbers.

**Judge confound.** gemini-3.5-flash-lite is the dev agent, the judge, and the top model in this table. Self-preference by the judge could explain part of the gap; we have not rejudged with a different model.

**Token cost.** The 3.5-flash-lite token row comes from the v2 runs of these 8 tasks in `results.json`, giving about 3.2M input tokens per point of mean score. We do not have matched token counts for the other two models. Ten 3.1-flash-lite runs in runs.json (mean 603k input, 5.4k output tokens, 1,160 s) are not confirmed as subset tasks and some lack a judge field, so we exclude them.

**Which changes help every model.** Unanswered: every cross-model run had reviews on, and both ablations used 3.5-flash-lite only.

**Invalid result.** gemma-4-31b (open-weight, different family) is **invalid**: 107 of 150 requests were rate-limited and the judge quota ran out. A slower-paced retry is running; we report no number.

**Stage 2 commitment.** `submission.yaml` targets `google-cloud/claude-opus-5-5`: 330-minute task cap, 64k max output tokens, 3 verify rounds, plan-first on, compaction at 150k tokens. It has no dev score yet; a 29-task rerun on that configuration is in progress.

## Efficiency & Scaling

![Score vs cost](https://raw.githubusercontent.com/Saiprakash3-ai/ple-eng-harness/ci-tools/writeup/fig2_score_vs_cost.png)

*Figure 3. Score against input tokens per task (v2, agent and judge gemini-3.5-flash-lite). Bubble size is agent steps. This plot compares tasks, so it reflects task difficulty as well as compute.*

**Compute per task.** v2 used 1.27–7.0M input tokens per task (91M total, median 53 steps). A median 90% of input tokens were cache hits: tokens the provider had already processed in an identical earlier prompt prefix, which are billed cheaply. v2 used fewer tokens than v1 (91M vs 95M; median steps 53 vs 49) yet scored higher.

| Input tokens per task | Tasks | Mean score |
|---|---|---|
| < 2M | 13 | 0.565 |
| 2–4M | 6 | 0.245 |
| > 4M | 10 | 0.106 |

**Plateau.** All six perfect scores used under 2M tokens and at most 45 steps; past roughly 2M tokens, extra steps mostly re-read files. Without a within-task budget sweep, this is a cross-task observation, not a measured plateau.

**Verify rounds.** Each round adds about 5–15 tool calls; on the smoke task reviews raised wall time from 340 s to 902 s. The partial ablation (above) is inconclusive about their value.

**Headroom.** Current mean is 0.341; the ceiling is 1.0. 16 tasks score 0.05–0.35. If those 16 reached the median of the passing tasks (1.0), the mean would rise to 0.81.

## Limitations and reproduction

All dev scores use gemini-3.5-flash-lite as agent and judge on the free tier, one trial per task. Gemma is invalid, the VERIFY_ROUNDS ablation is partial, and no noise floor is measured. Reproduce: `kit check`, `eval/run.py --trials 1`, `kit artifacts`.
