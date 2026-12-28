# V29 provenance and evaluation recovery (candidate only)
Date: 2026-12-28. Parent: 33b2ec3489588a07ab59b25dadb373e3b9523749 (V28).
Historical main and the existing Kaggle submission are intentionally unchanged.

## Audit
- Submitted V2 write-up reported 34.1/100 from 29 tasks; this is historical, not a freshly reproduced score.
- Main artifact manifest at 2180d51362b69aaf98a9c45716a633ba95cdd983: 29 entries, 28 normal endings, 4 rewards of 1, 6 rewards of 0, mixed mean 24.0774/100. Four entries came from tree c7e4fcb4… (subset mean 31.295); 25 from 1f701730… (subset mean 22.923). Neither subset is a full measured score.
- Main declares Claude Opus 5.5; V28 declares Gemini 3.8 Flash; historic proxy served Gemini 3.5 Flash Lite under the submitted model name. These are not interchangeable measured model identities.
- V8 evaluation branch and V13 artifact audit branch exist; V13 matched routing pilot failed, no verified matching 58-run matrix. V19 inventory and V21 delivery gate were synthetic improvements; V23 upload integration, V25 lean prompt, V27 I/O validation and V28 baseline recovery are not proven task-score gains.
- Latest opaque I/O workflow run 52286606832 finished with exit 1 in the unseen-input copy/readback diagnostic. No model-performance improvement is inferred. The historical data-hall-device-takeoff entry recorded NonZeroAgentExitCodeError; root cause is not established by the manifest alone.
- Official model rules: https://github.com/google-research/ple/blob/40357c967e22240509792623c54ffd4a61e044d3/docs/models.md. The evaluator alone selects the submitted sponsored model; local proxy diagnostics are not organizer-attested.

## Fixes
- Independent Python subprocess per offline suite: avoids contaminated module globals and SDK stubs from combined discovery. All seven isolated suites pass; 11 new provenance controls pass. This is software validation only.
- Candidate workflows no longer schedule Gemini calls or merge artifacts into main; offline checks use no API key. Retained main history unchanged.
- Candidate historic artifacts excluded; new runs go to separate output folders through official eval/run.py --no-export. No manual modification of grader outputs. Validator rejects wrong model label, duplicate/missing IDs, mixed commits, dataset revisions or model identities, unmeasured results, replay and abnormal termination. It never promotes an entry.
- Official evaluator pinned at 40357c967e22240509792623c54ffd4a61e044d3. The declared candidate model remains Gemini 3.8 Flash, matching V28 and the reported write-up, not a claim it is available free locally.

## Evaluations
Run one 29-task sweep using a clean candidate checkout, clean pinned PLE checkout, Docker, uv, PyYAML, Harbor 0.20.0, accepted dataset access, and a locally administered zero-cost proxy. Configure MODEL_PROXY_URL/KEY and JUDGE_BASE_URL/API_KEY/MODEL in environment, never in Git. Explicitly record actual model labels. The actual model labels and free-cost assertion are operator-attested, not independently verified.

From the candidate checkout:
```bash
python run_matched_eval.py --kit /path/to/pinned/ple --entry "$PWD" \
  --out /path/outside/repo/sweep-A --round A \
  --actual-agent-model ACTUAL_MODEL --actual-judge-model ACTUAL_JUDGE \
  --confirm-no-cost
```
Repeat independently with --round B and a new output directory for 58 task evaluations; --trials controls concurrency, not repeats. For a matched A/B comparison use different clean pinned entry commits and preserve identical model, judge, dataset revision, tool and budget settings. Stop on unmeasured errors; inspect raw results before a fresh rerun. Local surrogate results are diagnostic; do not upload them as official results. Do not invoke a billed API or impersonate a different model in evidence.

Current turn: no real dev evaluations or new Kaggle submission; no paid API calls. Local environment lacked Docker and a confirmed free-model endpoint.
