# TraceLedger: source-bound calculation checks

## Original contribution to this repository

A final number can be numerically correct while citing the wrong source,
using the wrong physical unit, or omitting a required check. TraceLedger is
an isolated proof of concept for detecting those failures. It recomputes
ordinary rectangular room area, wall coverage, and nonhazardous rectangular
storage volume from an independently trusted synthetic input snapshot.
It checks the snapshot hash, individual requirement hashes, exact expected
IDs, formula names, units, and a fixture-defined Decimal tolerance. No
arbitrary formulas, model calls, gated PLE tasks, or safety-critical
engineering assessment are included.

```
independent synthetic snapshot   +   synthetic candidate claims
                 |                              |
                 +----- TraceLedger check ------+
                             |
            complete, consistent receipt or bounded rejection
```

## Matched controlled experiment

All 18 predetermined cases derive from the same benign synthetic fixture.
They include 3 valid examples and 15 intentionally corrupted examples.
The numeric-only control recomputes the same values from the same input
but deliberately ignores units, source hashes, extras and duplicates.
It is an ablation of verification, not the competition baseline.

| Observed outcome | Numeric-only control | TraceLedger |
|---|---:|---:|
| Valid accepted | 3/3 | 3/3 |
| Invalid rejected | 6/15 | 15/15 |
| Invalid accepted | 9/15 | 0/15 |
| All decisions correct | 9/18 | 18/18 |

Seven unittest groups pass, including a real subprocess using local
synthetic files and checking success, unit mismatch, and size rejection.
This is a deliberately constructed failure suite and cannot establish
real-world accuracy, a statistical generalization, or a PLE score gain.

## Reproduce

Python 3.12, standard library only, offline:
```
python -B -m unittest -v test_traceledger test_cli_disk
python -B -c 'from test_traceledger import metrics; print(metrics())'
```

## Limitations and status

The trusted snapshot must be independent of the candidate. A hash cannot
establish authenticity if both the snapshot and digest come from an
untrusted source. The three fixed arithmetic helpers and their synthetic
tolerance policy are not building design or professional engineering
validation. Do not apply this toy to safety-critical or weapon-related work.
The component is not deployed into any evaluation harness. No live model
calls, competition data, new benchmark results, or changes to existing
Kaggle submission. No spend. No claim of global novelty or first place.
