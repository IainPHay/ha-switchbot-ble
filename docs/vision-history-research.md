# Vision history research — A1.1/A1.2 (2026-12-12)

Base: tested short-reply fix 85519172eb2b320e486d343e635f0d7221e43948. Separate branch feat/vision-history-research; no changes to the live integration or upstream PR #7.

## A1.1 — event publication

Reproduced a batch containing unlock then lock at the same device timestamp, with different sequence values, using HA 2026.12.2 EventEntity and state machine. Before fix only the final locked state was published. The change moves the state write into the existing oldest-first loop. Regression asserts both types in order, distinct increasing HA event timestamps, correct cursor, and no publication on the subsequent empty read. This demonstrates the batch-publication defect, not proof that it caused every observed missing event. Clock skew, trigger coverage, cursor policy and device record interpretation remain separate work.

## A1.2 — manual snapshot

Existing Keypad Touch parser and MyrikLD/opensb revision 82febe1d71b8aaf646337a823bc46e7c07b6a7c0 independently describe keypad record layout and facial recognition event source. Hardware support on Vision/Pro is unverified. New experimental admin-only panel endpoint reuses existing encrypted exchange, shared Vision operation guard and exclusive-read connection; it sets a history cursor and reads at most 10 records, within 20 seconds plus connection cleanup. No automatic read, retry, durable storage, notifications, lock control, credential enumeration or writes. Returned metadata is restricted to timestamp, sequence, source, type and numeric source/action codes. Unknown codes remain unknown. Reject non-success status, truncated replies, invalid timestamps and repeated records; accept explicit terminators, distinguish end reached from limit reached. Return only after successful disconnect. No raw payload or credential slot returned. No changes to existing credential counts or settings. Endpoint is backend-only at this checkpoint; a small manual diagnostic UI and live hardware trial remain outstanding. Existing history debug logging elsewhere is unchanged.

## Test and recovery evidence

Pre-fix targeted test failed as expected (only locked published). After fix all targeted tests and full local HA 2026.12.2 suite passed: 2020 tests. Ruff and git diff --check passed. Offline synthetic encrypted transport covers refusal, malformed/short replies, end marker, limit, duplicates, unknown source, busy, cleanup and cancellation; actual hardware behavior not yet established. No HA 2026.11.0 test per user direction.

Next: add manual research UI and explicit validation of standard Vision V28.48; compare official app events for the same time window with keypad and lock records, without exposing names, PINs or raw credential data. Do not assume history proves a facial enrolment count (12 faces in official app, missing from six-byte count response).
