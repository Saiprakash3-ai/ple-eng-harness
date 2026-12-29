# V31 structured-action recovery (2026-12-29)

## Actual V30 negative result

V30 source 9e6ffa56046ce499e0939c4815a7a729fe639c41, CI run 52492062919, Llama job 162392425908, safe artifact 18131974266. Pinned Llama 3.1 8B local Ollama, checks-only, same requested sampling and 50-minute task cap as V29. Actual measured reward 0.000; 452s, 4,954 input, 223 output, 481 cache tokens. Two successful agent requests, no API errors, no grader calls; evaluator exit 1 and local artifact review rejected with zero declared/usable deliverables. The V29 and V30 matched Llama pilots are both zero; V30's synthetic text-action result did not transfer to this pilot. Qwen pilot remains in progress at the time of this source commit; no outcome claimed.

## New experiment

V31 uses a provider-constrained JSON envelope only in the existing corrective phase after an unsupported final answer. A request contains response_format=json_schema and no native tool definitions; the local parser still validates the actual offered tool and arguments, and the normal authorized budgeted dispatch remains authoritative. It supplies compact offered-tool signatures in the recovery prompt. It never extracts actions from general prose or truncated responses. Two consecutive unusable constrained replies fail closed. A 400/422 or invalid stream format falls back once to native/text recovery. For file work, normal tool use/summary resumes after a real inspection and a verified changed delivery, not a synthetic tool event. The official grader still decides engineering correctness; declared paths alone are not comprehensive task proof.

The new constrained path gets up to 16 corrective model turns and 60% of the available pre-finalization time (bounded to 90–1,800 seconds); the native/text fallback retains hard time/turn bounds. This is a second experimental factor, so the next dev pilot cannot isolate grammar from budget effects. No task-specific answers, grader access or external model credentials.

## Offline controlled evidence

Eight regression scripts passed on Python 3.12, including six actual mocked SDK/agent-loop cases covering valid constrained requests, one malformed envelope followed by success, two invalid refusals, truncated refusal, unsupported API format fallback and unchanged native-tool path; five budget assertions passed. In the valid synthetic fixture, three actual tool dispatches (declare, write, read) and five total requests produced exact file bytes and an accepted local checkpoint. Only mocked SDK responses were used, not live benchmark/model results.

## Deployment gate

Before repeating a real task, test the same response_format on an inert short fixture using the pinned local backend. The capability test must validate a complete emitted action under the exact parser; it is not a dev score. Then run a single checks-only diagnostic and require actual positive reward and usable delivery before scaling. Record actual per-model weights/runtime/config/evaluator/dataset. V30 Qwen results are independent and must be examined before scaling that model. Preserve the historical Kaggle submission until a complete stronger eligible candidate is genuinely verified.
