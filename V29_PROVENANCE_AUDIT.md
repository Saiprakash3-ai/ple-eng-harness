# V2–V29 provenance audit · 2026-12-28

Headline: a mixed set of 29 rows is not a new benchmark result. Preserve the existing Kaggle submission; advance only on a stronger, compliant exact-source result.

## Evidence inventory

| Version | Verified source/evidence | Interpretation |
|---|---|---|
| V2 | Historical submitted commit 1f9dc1cf76a284bb46b2103348edf6ce63eaf71c; 29 rows on one recorded source tree, mean 0.340624448 | Historical dev measurement, not official judging. Manifest target Gemini 3.8 Flash; writeup reports actual Gemini 3.5 Flash Lite agent/judge. |
| V3–V7 | No independently verified named source checkpoints with fresh full-set evidence in this audit | No score claim. |
| V8 | 4f4e100495ae7b14529afcc2018eaea8fdbb8c20 | Plan/review candidate; no fresh accepted 29-task score. |
| V9–V12 | Reporting and preflight evidence; no verified complete matched measurements | No score claim. |
| V13 | e88b81505a208daf405afc89c67917e08871b880; run 52139726502 | 24/58 observed diagnostic rewards, all zero, no accepted exports. Run 52140047754: two rubric probes failed, unmeasured; 32 unrun. |
| V14–V18 | Measurement separation, local/synthetic protocol probes, partition and HTTP judge safety | No accepted full-set score. |
| V19 | 45e6829d05d4d9f9d3a6a61d10e9ecdcd0ff15d2 | Inventory/audit; diagnostic pilot zero, missing required deliverables. |
| V20–V22 | Diagnostics, V21 delivery gate (50227d89f32de792c1c76779baa5e80ac6d78b8c), V22 synthetic preflight | Synthetic and failed delivery evidence, not benchmark gain. |
| V23–V24 | 1bbb403da2db97d67334eea9ac8ef24049dbe15b; review/MCP fixes and tool protocol probe | Synthetic validation. |
| V25–V26 | 055decc010629f489e23be11f0a9d7317dbac174; lean prompt and synthetic preflight | 5767 to 2542 prompt characters in fixture; not a dev gain. |
| V27 | a1ba021e1e94f2159ab1873682e9ecebd71c14e1 | Byte integrity regression fixes. |
| V28 | 33b2ec3489588a07ab59b25dadb373e3b9523749; run 52283447302 | Inherited 29-row manifest incompatible with source/target. Actual Llama pilot reward 0, no deliverable / artifact review refused; 157 seconds, 4,834 input + 280 output tokens. |
| V29 | Clean source, longer bounded recovery, matched synthetic comparison below | No dev score until an actual evaluation. |

At main 2180d51362b69aaf98a9c45716a633ba95cdd983 the declared model was Claude Opus 5.5, 29 rows came from two distinct source trees (4 + 25), gross mean 0.2407738966. Legacy commit messages identify the actual proxy agent as Gemini 3.5 Flash Lite. The gross mean is not a coherent candidate score. The historical submitted tree c7e4fcb4ef2b514221b23b2649f456e58093d31091e8e7264fdd406756ac05f3 has all 29 historical rows, dataset digest 85ad6d96fbf76ee64d9fb6339b3bf342b07128a2ebadc0a10f008c95dac01a48. V28's inherited manifest has 26 + 3 rows on distinct source identities; it is not evidence of V28. Legacy default-branch evaluation/export and cloud-call workflows were quarantined in commits efd87a325b9dff749500821dd77e147e3b298019 and ae35499e71c69b141388adde3fda31dd909ac17e. The manifest files and historical submission remain intact.

## Real failures and efficiency

V13's paired local Qwen/Llama 12-task-per-model diagnostic yielded 0 for each of 24 rows; all classified local export failed. Reported totals: Qwen 1,844,001 input+output tokens, 31,499 seconds; Llama 926,080, 21,127 seconds. Llama used 49.78% fewer tokens and 32.93% less elapsed task time, but neither improved accuracy. These are not accepted or rubric-complete scores. Two judge probes timed out. Remaining unrun: 32; accepted evaluations: 0/58. No claims about a compute plateau or unseen task headroom. Unlike a licensed engineering workflow, an unsupported final summary and an exit-code check alone do not establish a correct deliverable. We have no verified licensed engineer comparison or controlled real-task reward ablation yet.

## V29 controlled improvement

Identical inert script: declare a file, prematurely summarize, perform five tool inspections, write the file, summarize. V28: 7 model turns consumed, output absent, delivery not verified. V29: 9 turns, output present, delivery verified. This isolates a five-turn recovery cutoff as a **synthetic** reliability issue; it does not prove the cause of the real V28 pilot or predict a reward increase. V29 still rejects a second unsupported final response, caps tool-driven recovery and protects reserved finish time.

All six Python regression scripts passed on Python 3.12, including 27 format/boundary tests, 24 actual agent-loop synthetic cases, seven recovery-budget assertions and four integration conditions, plus I/O, lean-prompt and upload-review regression groups. No external model, dataset content or paid compute used in these tests.

## Promotion gate

1. Verify exact candidate/evaluator/dataset/model and judge identities and runtime settings. No inherited rows.
2. Run checks-only local pilots, disclose limitations. For rubric work require official permitted grading and approved data handling.
3. Require all 29 fresh task results under one configuration and 58 matched two-model rows with actual measured reward, token/time/call budgets and acceptance status.
4. Evidence-based writeup with failure examples, legitimate independent engineering workflow comparison, matched ablations, two-family comparison, efficiency plot, three required figures, under 2,000 words.
5. Official artifact export and review; exact commit and verified improvement before updating Kaggle. No claimed 100/100 or winning guarantee.
