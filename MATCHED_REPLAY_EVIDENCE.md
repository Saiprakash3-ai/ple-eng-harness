# Same-input delivery checkpoint replay
V25 055decc010629f489e23be11f0a9d7317dbac174 and V28 33b2ec3489588a07ab59b25dadb373e3b9523749 were compared on identical synthetic streamed tool fragments. Both use the actual agent dispatch and real fixture filesystem plus a read-only gate probe.

| Case | V25 | V28 |
|---|---|---|
| Declare, write, reopen, verify | Pass | Pass |
| Write, declare, reopen, verify | Fail (unchanged since declaration) | Pass |
| Unchanged preexisting file | Fail | Fail |
| Unavailable first probe | Fail | Fail |

All eight replay arms wrote and reopened the same exact synthetic contents. V28 keeps the prior snapshot for the confirmed direct write and still requires final content change. These are controlled scripted tests, not model or benchmark rewards.

Live runs #73 and #74 are unmatched: V25 made six preliminary model requests and subsequently wrote and reread the exact file but failed the gate; V28 direct live fixture had two stop turns and no assembled calls. Neither establishes live end-to-end success, nor a change in score. The next diagnostic uses identical fixture directories and input hash on both revisions, same model version and digest, warm-reset before each trial, same runner and budget. This is one paired comparison; not a statistically reliable model estimate. No payment, protected data, scored run, or change to existing Kaggle entry.
