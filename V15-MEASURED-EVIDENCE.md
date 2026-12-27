# PLE paired development evidence — 2026-12-27

This is research evidence, not a Kaggle judge score. No gated task files, answer keys, raw model transcripts or logs are included. The existing submitted entry remains unchanged.

## Observed outcomes

| Source | Model | Task | Grading | Official normalized reward | Agent runtime (s) | Reported input + output tokens | Evaluator exit |
|---|---|---|---|---:|---:|---:|---:|
| V8 | Qwen3-VL 8B | wind-diaphragm-shear | checks | 0 | 2973 | 229075 | 1 |
| V13 | Qwen3-VL 8B | wind-diaphragm-shear | checks | 0 | 2973 | 56875 | 1 |
| V8 | Qwen3-VL 8B | fire-test-validation-memo | rubric | unmeasured | 2938 | 107766 | 1 |
| V8 | Llama 3.1 8B | fire-test-validation-memo | rubric | unmeasured | 1008 | 41065 | 1 |

The wind checks-only comparison shows a measured zero for both candidates and 75.17% fewer reported input+output tokens for V13. The agent runtime did not improve. Weight digests were not recorded on these checks-only runs, so this is a matched configuration pilot, not a definitive controlled ablation across weights or tasks. Both nonzero exits mean no successful local artifact-export review was verified. Exact raw failure reasons were not published.

Both fire memo rubric probes passed their synthetic real-model streaming and JSON handshake, but the actual evaluator returned `kind: grader failed`, `measured: false`. Do not interpret that as an engineering score of zero or compare the models' accuracy. This establishes a gap between simple JSON smoke tests and successful end-to-end rubric grading; exact root cause remains unknown.

- Evaluator: `40357c967e22240509792623c54ffd4a61e044d3`
- Dataset revision: `a10b6d1b56534e2b029615b9df903e13d0a20ad7`
- V8: `4f4e100495ae7b14529afcc2018eaea8fdbb8c20`
- V13: `e88b81505a208daf405afc89c67917e08871b880`
- Source logs: [V8 wind](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52095685829/job/161084707561), [V13 wind](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52097781175/job/161105083481), [V8 paired](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52097000015).
- V13 paired [run #58](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52099730917): both rubric probes running as of this audit; remaining cells gated.

## Recovery

The new CI branch keeps the strict number of successful local exports independent of diagnostic measurements. It accepts nonzero exit only for a valid official measured result with an explicit pinned evaluator export failure marker, and never upgrades an unmeasured result. A whitelisted grader-category diagnostic emits no raw content. Both probe grades must exist before continuing the paired matrix; a grader failure still blocks the workflow.

Synthetic tests validate the classification and missing-result gates. They are not engineering benchmark results. No V15 evaluation has run. Do not dispatch until active V13 probes finish; avoid overlapping the existing matrix. Before replacing the submitted commit, verify artifact acceptability and the complete official requirements.
