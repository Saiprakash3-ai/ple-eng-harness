# Verified V30 paired diagnostic and V31 measurement plan

## V30 matched real-task measurements

Official evaluator revision `40357c967e22240509792623c54ffd4a61e044d3`; dataset revision `a10b6d1b56534e2b029615b9df903e13d0a20ad7`; source `9e6ffa56046ce499e0939c4815a7a729fe639c41`; tool commit `bc91a61de615a74e5886a6e67fe80dceeaadc872`; config hash `7f14179ee85ac7a3d0c00fd4f3cdea977a68ef2b240db0bde000e0071ca7c4e7`. The single paired task is one checks-only diagnostic, not a full development score. Actual local models were pinned Ollama 0.40.26; target was declared separately as google-cloud/gemini-3.8-flash. Requested seed 42, temperature 0.2; no judge calls.

| Metric | Llama 3.1 8B | Qwen3-VL 8B |
|---|---:|---:|
| Official evaluator diagnostic reward | 0 | 0 |
| Runtime (seconds) | 452 | 2824 |
| Input tokens | 4954 | 121240 |
| Output tokens | 223 | 5743 |
| Cache-read tokens (separate reported field) | 481 | 114572 |
| Requests | 2 | 23 |
| Successful proxy requests | 2 | 22 |
| API errors reported | 0 | 0 |
| Usable deliverables | 0 | 1 |
| Run-local review accepted | No | Yes |
| Evaluator exit code | 1 | 0 |

Evidence: [V30 run](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52492062919), sanitized artifact IDs 18131974266 (Llama) and 18135783077 (Qwen). Qwen consumed 24.53x reported input+output tokens and 6.25x elapsed runtime. It delivered one usable artifact but achieved zero reward; these results do not establish improved engineering accuracy, an accuracy plateau, a model winner, 29-task coverage, or official submission acceptance. Runtime is not monetary cost. Both pilots were non-exporting and cloud-disabled.

## V31 staging

Candidate `40da21e8de2dbbaa261a431daf184bb3a46929ef`; [workflow](https://github.com/Saiprakash3-ai/ple-eng-harness/actions/runs/52501028798) pinned at `f23caad29a2f3f0236d7ae556254684813342bac`. The full official checks-only partition has 12 distinct tasks. All 12 Qwen cells run with bounded concurrency. One Llama cell tests a real structured JSON action on an inert synthetic input before official evaluation; 11 more Llama cells release only after a positive measured pilot with usable artifact. All 34 other cells need separate permitted local judge validation. The complete 58-cell target requires 29 unique tasks on each model under consistent source/evaluator/dataset configuration and independent measurement and review. No synthetic, failed, missing or mixed-provenance results are imputed as successful.
