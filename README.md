# PLE Engineering Evidence Harness — V13 artifact-audit candidate (source-only)
This is a proposed improvement to the exact V8 candidate 4f4e100495ae7b14529afcc2018eaea8fdbb8c20; the V8 source remains pinned for the running paired benchmark. It is not yet a submitted or officially evaluated entry. No historical artifacts are included in this directory.

## Features
- Plan-first project checklist; evidence register; explicit units, code scope, assumptions, hard constraints, feasible checkpoints, independent numerical/geometric verification.
- Review gate: tool failures, no calls, writes and tool lookups do not count as successful inspection. One retry is allowed if time remains. A successful read or shell exit is only an observable proxy; report requested rounds with no observed inspection.
- Deadline reservation between calls in a batch; local await timeout with uncertain remote mutation warning. No automatic replay of mutations.
- Complete tool-free summaries only; confirmed-write fallback after provider failure. A write confirmation is not proof of final file presence or engineering quality.
- Optional image inspection (PNG/JPEG up to 2 MiB, 2 per batch) delivered as native multimodal content. Off by default pending actual endpoint compatibility and image-understanding verification. No external image service or network endpoint.
- Existing provider adaptation, streamed arguments, task-local MCP, context compaction, retries, Apache-2.0 license and reference taskbridge remain.

## Configuration
The default model_api is the historical target, google-cloud/gemini-3.8-flash, not a claim of optimality. Test Gemini 4 Neon and cheaper candidates using a fixed benchmark before changing the target; a native-harness leaderboard is not a result for this harness. VERIFY_ROUNDS=3, PLAN_FIRST=1, TASK_TIME_CAP_MIN=200. Set ENABLE_VISION=1 only after compatibility testing. Configuration changes require fresh evaluation for the corresponding version. Never use the gated dataset for training, fine-tuning, distillation or task-specific branching.

## Local use
Use pinned official google-research/ple kit and comply with its prerequisites and data terms. On eligible, approved zero-cost compute:
  uv run python -m kit check /path/to/candidate
  uv run python eval/run.py /path/to/candidate
  uv run python -m kit artifacts /path/to/candidate

Local experimental model and judge choices must be disclosed. Current Kaggle evaluation page allows local/personal models to generate artifacts while targeting one sponsored model at Stage 2; upstream fair-play text is stricter, so confirm any conflict with organizers. Never manually edit or transfer outputs across distinct harness code. Use actual evaluator exports, commit required files, and verify the exact SHA. No paid compute or API access is authorized.

Offline regression scripts live outside the candidate directory in the evidence kit. Do not copy analysis, historical results, fixtures or baseline code into the submitted harness.

## V13 change (not measured on PLE)

The opt-in `ARTIFACT_AUDIT=1` basic integrity pass inspects at most 16 confirmed write/edit paths inside the authorized task environment before each review, for at most 15 seconds with additional wrap-up reserve. It never executes artifacts, decompresses members, modifies files, scans input folders, or reads the benchmark grader. It detects missing/empty outputs, common text parse errors, ZIP package directory structure, and simple PDF/IFC boundary markers. Unknown and uninspected files are explicitly identified. This is not an engineering check or full output inventory; paths written by other tools may not appear. The gate does not credit the audit itself as independent agent model inspection.

Controlled synthetic tests passed 16/16 parser/boundary assertions, 20/20 V8 agent-loop checks with audit enabled and disabled, 22/22 previous regression checks, and a paired same-script malformed-JSON test (audit off: no flag; on: flag; no mutation). No real benchmark reward improvement is claimed. Keep V8 and V13 source identities separate and use the same model/judge/dataset/configuration for a genuine comparison.
