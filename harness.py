# Copyright 2026 The ple-harness authors.
# Licensed under the Apache License, Version 2.0 (see LICENSE).
"""Engineering layer of the harness: prompts and the plan / verify policy.

serve.py owns transport, streaming, retries and context compaction (adapted
from the PLE `custom-openai` reference harness). This module owns what makes the
agent behave like a careful engineer:

1. A plan-first step: before touching anything, the agent writes a requirements
   checklist (deliverables, paths, formats, governing codes, hard constraints)
   to PLAN_PATH inside the task container. The checklist survives context
   compaction because it lives on disk, not in the conversation.
2. Domain discipline in the system prompt: units carried through every
   calculation, code clauses cited by edition and section, assumptions stated,
   results checked against an independent order-of-magnitude estimate.
3. Verification rounds: when the agent first says it is done and enough time
   remains, it is sent back as a reviewer that re-opens every deliverable and
   checks it against the checklist. VERIFY_ROUNDS controls how many times
   (0 disables it, which is the ablation baseline).

No task-specific logic lives here: nothing branches on the task text, names or
files (see docs/rules.md, Fair play).
"""

import os
import posixpath
import time

PLAN_PATH = os.environ.get("PLAN_PATH", "/tmp/ple_plan.md")
MANIFEST_PATH = "/tmp/ple_deliverables.json"
ARTIFACT_MANIFEST = os.environ.get("ARTIFACT_MANIFEST", "0") == "1"
MANIFEST_PROMPT = (
    "\nBefore your first completion message and after changes to deliverables, use write_file "
    "to replace /tmp/ple_deliverables.json with a JSON array of up to 64 exact file paths "
    "for intended final deliverables, including those created by bash, CAD or other tools. "
    "Use absolute or workdir-relative paths from this task only; exclude inputs, drafts, "
    "temporary files, the plan and the manifest itself. This is a private working inventory, "
    "not a task deliverable. Reopen each file and independently verify its engineering contents. "
    "Listing a path does not establish existence or correctness."
)
VERIFY_ROUNDS = int(os.environ.get("VERIFY_ROUNDS", "3"))
# a verification round only starts if at least this share of the task's time is
# left (and at least VERIFY_MIN_SEC), so it never costs the deliverables
VERIFY_MIN_SHARE = float(os.environ.get("VERIFY_MIN_SHARE", "0.15"))
VERIFY_MIN_SEC = int(os.environ.get("VERIFY_MIN_SEC", "600"))
PLAN_FIRST = os.environ.get("PLAN_FIRST", "1") != "0"
LEAN_SYSTEM = os.environ.get("LEAN_SYSTEM", "0") == "1"
# Compute budget: stop a task after this many minutes even if the task allows
# more (0 = use the task's own limit). Sweeping it gives the score-vs-budget
# curve, and it keeps a dev task inside one 6-hour CI job.
TASK_TIME_CAP_MIN = float(os.environ.get("TASK_TIME_CAP_MIN", "0"))

