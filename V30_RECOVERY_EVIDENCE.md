# V30 action recovery evidence (2026-12-29)

## Confirmed benchmark failure

V29 source 84201ee0882a4da5e42b555c166226bd673f9f95, official evaluator 40357c967e22240509792623c54ffd4a61e044d3, workflow run 52288905028, sanitized evidence artifact 18046718574. Actual model Llama 3.1 8B (Ollama local, pinned weights), checks-only, seed 42, temperature 0.2. The single pilot measured reward 0.000, 324 seconds, 4,841 input, 301 output tokens (481 cache tokens reported separately). Two successful proxy requests, zero API errors. Official evaluator exited 1 and review found no declared deliverable: 0 usable files, nonempty message, accepted=false. CI success is not task success. The same task's V28 pilot also measured zero (157s); more recovery time alone did not improve observed reward.

No raw task payloads were inspected or published. The evidence does not establish why the model chose text, or whether the missing tool action originated in its generation/template behavior.

## Candidate repair

When delivery is incomplete after a complete final text response, retain V29's time/turn-bounded corrective opportunity and request native tool calls, or one explicit JSON action using the offered schema. Accept only a complete model-authored envelope during this recovery (no prose extraction; no truncated prefix, unknown or ambiguous tool, malformed or duplicate keys, unexpected arguments, nonfinite numbers or excessive payload/depth). Dispatch via the same existing budgeted task tools, return the actual observation as clearly labeled task data, and require ordinary delivery verification. Do not invent native tool-call IDs or count fabricated actions, inspect hidden graders, generate placeholders, or modify inputs to pass checks. No new network service or use of cloud credentials.

A text action does not establish correctness or successful engineering work. The fallback's basic structural schema validation is not a full JSON Schema implementation. Direct task MCP tools still use their ordinary dispatch/remote validation. The feature is controlled by TEXT_ACTION_RECOVERY; only enabled when DELIVERY_GATE is enabled.

## Controlled offline ablation

Same synthetic transcript with the same filesystem fixture:
- Flag off (V29 behavior): 0 text actions, no file, delivery not verified, 3 replies unused.
- Flag on (V30 behavior): 3 explicit text actions (declare exact path, write, reopen), requested file present with exact bytes, delivery verified, 0 replies unused.
- Native tool path remains unchanged; plain prose, unknown tools, out-of-phase text and truncated actions refused.

Seven test scripts pass on Python 3.12, including 27 artifact tests, 24 delivery-loop cases, 7 recovery-budget assertions, previous IO/prompt/upload/integration tests, and 21 new text-action parser checks (4 accepted/17 rejected) plus 7 new controlled agent-loop cases. These are synthetic reliability measurements, not benchmark reward improvements.

## Promotion gates

Use a matched Llama pilot before scaling; a second local model can be tested only in a separately pinned experiment. Record actual model, target, judge, evaluator, dataset and config separately. No inherited artifacts, cloud calls, gated public outputs, task-specific tuning or claims of a new dev score until completed, measured, comparable experiments. Preserve historical Kaggle submission unless a stronger complete compliant candidate is verified.
