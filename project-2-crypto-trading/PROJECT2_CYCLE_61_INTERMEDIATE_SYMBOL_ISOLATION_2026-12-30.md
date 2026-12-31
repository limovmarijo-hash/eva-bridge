# Project 2 — cycle 61: prove intermediate symbol isolation

## Finding

Cycle 60 added rejection of foreign or unidentified book symbols before replay application. Its two new regressions place the trade after the invalid event and after a later valid BTC event, so they prove final-state cleanliness but do not directly observe the book used by a trade between those events.

## Isolated test-only follow-up

Add a regression that places a BTC buy trade after the invalid 1.100s book event and before the next valid BTC event. The invalid event contains an ask at 99; the trade price is 99. If the event is incorrectly applied, the trade observation falsely reports that price in the opposite book and at/beyond the best opposite price. Correct behavior leaves the preceding valid ask at 101, so all three counters remain zero.

Exercise both an ETHUSDT event and an event with no symbol. Assert the event is counted as invalid, the valid stream still reaches and matches its final snapshot, and the overall audit remains REVIEW_REQUIRED.

## Scope

Test-only. No production code, strategy, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft/unmerged; no merge to main.

## Verification gate

Run exact-head tests on Windows and Python 3.10–3.14. Confirm the new regression fails against the cycle-59 implementation and passes with cycle-60's symbol guard. Historical archive results remain separate from this focused regression.
