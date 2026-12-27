# V19 candidate — bounded deliverable inventory

Parent: V13 (`e88b81505a208daf405afc89c67917e08871b880`). The existing V13 benchmark and submitted entry are unchanged.

## Finding and controlled experiment

The previous inspection was limited to direct successful write/edit operations. A shell or engineering-tool-generated deliverable might therefore escape basic format checking. V19 optionally requests an explicit agent-authored JSON inventory of intended output paths. The audit prioritizes those paths, checks at most 16 files, and does not execute artifacts or enumerate the filesystem. Invalid inventories are rejected; names are bounded, de-duplicated, and protected system paths excluded. The flag is `ARTIFACT_MANIFEST`. This is not proof of completeness, correctness, or rubric satisfaction.

Synthetic tests were run locally without a model, API, PLE task data, or paid service:

| Controlled test | Feature off | Feature on |
|---|---:|---:|
| Direct malformed JSON detected (artifact audit) | No | Yes |
| Shell-generated ragged CSV detected (manifest inventory) | No | Yes |
| Additional read-only audit tool calls per controlled case | 0 | 1 |

27 parser/validation tests passed; the integration program passed all four off/on cases. It also confirms artifact contents are unmodified, the private bookkeeping file is excluded from fallback summaries, and actual model review tool-use accounting is separate from the audit.

V19 flags header-only/single-row and ragged CSV/TSV (review, not automatic invalidity), duplicate archive members, and malformed core Office XML. Large XML is marked unknown, not passed. PDF and IFC boundary markers remain basic checks, not engineering validation.

Reproduce: `python -m unittest test_artifact_audit -v` and `python test_artifact_integration.py`.

## Limits and follow-up

This is a synthetic structural experiment, not an official benchmark gain. V19 may increase prompt and verification overhead, and legitimate single-row or irregular exports may trigger review. It still cannot guarantee that all deliverables are declared, that their values are correct, or that a model will act on flags. Test V19 against the pinned V13 baseline with identical evaluator, task, model, grader and budget, separately toggling the manifest flag. Measure valid rewards, calls/tokens/runtime and failures. Do not tune on hidden tasks or treat unavailable grades as zero. The full two-model V13 matrix is still running; no V19 score or Kaggle judging score is claimed.
