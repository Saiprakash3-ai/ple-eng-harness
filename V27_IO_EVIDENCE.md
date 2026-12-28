# Input/output integrity improvements (28 Dec 2026)

Separate candidate based on V25; do not combine score evidence across versions.
No actual benchmark data, scores, or artifacts were used in the controlled tests.

Input path: the original task instruction and tools are preserved. Full reads
reject invalid Base64 or inconsistent byte counts instead of silently decoding
damaged input. Invalid UTF-8 and truncated shell output are explicitly surfaced,
and neither is counted as a successful inspection. Tool request logs record
fixed categories, not raw arguments.

Output path: validate write acknowledgments (overwrite, initial append,
subsequent chunks) against byte counts; uncertain effects are reported, not
automatically retried. Include explicit delivery-contract paths in structural
audits, even if missing from the working manifest. Reject protected path targets
including symlinked parents and refuse truncated audit reports. File presence
and structure do not establish engineering correctness.

Four new controlled I/O test groups passed, including corrupted input,
inconsistent multipart writes, truncated output, encoding failure, protected
target and malformed declared file. Also passed 46 existing controlled
test cases/groups and four synthetic integration conditions. 50 controlled
groups/cases plus four integration conditions are not an actual dev evaluation.
No score gain claimed; live V25 synthetic preflight remains running separately.
