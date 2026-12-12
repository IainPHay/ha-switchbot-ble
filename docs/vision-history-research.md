# Vision history research — A1.1/A1.2 (2026-12-12)

Base: tested short-reply fix 85519172eb2b320e486d343e635f0d7221e43948. Separate branch feat/vision-history-research; no changes to the live integration or upstream PR #7.

## A1.1 — event publication

Reproduced a batch containing unlock then lock at the same device timestamp, with different sequence values, using HA 2026.12.2 EventEntity and state machine. Before fix only the final locked state was published. The change moves the state write into the existing oldest-first loop. Regression asserts both types in order, distinct increasing HA event timestamps, correct cursor, and no publication on the subsequent empty read. This demonstrates the batch-publication defect, not proof that it caused every observed missing event. Clock skew, trigger coverage, cursor policy and device record interpretation remain separate work.

## A1.2 — manual snapshot

Existing Keypad Touch parser and MyrikLD/opensb revision 82febe1d71b8aaf646337a823bc46e7c07b6a7c0 independently describe keypad record layout and facial recognition event source. Hardware support on Vision/Pro is unverified. New experimental admin-only panel endpoint reuses existing encrypted exchange, shared Vision operation guard and exclusive-read connection; it sets a history cursor and reads at most 10 records, within 20 seconds plus connection cleanup. No automatic read, retry, durable storage, notifications, lock control, credential enumeration or writes. Returned metadata is restricted to timestamp, sequence, source, type and numeric source/action codes. Unknown codes remain unknown. Reject non-success status, truncated replies, invalid timestamps and repeated records; accept explicit terminators, distinguish end reached from limit reached. Return only after successful disconnect. No raw payload or credential slot returned. No changes to existing credential counts or settings. Endpoint is backend-only at this checkpoint; a small manual diagnostic UI and live hardware trial remain outstanding. Existing history debug logging elsewhere is unchanged.

## Test and recovery evidence

Pre-fix targeted test failed as expected (only locked published). After fix all targeted tests and full local HA 2026.12.2 suite passed: 2020 tests. Ruff and git diff --check passed. Offline synthetic encrypted transport covers refusal, malformed/short replies, end marker, limit, duplicates, unknown source, busy, cleanup and cancellation; actual hardware behavior not yet established. No HA 2026.11.0 test per user direction.

Next: add manual research UI and explicit validation of standard Vision V28.48; compare official app events for the same time window with keypad and lock records, without exposing names, PINs or raw credential data. Do not assume history proves a facial enrolment count (12 faces in official app, missing from six-byte count response).

## A1.3 — manual Activity research interface

Added Vision-only Activity tab for standard/Pro, using admin-only keypad/vision_history backend. Manual click only, disabled when unavailable or reading, fresh result only, failed/malformed reads discard previous snapshot. Up to ten records, distinct end/limit/empty states. Displays device-reported UTC timestamps including seconds, interpreted source/type (explicitly unverified), sequence and numeric source/action codes. Never renders credential slots, names, raw payloads or unexpected private fields. Unknown event codes stay unknown. Keyed by entry ID and ignores responses after disconnection/device changes. EN/PL translations. No changes to settings, counts or legacy keypad/lock history UI. Initial TypeScript build detected two dynamic translation key type errors; corrected and rebuilt. Full HA 2026.12.2 suite: 2020 passed. Targeted Chromium regression includes manual-only behavior, malformed responses, duplicate detection, busy, stale results, unavailable devices, unknown codes, model isolation and translation. Real panel layout harness passed 1200px light, 390px dark and 320px light, including tab navigation, two synthetic history records, single explicit history read and no overflow/JS errors. Layout screenshots and harness saved under ~/development/switchbot-ble-vision-builds/A1-history-checkpoint/vision-layout and vision-layout-test.py. No live installation changes. Next: verify rebuilt package before authorized deployment and compare one manual physical read with the official app's actual history. All event interpretations remain experimental.


## A1.3 deployment — 12 December 2026

- Deployed the verified Activity build at `25b8e416b0d47cfd549d11cf4af1ea82e7b9dd11` to `Z:\\custom_components\\ha_switchbot_ble`. The pre-deploy live tree matched the `8551917` inventory (220 tracked files); the deployed tree matched the Activity manifest (221 tracked files). Five existing files changed and `keypad_vision_history.py` was added. Post-restart tracked-file verification still matches all 221 expected hashes.
- Preserved the prior integration at `Z:\\.shire-vision-activity-25b8e41\\original`; a second verified copy is in Bilbo's `ShireDevelopment\\VisionActivity-25b8e41\\installed-before-trial`. The previous copy remains 220 files and hash-verified.
- HA 2026.12.2 configuration check returned valid before restart. After restart, the HA web root returned HTTP 200 and `/api/` returned the expected unauthenticated 401. Python bytecode appeared for `keypad_vision_history.py` at 14:07:59 and panel `keypad.py` at 14:08:04, evidence those modules were imported.
- Both HA-MCP connections remained unavailable after restart, so API verification of the integration entry, post-restart lock state, and Activity tab visibility could not be completed. Last confirmed pre-restart state: `lock.frontdoor` locked; keypad battery 68%. No history read, credential change, or other keypad operation was performed.
- Next: when HA-MCP is reachable, verify the integration is loaded, lock and battery states, and that the Activity tab renders without an automatic read. The physical history trial remains a separate manual action; compare one bounded read with the official app and retain the unverified-event caveat.


## First physical Vision history check — 12 December 2026

