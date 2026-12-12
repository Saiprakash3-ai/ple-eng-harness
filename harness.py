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
import time

PLAN_PATH = os.environ.get("PLAN_PATH", "/tmp/ple_plan.md")
VERIFY_ROUNDS = int(os.environ.get("VERIFY_ROUNDS", "1"))
# a verification round only starts if at least this share of the task's time is
# left (and at least VERIFY_MIN_SEC), so it never costs the deliverables
VERIFY_MIN_SHARE = float(os.environ.get("VERIFY_MIN_SHARE", "0.15"))
VERIFY_MIN_SEC = int(os.environ.get("VERIFY_MIN_SEC", "600"))
PLAN_FIRST = os.environ.get("PLAN_FIRST", "1") != "0"
# Compute budget: stop a task after this many minutes even if the task allows
# more (0 = use the task's own limit). Sweeping it gives the score-vs-budget
# curve, and it keeps a dev task inside one 6-hour CI job.
TASK_TIME_CAP_MIN = float(os.environ.get("TASK_TIME_CAP_MIN", "0"))

SYSTEM = """You are a senior licensed professional engineer (structural, civil, electrical and mechanical) \
working on a real project deliverable in a Linux container. Your tools act inside it: bash (it starts in \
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
- Do not stop early. Long tasks are expected; use the time to verify.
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

VERIFY_PROMPT = """Before this is submitted, act as the independent checking engineer.
1. Re-read the original task and {plan_path}. For every requirement, confirm the deliverable that satisfies it \
exists at the exact path and in the exact format asked for; open each file with code and confirm it parses and is \
complete (no placeholders, TODOs, empty sections or truncated tables).
2. Re-run or spot-check the key calculations: units, unit conversions, load combinations / factors, the code \
clause applied and its applicability limits, and the order of magnitude of each result.
3. Check consistency: the same value must agree between your calculations, every deliverable and your summary.
4. Check every hard constraint is met; if the task has an objective, look for a clearly better compliant design.
Fix every problem you find in the files themselves. Then answer, without calling a tool, with the final summary \
(deliverable paths, key results with units, governing code sections, main assumptions)."""

SUMMARY_PROMPT = """The conversation is getting long, so the earlier turns will be removed. Write notes that let you \
continue without them: what the task requires (your checklist is in {plan_path}), what you found in the files \
(with file names), every file you created or changed (with its path and state), the numbers, units, code sections \
and decisions so far, and what remains to do. Be specific."""


def system_prompt(workdir: str, mcp: str, minutes: object) -> str:
  return SYSTEM.format(
      workdir=workdir, mcp=mcp, minutes=minutes, plan_path=PLAN_PATH
  )


def first_message(instruction: str) -> str:
  if not PLAN_FIRST:
    return instruction
  return instruction + "\n\n---\n" + PLAN_PROMPT.format(plan_path=PLAN_PATH)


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


def verify_prompt() -> str:
  return VERIFY_PROMPT.format(plan_path=PLAN_PATH)


def cap_deadline(session) -> None:
  """Applies TASK_TIME_CAP_MIN to the session's deadline (monotonic clock)."""
  if TASK_TIME_CAP_MIN <= 0:
    return
  cap = time.monotonic() + TASK_TIME_CAP_MIN * 60
  if session.deadline is None or session.deadline > cap:
    session.deadline = cap
