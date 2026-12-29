# PLE Engineering Evidence Harness — V31 structured-action recovery candidate

Source-only experimental candidate based on V30 (9e6ffa56046ce499e0939c4815a7a729fe639c41). The historical Kaggle writeup and submission commit remain unchanged. No previous benchmark outputs or scores have been transferred into this candidate.

## Engineering method

- Extract explicit deliverables and constraints from the task, inspect source files, check scope, units, assumptions, and feasible milestones before producing outputs.
- Use independent numerical or geometric checks where applicable; reserve time to reopen and validate actual output files.
- Plan-first, bounded reviews, explicit delivery checkpoint, byte-safe file operations, prewrite baseline comparison, read-only format sanity checks, and concise tool-aware system prompt.
- V29 gives genuine tool-driven corrective work up to 12 model turns and 90–900 seconds depending on time remaining. It still refuses a second unsupported completion and never spends the finalization reserve. No dummy outputs, task-specific branching, grader access, training or hidden-test tuning.

- V30 optionally accepts a strict, explicit JSON action only after an unsupported final answer, within the same bounded recovery phase. Native tool calls remain preferred. Real results are returned; text is never silently promoted to native tool-call events.

- V31 optionally requests a constrained JSON action envelope without native function schemas during bounded recovery; invalid/truncated responses cannot execute and the endpoint may fall back to native/text recovery if unsupported. Recovery remains time/turn limited, with a longer experimental budget for local CPU inference.

## Configuration and permitted evaluation

The single Stage 2 target remains `google-cloud/gemini-3.8-flash` (historical target, not a measured winner). Actual model, judge, evaluator revision, dataset revision, source-tree identity and configuration must be recorded separately for each experiment. A local model is not the sponsored model. Vision stays disabled until endpoint compatibility is verified. Official kit and data terms apply; no paid resources or external model APIs are authorized.

Use the exact pinned official evaluator, on authorized no-cost compute. First run matched controlled pilots and then expand only after a successful measurement. Keep gated inputs, trajectories and generated outputs out of public logs or diagnostic artifacts; use official export and review mechanisms when eligible. Never combine artifacts from different source trees or configurations. For reproducibility run all eight `test_*.py` scripts locally with Python 3.12; they are synthetic and do not require model or dataset access.

See [V29_PROVENANCE_AUDIT.md](V29_PROVENANCE_AUDIT.md) [V30_RECOVERY_EVIDENCE.md](V30_RECOVERY_EVIDENCE.md) and [V31_STRUCTURED_EVIDENCE.md](V31_STRUCTURED_EVIDENCE.md) for evidence and limitations.
