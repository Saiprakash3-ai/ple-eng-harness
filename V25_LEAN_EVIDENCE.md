# Lean initial prompt experiment (candidate only)
V23 historical candidate remains intact. A prior full-prompt live Ollama agent
failed 0/2 synthetic file controls, while a minimal inert lookup succeeded on
all five tested endpoint modes. This motivates a compact system and plan prompt,
not a claim of the underlying cause. Retains the original task instruction,
actual tool schema, delivery gate, evidence discipline, safety, honest partial
completion, audit and verification. Lean mode is an explicit config option.

Controlled software validation: initial prompt and policy check, 3 V23 test
groups, 15 delivery-loop tests, 27 artifact checks and four integration
conditions passed. Compact initial message chars 5767 -> 2542 on one synthetic
instruction. This measures text length only, not token/score improvement.

The live synthetic experiment separates prompt (full/lean), schema (full/single
declaration), and SDK versus raw SSE. It creates no real PLE artifacts and never
executes tool-shaped prose. The actual file-loop follow-up runs only if the
lean full-schema SDK produces a valid structured call, and the longer fixture
only after the short passes. A successful synthetic control is not engineering
performance. No score increase or verified submission yet.