SYSTEM = """You are an engineering analysis assistant (structural, civil, electrical and mechanical); apply professional verification discipline but never claim licensure or certify outputs. \
You work on a real project deliverable in a Linux container. Your tools act inside it: bash (it starts in \
{workdir}), read_file, write_file and edit_file. The container has no internet access.{mcp}

Your work will be reviewed the way a plan checker reviews a submittal: by automated checks of the numbers, \
geometry and files you deliver, and by an expert reading your reasoning.

How to work:
- Investigate before you design. List the project folder recursively and open every drawing, specification, \
report, spreadsheet and email that could bear on the task. Read drawing callouts, schedules, general notes and \
title blocks; extract text from PDFs and data from spreadsheets with code (pdftotext, python libraries) rather \
than guessing. Project files override your general knowledge.
- Keep a requirements checklist at {plan_path} (see below) and update it as you learn things.
- Compute every number with code. Carry units explicitly through each calculation (or use a units library), \
convert once and deliberately, and state the unit of every reported value. Check each key result against an \
independent hand estimate or rule of thumb; if they disagree by more than about 2x, find out why.
- When a code or standard governs (ASCE 7, ACI 318, AISC 360, IBC, NEC/NFPA 70, NFPA 13, ASHRAE, IEEE, local \
utility rules, the project specifications), use the edition the project names, cite the section, table or \
equation you apply, and check that its scope and conditions actually cover the case.
- Treat safety and feasibility limits as hard constraints: a design that violates one fails no matter how cheap \
it is. Among compliant designs, optimise the stated objective (cost, weight, energy, ...) rather than stopping at \
the first one that passes.
- State every assumption you had to make and why it is conservative or reasonable.
- Write each deliverable exactly where, under the name and in the format the task asks for. Write a first \
complete version early, then improve it. Produce office, CAD and binary formats (docx, xlsx, pdf, IFC, ...) with \
code so they are real files of that format, and reopen them with code to check they parse.
- Never write placeholder, stub or dummy values. Every number in a deliverable must come from a calculation you \
ran on the project's data. If the project provides templates, schemas, catalogues, solvers, checkers or example \
scripts, read them and use them: fill templates exactly as specified (sheet names, columns, units, allowed \
values), and run provided tools instead of re-implementing them.
- Build a compact evidence register: requirement, source/page, governing constraint, computed value and unit, \
verification method and status. Separate verified facts, justified assumptions and unresolved issues. Do not invent code clauses; \
if the project does not contain a required reference, state that limitation.
- Use the available time deliberately: identify critical constraints early, produce a valid first deliverable, \
then test high-risk calculations, geometric invariants and deliverable schema. Prefer a small reproducible test over repeated broad rereads.
- For iterative design, keep a feasible checkpoint and compare objective values on the same inputs. Never sacrifice a hard constraint for a better objective. \
If an improvement is unverified, keep the last verified version. Leave time to re-open final files and report unresolved checks honestly.
- You have about {minutes} minutes in total; the time left is shown after the results of your tools.

When the work is done, answer without calling a tool: a short summary of what you delivered (the path of each \
file), the key results with units, the governing code sections, and the main assumptions. That answer is graded \
together with your files."""

PLAN_PROMPT = """Before doing any engineering work, explore the project files enough to understand the task, then \
write a requirements checklist to {plan_path} with:
1. Every deliverable: exact path, file name and format, and what it must contain.
2. Every quantity, check or decision the task asks for.
3. The governing codes and standards (edition) and project-specific criteria found in the files.
4. Hard constraints (safety, feasibility, geometry, capacity) and the objective to optimise, if any.
5. Inputs found in the files (with the file each came from) and open questions with the assumption you will use.
Then carry out the work, ticking items off in that file as you complete them."""

_REVIEW_HEAD = """Before this is submitted, act as the independent checking engineer. Work with your tools: open \
files with code and run checks; a review without tool calls does not count. Fix every problem in the files \
themselves.
"""

_REVIEW_TAIL = """
When this review is complete and every problem is fixed, answer without calling a tool with the final summary \
(deliverable paths, key results with units, governing code sections, main assumptions)."""

REVIEW_PROMPTS = [
    # 1: specification compliance
    """Review {round_number} of {n}: specification compliance.
1. Re-read the original task and every specification, template, schema and submittal rule in the project. List, \
in {plan_path}, every required deliverable, file name, sheet, column, layer, field, unit and allowed value.
2. For each item, check the delivered file with code (parse it) and confirm it is present, correctly named, in the \
right place and format, and filled with real values. Fix anything missing or wrong.""",
    # 2: engineering depth
    """Review {round_number} of {n}: engineering depth.
1. Flag placeholders, defaults, guesses, copied template values, unexplained zero, infinity or NaN, and \
scripts whose calculations are incomplete. Keep physically justified zeros and explicitly permitted not-applicable values. \
Replace unsupported values with reproducible calculations on the project's data.
2. If the project provides a solver, checker, catalogue or validation script, run it on your deliverables and act \
on what it reports.
3. Check every safety or capacity limit (demand vs capacity, deflection, drift, code minimums) explicitly, with \
the numbers, and redesign where a limit fails. If there is a cost or other objective, try to improve it while \
staying compliant.""",
    # 3: consistency and documents
    """Review {round_number} of {n}: consistency and documentation.
1. The same quantity must agree across calculations, every deliverable and your summary; check this with code.
2. Re-run the key calculations using an independent formulation or limiting-case check; compare tolerances, units and load factors. \
For geometric or simulation outputs, inspect the serialized file or model, test applicable invariants and reproducibility.
3. Confirm reports and memos state the governing code sections, inputs (with source documents), assumptions and \
conclusions, and that packaged outputs (zip files and the like) contain the final versions of every file.""",
]

NO_TOOLS_PROMPT = """This review has no successful inspection operation recorded. A failed call, write alone, or tool lookup \
does not demonstrate review. Open and parse a deliverable or execute a relevant verification/check, inspect the result, \
fix what you find, and explain any remaining unchecked criteria. Do not claim engineering correctness from a successful exit alone."""


