# V28 pre-write checkpoint recovery
## Measured motivating failure
Run 73, pinned local Llama 3.1 8B, V25, synthetic fixture only:
lean full schema SDK returned 3 valid call objects; full prompt timed out.
Short real tool loop produced the exact result and reread it, registered file mode,
but did not meet delivery verification. Long test correctly withheld.
The available report does not establish the exact registration timing or cause.
## Change
Prior to the first direct write/edit, record a bounded read-only snapshot of the
exact path. Reuse it only for a subsequently confirmed direct mutation and
explicit declaration of that same output. Capture at most 32 paths.
Retain strict existing output presence, changed-content, exact path, and
non-file mode rules. A shell-only mutation is not granted retrospective credit.
A missing/unavailable pre-write snapshot cannot be invented after mutation.
This is a structural checkpoint, never engineering validation or a score.
## Controlled validation
22/22 scripted actual agent-loop cases, including seven new positive and negative
late-declaration controls, passed. Four I/O groups, one lean prompt group, three
upload-review groups, 27 structural audit tests and four integration conditions
also passed (57 controlled cases/groups plus four integrations).
Four additional scripted stream fixture controls, including late declaration, passed.
No real dev task was run, no new score, no paid API.
A separate pinned live-model synthetic preflight reports category-only declaration
timing, exact path registration, and gate issues. V28 is experimental; do not
replace the existing Kaggle entry based on these tests.
