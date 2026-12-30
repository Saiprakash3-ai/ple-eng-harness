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

## Precision contract follow-up (2026-12-30)

A source review found a genuine V1 representation bug on a benign exact-volume
fixture: the trusted dimensions permit a product with 11 fractional places,
while the old claim grammar permitted only nine. Both the exact and rounded
answers were rejected at zero tolerance. The original 18-case result was
correct for its selected fixture set but did not cover this case.

The repair keeps trusted input/tolerance fields at their original decimal
bounds and permits up to 25 integer and 36 fractional places for reported
quantities. A bounded length can have 9 input fractional places plus 3 from
millimeter conversion; three lengths can therefore yield 36 fractional
places in cubic meters. The existing maximum length yields at most 25 integer
digits in cubic millimeters. The fixed arithmetic stays exact under the
existing 90-digit decimal precision. Unsupported formulas and unsafe uses
remain outside scope.

A second, independently constructed **19-case synthetic suite** uses a
rational-arithmetic oracle rather than the implementation's Decimal path.
It contains 8 valid and 11 deliberately corrupted cases. The stronger
control checks independently calculated quantities, exact ID sets, units,
formulas and tolerances, but not source hashes.

| Result, new suite only | V1 observed | Stronger control | Precision repair |
|---|---:|---:|---:|
| Valid accepted | 3/8 | 8/8 | 8/8 |
| Invalid rejected | 11/11 | 6/11 | 11/11 |
| Correct decisions | 14/19 | 14/19 | 19/19 |

The V1 baseline was the exact source in commit
`54baaa2c377b80c246a5ffb9846f9433eb227dc7`, run locally against the new
cases. Five valid fixtures changed from false rejection to acceptance.
All original 18 cases still classify correctly. Twelve unittest groups,
including actual disk CLI checks, passed without skips. Reproduce:

```
python -B -m unittest -v test_traceledger test_cli_disk test_precision_contract
python -B -c 'from test_precision_contract import metrics; print(metrics())'
```

The cases were intentionally constructed to exercise the precision and
trace boundary. They are not random samples or unseen PLE tasks. This
remains an offline arithmetic prototype, not a real competition score,
engineering standard or claim of overall model performance.
