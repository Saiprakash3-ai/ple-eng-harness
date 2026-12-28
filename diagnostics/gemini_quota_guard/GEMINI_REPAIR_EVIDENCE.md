# Gemini-only quota and provenance repair (offline)

On 2026-12-28, two legacy workflow runs (#68, #69) returned three failed task jobs with the same aggregate classification, `harness: NonZeroAgentExitCodeError`, measured reward 0. These are not accepted benchmark deliverables. The cancelled job was unmeasured. All four inspected legacy job summaries declared a non-Gemini model alias while the corresponding CI records identified Gemini 3.5 Flash-Lite for the agent and judge.

| Run / category | Daily-quota markers | HTTP 429 markers | Measured reward |
|---|---:|---:|---:|
| #68 failed job 1 | 71 | 61 | 0 |
| #68 failed job 2 | 50 | 42 | 0 |
| #69 failed job | 83 | 90 | 0 |
| #68 cancelled job | 141 | 190 | Missing |

Marker counts are from fixed-category matches in the existing proxy logs. They are not counts of unique HTTP requests; repeated lines may describe the same event. The three failures had exception categories consistent with quota exhaustion and a nonzero agent exit. No raw task, prompt, log text, credential or deliverable is included.

The experimental replacement proxy fails closed unless the authorized free route and data-use clearance are independently verified. It does not rotate keys or silently serve another model identity. Daily or unclassified 429 blocks all calls in the process; repeated client requests are answered locally without sending more upstream requests. Minute quota and transient failures have a bounded retry budget. Public health output contains fixed categories and counts only. Aggregate acceptance distinguishes measured zero, unmeasured data, invalid model/judge provenance, missing artifact, quota block and unresolved eligibility.

Nine controlled offline test groups passed (including a real loopback HTTP stream with an inert upstream). No Gemini endpoint was called, no gated task data was accessed by the test suite, and no billing was enabled. This is a tested diagnostic replacement, not a claim that a real failed task has been repaired or a competition score improved. Do not start new gated runs until the organizer confirms unpaid-tier data use and the actual project's Free status and quota are verified. A later real workflow must explicitly select this guard, pin the model and evaluator and use project-wide serialized execution; legacy jobs are unchanged.

## Full-client integration follow-up

V29 retries 429 and 5xx responses, even if a local proxy has already exhausted its own quota budget. The follow-up guard presents its own terminal policy refusal as HTTP 403, with a distinct local code and the original upstream status explicitly recorded in the response. It never claims that Google returned 403. Daily/unknown quota and exhausted local retry/wait budgets are terminal for all roles in that proxy process. This avoids separate model-side retries after the guard stops. The original V29 candidate remains unchanged.

The new integration fixture uses the actual unchanged V29 Agent.run/complete and pinned SDK against a loopback proxy. The provider is strictly mocked; it checks daily and unknown quota stop, one minute retry with success, and minute retry exhaustion with no harness retry sleep. The job is offline-only and must pass before this integration is counted as verified. The guard remains per-process; the project-wide run controller must stop scheduling jobs when a terminal signal is observed, and serialize any future permitted requests. No real benchmark retry or score is implied.

## Malformed quota envelope follow-up

Nullable or malformed error detail/violation arrays are now normalized to empty lists before classification. Unknown quota errors remain terminal; no raw upstream error text is emitted. This is a synthetic defensive edge-case repair, not evidence that Google actually returned these malformed shapes. Local unit suite includes eight malformed JSON shapes; two null-array integration fixtures exercise the unchanged real V29 client. The isolated CI verifies only a mocked provider and contains no real model credentials or task data.
