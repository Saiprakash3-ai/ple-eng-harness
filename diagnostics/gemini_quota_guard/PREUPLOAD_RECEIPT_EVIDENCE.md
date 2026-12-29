# Pre-upload evidence receipt integrity

## Scope

This isolated, offline-only diagnostic adds a pre-upload boundary to the
existing post-upload receipt integrity guard. The source baseline is commit
`9f1002d7bc6b8953d4b4f0dff15deb7cf8a1c701`. It is **not** a benchmark
candidate, an engineering task solution, an official score, or a Kaggle
submission. No model was invoked, no gated task content was read or transferred,
no original artifact was modified, and no paid resource was used.

## Reproducible verification

Run from the diagnostic directory with Python 3.12 and aiohttp installed:

```
python -B -m unittest -v test_release_gate test_gemini_guard test_receipt_packager test_receipt_cli_integration
```

Local result on 2026-12-29: **52 passed, zero failures, zero skips**.
This includes 32 existing synthetic/loopback tests and 20 newly added checks
(17 unit/group checks and 3 actual-process CLI tests). It does not include
the separate prior V29 SDK integration suite. All fixtures are inert and
synthetic. The command verifies that a fresh destination has exactly five
regular JSON files, produces identical members in a direct ZIP, rejects
inconsistent observations, and creates no output or echoed input on failure.

## Boundary

Use independently established benign IDs and minimal typed metadata only.
The packager rejects unknown keys, duplicate JSON keys, malformed digests,
identity mismatches, inconsistent success, and unbounded input. It does not
enumerate, collect, or copy raw task, grader, log, or workspace folders.
The directory emitter requires a fresh destination under a trusted private
parent directory. Only an explicit list of the five expected root receipt
files may be passed to an upload step, and only after successful creation.
Do not upload a nested ZIP or the input metadata. Do not upload anything if
packaging fails. This does not prove that an allowed slug or hash is
non-sensitive or independently authentic; the caller must establish those
facts. The existing downstream gate still requires independent provenance,
authorization, and exact-attempt verification. No live workflow is enabled.

## Historical evidence and remaining blockers

The preserved historical manifest at commit
`1f9dc1cf76a284bb46b2103348edf6ce63eaf71c` has 29 rewards:
6 full, 19 partial, and 4 zero. Mean reward is 0.340624448275862;
the 19 partial rows contribute 15.121891 of the 19.121891 total missing
reward (79.08%). This is descriptive historical evidence, not a newly
measured result. A perfect score or winning rank cannot be inferred.
Current new accepted development evaluations: 0/29, paired: 0/58.
Free Gemini data-use eligibility and secure credential binding remain
unresolved. The existing submission is preserved.