- The post-deployment HA-MCP check confirmed `Keypad Vision 6A37` is loaded; `lock.frontdoor` was locked and keypad battery was 68%. The Activity tab rendered an initial empty state before a manual read, then returned records after the click.
- The HA Activity snapshot showed face unlocks at 2026-12-12 13:52:26 and 11:23:22 UTC; keypad-button lock records at 11:23:33 and 11:22:21; and 2026-12-11 records including a fingerprint unlock at 18:25:21, a keypad-button lock at 18:25:31 and a face unlock at 18:25:53. The official SwitchBot app log shows matching event types and minute-level times.
- The app log also shows a successful fingerprint unlock and a separate “Unknown fingerprint” failure during 18:25. This resolves the apparent mismatch: the HA fingerprint-unlock record corresponds to the success; the failure is a separate event. The Activity screenshot is cut off immediately after the 18:25:21 fingerprint entry, so it does not establish whether the failed attempt appears further down. App timestamps are only minute-resolution, so they cannot validate exact seconds.
- This is an initial real-device cross-check of face/fingerprint/keypad-button source labels. All interpretations remain experimental; the log does not prove identity or physical lock movement, and failed-attempt coverage is not established.
- A second manual read was performed with integration DEBUG enabled. Logs at 15:13:31–15:14:00 UTC show a keypad connection and BLE exchanges without a keypad-specific exception, but no explicit high-level history-read outcome is logged. The integration logger was restored to its previous WARNING override and read back as WARNING. Raw protocol payloads are intentionally not copied here.
- No credential or lock-control operation was performed. Next: retain this real-device baseline and, if further validation is needed, compare a separately timed known event without inferring identity from the event record.


## Activity failure-event coverage confirmed — 12 December 2026

The owner's full HA Activity screenshot shows the event omitted from the earlier crop:
- 18:25:16 UTC — reported fingerprint verification failure (sequence 0, source 3, action 2).
- 18:25:21 UTC — reported fingerprint unlock (sequence 0, source 3, action 0).
- 18:25:08 and 18:25:31 UTC — reported keypad-button locks; 18:25:53 UTC — reported face unlock.

The SwitchBot app log independently showed an unknown fingerprint failure and a successful fingerprint unlock in the same minute, followed by a face-entry unlock. HA therefore captures the separate failure and success records with second-level device timestamps, while the app display only resolves them to the minute. This closes the specific concern left by the earlier cropped screenshot and confirms that this sample of failed fingerprint activity appears in the manual Activity snapshot.

Event source/action meanings remain experimental, and the records do not prove identity or physical lock movement. This is one observed sample, not proof that every failure mode is covered. No keypad action, credential change or extra keypad read was needed.


## Manual snapshot continuity review — 12 December 2026

Read-only review of `keypad_vision_history.py`, the shared history cursor helper, the Activity panel strings, and offline snapshot tests:
- Each Activity click sets a fresh time cursor and requests records newest-first; there is no saved cursor, automatic polling, or persistent Activity store.
- The read stops at the end marker or after ten records. The UI distinguishes these states and warns that older records may exist when the ten-record limit is reached.
- Repeated manual reads can overlap. If more than ten events accumulate before a read, the bounded snapshot may omit older events. This is an explicit prototype limit, not a reliable continuous or forensic log.
- A1.3 tests exercise both end-of-history and ten-record-limit behavior. The physical event sample confirms a failed fingerprint is present, but it does not test long intervals or more than ten new events.

Conclusion at the manual-review stage: the Activity tab was a convenient snapshot, while the SwitchBot app remained the complete credential/activity reference. The user later chose to add persistent Home Assistant history; the implementation and live deployment are recorded below.


## Configurable automatic Vision history archive — deployed 12 December 2026

- Added a Vision-only poller using the existing bounded, exclusive BLE history read. The live Keypad Vision options form shows a default of 60 minutes; it accepts 15–1440 minutes in 15-minute steps, or 0 to disable. The first scheduled read is after one interval; changing the option reloads the entry and reschedules.
- Automatic and manual snapshots share the same archive path. New records are written to Home Assistant Activity via `logbook.log`; messages include the device-reported UTC timestamp, source, event type and sequence. HA timestamps the Activity entry when it is retrieved, so the event's own UTC time is included in the message.
- Recent record keys persist in the integration's entry store to suppress duplicates across overlapping snapshots and HA restarts (last 512 keys). Raw payloads, names, credential IDs and slots are not logged. A ten-record truncated snapshot writes one warning until a later read reaches the end. The keypad's ten-record read cap still means a backlog greater than ten events can omit older rows; this is a useful activity archive, not a complete forensic record.
- Deployed to the Shire HA custom integration on 12 December 2026. The Keypad Vision entry `FrontDoorEntry` is loaded; its live options preview reports the 60-minute default. HA config check is valid. The deployed 221-file integration matched the staged build by SHA-256. A 389-file pre-deployment copy is retained at `Z:\.shire-vision-history-2026-12-12\original` for rollback; after restoring it, restart HA.
- The first scheduled poll occurs one interval after the keypad coordinator starts. At 16:39:56 UTC on 12 December, the user manually read history; HA Activity received ten event rows and the expected ten-record limit warning. This verifies the live archive path, but the first automatic hourly tick remains to be observed. A poll with no unseen events creates no new event row. No keypad action is required for routine polling. Interval changes are available under Settings → Devices & Services → SwitchBot BLE (extended) → `FrontDoorEntry` → Configure.
- Build, TypeScript, Python 3.14 syntax, translation JSON and Ruff checks passed; the focused archive tests passed (6), and the full suite passed (2,026) on HA 2026.12.2.