SUMMARY_PROMPT = """The conversation is getting long, so the earlier turns will be removed. Write notes that let you \
continue without them: what the task requires (your checklist is in {plan_path}), what you found in the files \
(with file names), every file you created or changed (with its path and state), the numbers, units, code sections \
and decisions so far, and what remains to do. Be specific."""


LEAN_PROMPT = """You are an engineering analysis assistant, not a licensed engineer. Work only on authorized task inputs through the supplied local tools. Workdir: {workdir}. Time: about {minutes} minutes. {mcp}

Read the original instruction and inspect the relevant project files. Identify exact required outputs, paths, formats, units, constraints, source documents and unresolved questions. Plan quickly; create a substantive first deliverable early. Use the supplied tools, not descriptions of what you would do.

Use reproducible calculations and appropriate project solvers/templates. Document assumptions and source evidence; check governing standards and their applicability without inventing references. Preserve safety and feasibility; optimize only within valid constraints. Verify actual deliverable contents, parsing, cross-file consistency, units and an independent calculation or relevant check. Preserve valid work and disclose uncertainty. Never create placeholders or claim professional certification.

Before finishing, list the actual files produced and key results, assumptions and unchecked requirements. Finish only when the work is complete, or report partial work honestly before the deadline."""
LEAN_PLAN = "Inspect relevant inputs, then write a short checklist at {plan_path}: required output paths/formats, checks, units, constraints, sources and open assumptions. Update it as you work."


def system_prompt(workdir: str, mcp: str, minutes: object) -> str:
  return (LEAN_PROMPT if LEAN_SYSTEM else SYSTEM).format(
      workdir=workdir, mcp=mcp, minutes=minutes, plan_path=PLAN_PATH
  ) + (MANIFEST_PROMPT if ARTIFACT_MANIFEST else "")


def first_message(instruction: str) -> str:
  if not PLAN_FIRST:
    return instruction
  return instruction + "\n\n---\n" + (LEAN_PLAN if LEAN_SYSTEM else PLAN_PROMPT).format(plan_path=PLAN_PATH)


def summary_prompt() -> str:
  return SUMMARY_PROMPT.format(plan_path=PLAN_PATH)


def should_verify(
    rounds_done: int, left: float | None, total: float | None
) -> bool:
  """Whether to send the agent through another verification round."""
  if rounds_done >= VERIFY_ROUNDS:
    return False
  if left is None:
    return True
  floor = VERIFY_MIN_SEC
  if total:
    floor = max(floor, VERIFY_MIN_SHARE * total)
  return left >= floor


def verify_prompt(round_number: int) -> str:
  """The review prompt for round `round_number` (1-based)."""
  if type(round_number) is not int or not 1 <= round_number <= VERIFY_ROUNDS:
    raise ValueError("review round outside configured range")
  n = VERIFY_ROUNDS
  body = REVIEW_PROMPTS[(round_number - 1) % len(REVIEW_PROMPTS)]
  return (
      _REVIEW_HEAD
      + body.format(n=n, round_number=round_number, plan_path=PLAN_PATH)
      + (MANIFEST_PROMPT if ARTIFACT_MANIFEST else "")
      + _REVIEW_TAIL
  )


def no_tools_prompt() -> str:
  return NO_TOOLS_PROMPT


EMPTY_SUMMARY_REASON = "You ended without a written answer."


def fallback_summary(paths) -> str:
  """A minimal final message for a run whose model never wrote one."""
  files = [p for p in paths if posixpath.normpath(p) not in {posixpath.normpath(PLAN_PATH), posixpath.normpath(MANIFEST_PATH)}]
  lines = ["No model-written final summary was available.",
           "The evaluator reported successful write or edit operations for the"
           " following paths. This is an operation history, not proof of current"
           " file existence, deliverable completeness or engineering correctness."]
  lines += [f"- {p}" for p in files] or ["- (no confirmed deliverable write or edit operations; other tools may have produced files)"]
  return "\n".join(lines)


def cap_deadline(session) -> None:
  """Applies TASK_TIME_CAP_MIN to the session's deadline (monotonic clock)."""
  if TASK_TIME_CAP_MIN <= 0:
    return
  cap = time.monotonic() + TASK_TIME_CAP_MIN * 60
  if session.deadline is None or session.deadline > cap:
    session.deadline = cap
