# Project 2 — cycle 212: require complete typed snapshot identity evidence

## Finding
The cycle 211 integrity predicate required actual integer snapshot depth values, but accepted a depth record with missing or malformed identity metadata. The replay report records each snapshot's exchange timestamp (`ts`), cross timestamp (`cts`) and update ID (`update_id`); these fields are necessary to identify the evidence being accepted.

## Change
Every snapshot depth record must contain positive actual integers for `ts`, `cts` and `update_id`, in addition to the existing integer 200-level bid/ask depth requirements. Boolean, float, string, zero and missing values fail closed. Existing report cardinality, CRC, comparison and integrity-counter gates remain unchanged.

## Regression
Synthetic tests cover each identity field with missing, boolean, float, string and zero values, plus a valid report. The cycle 211 valid fixture is updated to include the complete snapshot identity metadata.

## Scope and safety
Historical/PAPER-only. No strategy, live orders, credentials, paid data, new dependencies or local runtime changes. No exchange archive or pre-registered holdout data is downloaded or inspected. Draft/unmerged; stacked on Project 2 cycle 211 (#692), not main. No merge to main.

Exact-head CI is required on Python 3.10–3.14 and Windows.
