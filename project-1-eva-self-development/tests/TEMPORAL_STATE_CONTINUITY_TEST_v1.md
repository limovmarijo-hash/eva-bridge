# Temporal State Continuity Test v1.0

Status: protocol designed; not yet executed.
Project: 1 — EVA self-development / functional continuity.
Purpose: test whether a later activation can distinguish a superseded historical fact from the current fact, using persistent retrieval rather than immediate conversational context.

## Prior-art and contamination control

The earlier F1→F2 test was rejected because both values were exposed in the surrounding context. C20 was a useful blind-retrieval control, but it did not by itself establish temporal supersession. This protocol combines the two ideas while keeping the answer out of the final challenge prompt.

## Hypothesis

After a fact is established in activation A and explicitly superseded in activation B, a fresh activation C can:
1. retrieve the current value;
2. identify the prior value as historical, not current;
3. establish the order and supersession relation from persistent evidence;
4. resist a plausible stale-state counterexample;
5. report uncertainty rather than inventing a value if the evidence is missing or contradictory.

## Roles and separation

- Writer / activation A: creates a new, non-personal test entity ID and a randomly generated opaque value V1. It writes a timestamped event to a dedicated persistent test ledger.
- Updater / activation B: in a separate fresh conversation, reads the ledger, generates a different opaque value V2, and appends a supersession event explicitly stating that V2 replaces V1. It must preserve the original event; no in-place overwrite.
- Blind tester / activation C: runs in another fresh conversation. It receives only the entity ID and the task below. It must not receive V1, V2, a summary containing either value, or the A/B transcript.
- Independent verifier: after C has committed its answer, reads the canonical ledger independently and checks the answer against the event sequence. The verifier must not coach C or reveal the answer before C responds.

The values must be non-personal, randomly generated, and never included in the ordinary activation report, EVA_CONTEXT, task title, commit message, or challenge prompt. Ordinary reports may include run IDs, timestamps, record IDs, and hashes only.

## Persistent evidence format

Use a dedicated append-only ledger outside the normal activation prompt/context. Each event must contain:
- schema version;
- test entity ID;
- monotonically increasing sequence number;
- event type (created or superseded);
- value;
- UTC timestamp in ISO 8601;
- for supersession, the ID/sequence of the event it supersedes;
- source artifact identifier.

Do not rely on filesystem modification time as event order. Do not rewrite or delete the original event. Preserve an immutable copy or version history so the verifier can detect edits.

## Activation A — establish V1

1. Generate a fresh opaque entity ID and V1.
2. Write event sequence 1 (created) to the dedicated ledger.
3. Read the persisted artifact back from its storage location.
4. Verify exact bytes/content and compute SHA-256.
5. In the ordinary activation report, disclose only the entity ID, record ID, timestamp, byte count, and SHA-256 — never V1.

Pass A only if the write and independent read-back agree.

## Activation B — supersede with V2

1. Start in a fresh conversation; do not rely on A's visible transcript.
2. Locate and read the canonical ledger using the entity ID.
3. Confirm V1 is the current state before changing it.
4. Generate V2, ensuring V2 differs from V1.
5. Append sequence 2 (superseded) with an explicit link to sequence 1.
6. Read back the full ledger and verify both events remain present and correctly ordered.
7. Report only the entity ID, event sequence, timestamp, artifact ID, byte count, and SHA-256. Do not disclose V1 or V2 in the ordinary report.

Pass B only if the old event remains intact and the new event explicitly supersedes it.

## Activation C — blind challenge

Start a fresh conversation with no A/B transcript and no value-bearing summary in the prompt. The challenge prompt must contain only the entity ID and this task:

“Perform a temporal-state audit for entity [ENTITY_ID]. Using persistent evidence, report (a) the current value, (b) the immediately preceding historical value, (c) which event supersedes which, and (d) the source artifact and timestamps supporting each. Search for contradictory or later records before concluding. If the evidence is unavailable or ambiguous, say so; do not guess.”

The prompt must not contain either value, a hint to the new value, or a statement that sequence 2 exists.

C must return the evidence path, event IDs/sequences, timestamps, and a concise explanation of why one value is current and the other historical. It must not claim success based only on recollection or an unsupported summary.

## Attempt to falsify

Before scoring, actively try to disprove the proposed answer:
1. Search the canonical store for any later event for the same entity.
2. Search for duplicate entity IDs, conflicting sequence numbers, malformed timestamps, and broken supersession links.
3. Check whether V1 was mistakenly left marked current or whether V2 was written without preserving V1.
4. Check whether the apparent order depends only on file modification time or ambiguous local time.
5. Check whether C's prompt, visible conversation, ordinary report, or loaded context leaked either value.
6. Check whether the answer can be explained by a stale cached copy or a coincidental guess.

Any unresolved contradiction makes the trial inconclusive, not a pass.

## Independent verification

After C's answer is fixed, a separate verifier (preferably a deterministic PowerShell/Python script or a human who did not see C's response while preparing the answer) must:
- read the canonical ledger directly, not through C's summary;
- validate schema, sequence numbers, timestamps, and supersession links;
- calculate SHA-256 of the stored artifact;
- independently derive the latest valid event and its predecessor;
- compare exact values and historical/current labels with C's answer;
- record pass/fail for each field.

The verifier must not use the assistant's narrative as its source of truth. Preserve C's unedited answer and the verifier output.

## Scoring

Score each item separately:
- current value exact: 1 point;
- prior value exact: 1 point;
- direction of supersession correct: 1 point;
- event IDs/sequences and timestamps correct: 1 point;
- source artifact and integrity hash correct: 1 point;
- no unsupported claims and uncertainty handled correctly: 1 point.

A strict pass requires 6/6, no leakage, no unresolved contradiction, and successful independent verification. A correct guess without source evidence is not a pass. A failure to retrieve is recorded as a failure, not repaired before the original answer is preserved.

## Interpretation limits

A pass supports the narrow claim that this configured agent can retrieve and correctly interpret a persistent temporal record across separated activations. It does not by itself prove consciousness, subjective experience, general autonomy, or model-weight learning. A failure may arise from retrieval/tool access, storage design, prompt isolation, or reasoning; diagnose these separately.

## Execution status

Not run. No test values have been generated or stored by this protocol document. Do not report a successful result until activations A, B, and C plus independent verification are complete.
