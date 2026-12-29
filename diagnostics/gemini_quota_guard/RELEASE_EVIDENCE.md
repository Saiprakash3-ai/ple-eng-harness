# Gemini-only evidence integrity guard (offline)

This isolated diagnostic extends the already tested quota/model-identity guard.
It does not modify the candidate, conduct a development-task evaluation, call
a provider, create or upload a competition artifact, or change a Kaggle entry.

A single verified result must bind to an independently established dispatch:
repository, opaque task identifier, exact candidate/evaluator/dataset/workflow
commits, configuration digest, agent and judge identities, run ID and attempt.
The checker verifies the exact-attempt Actions receipt, artifact association,
attempt-specific name, expiry, SHA-256 of the archive bytes, and the internal
sanitized manifest. It accepts only five exact root member names, bounded
archive/member sizes, unique JSON object keys, and strict aggregate schemas.
Unexpected or malformed evidence remains unverified. A measured zero and an
unmeasured failure are different. Multiple receipts for one planned experiment
cell, or two cells reusing an artifact ID, are rejected.

The caller must independently establish the allowed dispatch set, verify the
actual free-tier project, obtain authoritative data-use clearance, retrieve the
exact GitHub metadata, and verify the output review. Boolean flags are NOT proof
of these decisions; the caller must supply them only after that verification.
The utility validates a sanitized evidence bundle locally; it is not a
persistent atomic ledger or an upload authorization, and it cannot prove that
the archive was produced by trusted code without an independently verified
workflow revision. It must not be fed raw task directories or hidden files.
A locally accepted record, even with positive reward, is not an official
Kaggle accepted entry or competition score.

Local tests: 22 new inert receipt tests plus 10 existing no-network quota
and classifier tests, all passed. No model or benchmark requests were made.
The existing 5 integration tests exercise a loopback mock, not Gemini.
An explicitly branch-restricted CI workflow repeats only these tests and
exports synthetic test logs. The original source and historical artifacts
are untouched. No live dispatch is enabled.
