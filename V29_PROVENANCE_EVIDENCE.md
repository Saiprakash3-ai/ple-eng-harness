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

## Version and workflow comparison

| Version / branch | Latest recorded workflow status | Interpretation |
|---|---|---|
| V2 | Historical write-up only | Reported 34.1/100, not reproduced here |
| V3–V7, V10–V12, V14 | No individually identified preserved branches in current branch inventory | Do not assign independent scores |
| V8 | No Actions runs returned on evaluation branch | Gemini 3.8 Flash declared; no fresh complete score |
| `ci-quota-guard-v9` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52099730917), [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52097000015), [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52095685829) | CI conclusion only, not a competition score |
| `ci-v13-matched-pilot` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52097781175) | CI conclusion only, not a competition score |
| `ci-v15-measurement-recovery` | No branch runs returned | CI conclusion only, not a competition score |
| `ci-v16-gemini-smoke` | No branch runs returned | CI conclusion only, not a competition score |
| `ci-v17-independent-checks` | [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52139726502) | CI conclusion only, not a competition score |
| `ci-v17-local-grader-diagnostics` | No branch runs returned | CI conclusion only, not a competition score |
| `ci-v18-judge-diagnostics` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52140047754) | CI conclusion only, not a competition score |
| `ci-v20-export-diagnostics` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52148533206) | CI conclusion only, not a competition score |
| `ci-v20-export-stage-guard-fix` | [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52217336488), [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52208921414), [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52150136989) | CI conclusion only, not a competition score |
| `ci-v22-live-delivery-preflight` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52224198993) | CI conclusion only, not a competition score |
| `ci-v24-tool-contract` | [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52231572367) | CI conclusion only, not a competition score |
| `ci-v26-lean-preflight` | [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52238060763) | CI conclusion only, not a competition score |
| `ci-v28-calibrated-routing` | [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52283447302) | CI conclusion only, not a competition score |
| `ci-v28-write-baseline` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52242223761) | CI conclusion only, not a competition score |
| `ci-matched-v25-v28` | [success](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52248170791) | CI conclusion only, not a competition score |
| `ci-opaque-io` | [failure](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52286606832) | CI conclusion only, not a competition score |

Across V8, V13, V19, V21, V23, V25, V27 and V28 I read `submission.yaml` directly: each declares Gemini 3.8 Flash, VERIFY_ROUNDS=3, PLAN_FIRST=1, ENABLE_VISION=0, TASK_TIME_CAP_MIN=200; V13 adds artifact audit, V19 inventory, V21 delivery gate, V25 lean system. Main instead declares Claude Opus 5.5. No conclusion of equivalence is justified by the label or CI status.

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
