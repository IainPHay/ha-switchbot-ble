# B5 / C1 checkpoint — 12 December 2026

Production remains 3065e60 (upstream PR #7); the bridge is out of scope.
Development branch feat/vision-settings-panel was local dd88524 before C1.
Archive backup of all eight changed source/test blobs of dd88524 is
https://github.com/IainPHay/ha-switchbot-ble/tree/archive/b5-source-dd88524
(commit 9be2ae9aa05b426216f235365f94e4014fbb7e3e). Source-only, rebuild required.

## Inventory prototype

A dedicated Credentials tab uses admin-only keypad/vision_counts through the
existing panel entry_command wrapper. Only Vision models are accepted. One
explicit bounded encrypted count read is attempted using the same exclusive
transport and settings-operation guard. No retries, polling, device state
writes, credential slots, names, emergency credential details, or persisted
inventory. Counts are returned after successful cleanup. Standard Vision
shows four categories; Pro adds palms. The standard layout is a hypothesis
based on the Pro reference and requires hardware validation. Invalid replies,
unexpected model layout and counters above 100 fail closed; 255 is not zero.
No deletion or enrolment functionality. No guessing of identities, slot IDs,
validity or access rules; keypad counts are not individual inventory.

## Evidence

- Official BLE repo: OpenWonderLabs/SwitchBotAPI-BLE latest,
  tree d24982611f3c2a495f49fcd86191c08b6bf52fa9,
  devicetypes/keypad.md blob 0c599360063cd3a825d824539a82e6c750f9889c:
  advertisements, not credential-management commands.
- Community reference Aggro600/SwitchBot-Keypad-Manager revision
  c28f97c81dd11d2c4e5f496076fa87413cdb0c2f (tree/ref observed in connector);
  docs/PROTOCOL.md blob e16e74f8d41b17f81c40d266ba125a65ff951c7c,
  keypad.py blob af68d2b1391f091789d23e9635fa20aed6f837cc. MIT.
  Counts verified by reference author on Pro; existing credential enumeration
  not supported there. NFC empty-slot deletion can corrupt the counter;
  do not implement destructive discovery. No bridge included.
- Official model comparison:
  https://support.switch-bot.com/hc/en-us/articles/6438523522839-Differences-Between-SwitchBot-Keypad-Products
  confirms palm only on Pro, capacity at most 100 per kind.

## Validation

1998 pytest tests passed on each HA 2026.11.0 and 2026.12.2.
21 new count/transport tests; Chromium component and routing regression:
31 assertions, including no automatic calls, zero preservation, rejection
of malformed counts, busy and failure display, Pro model gating and
in-flight response isolation across device navigation. Typecheck/build
and Ruff passed. Source whitespace check passed; generated esbuild bundle
contains upstream dependency whitespace and is excluded from that check,
not hand-edited. No physical trial or full existing Playwright harness
run yet. No GitHub CI on the prototype yet.

Next: verify the full panel harness and real HA registry rendering (including
mobile, dark mode, and disabled entities). Rebuild/check exact bundle and
review admin routing. Only then offer a narrowly scoped live count read
on standard Vision V28.48, compare with official app totals (without
changing credentials), retain rollback. Do not probe unknown slots or
write credentials. After evidence, design known-entry metadata, safe
enrolment/deletion and separate event reliability work. B3/B4 and access
approval remain deferred. Preserve existing PR #7 branch unchanged.

## Standard Vision physical C1 trial — 12 December 2026

B5 panel displayed actual settings correctly on iPhone; manual refresh at 10:52 returned all six previous baseline groups. Initial C1 count read failed at 10:55:42. Diagnostic-only d6d334d deployed with 2,002 tests on HA 2026.12.2; user requested no further 2026.11.0 local testing. At 11:07 the iPhone showed success status 0x01, reply length six. Reference Keypad Manager keypad.py at c28f97c accepts the common six-byte prefix; it supplies face and palm only for replies of at least eight bytes. Updated decoder accepts the six-byte Standard response, returns only PIN/NFC/fingerprint counts, omits face, and retains previous longer-format validation. These three field positions are reference-derived and still require comparison with the official app. No raw bytes or credential information collected. Frontend accepts only absent Standard face (not null or malformed values); labels partial read and Not reported. Pro remains strict. Mobile grid is two columns. Build, Ruff, 35 browser assertions and 2,005 HA 2026.12.2 tests passed. The fix is included in the verified A1.3 Activity build at 25b8e41 and was deployed to HA on 12 Dec 2026. Live revalidation of the count UI is now the next step: make one explicit Read counts request on standard Vision V28.48 and compare only the returned PIN/NFC/fingerprint totals with the app. Face remains Not reported in the six-byte response; the 12 faces shown by the app must not be inferred or forced into this response. Do not probe unknown commands or write credentials. No enrolment, deletion or approval work in this stage.


## First live C1 count read — 12 December 2026

At 15:28 the deployed Credentials tab returned a partial inventory on standard Vision: PIN codes 1, NFC cards 1, fingerprints 6; face was explicitly Not reported. This confirms the deployed manual read path accepts the device's six-byte success reply and renders the absent face count honestly. The numeric field layout is not yet independently validated: compare the three returned totals with the official app before calling them confirmed. Owner previously reported 12 face entries in the app; that count is not present in this reply and must not be inferred. No credentials were changed. Next user input: app totals for PIN, NFC and fingerprint, without names or credential details.


## C1 aggregate-count validation complete — 12 December 2026

The owner confirmed the SwitchBot app totals match the live HA read: PIN 1, NFC 1, fingerprint 6. The app separately shows 12 faces; HA correctly reports face as Not reported. This validates the three displayed numeric fields on this standard Vision, not individual credential identities or slots.

The missing face total is consistent with existing public implementations: Home Assistant's `switchbot.get_keypad_info` documents face and palm counts for Vision Pro; its Standard Vision response lists PIN/NFC/fingerprint and duress counts only. Current pySwitchbot code uses `570F530100`, parses bytes 1–5 for those common counts, and adds face/palm bytes 6–7 for Pro only. SwitchBot support confirms that standard Vision itself supports face registrations (up to 100), so the 12 app entries are not contradicted by HA's partial response. The read-only count command does not report the standard model's face count; no undocumented command should be probed to fill it.

Sources: https://www.home-assistant.io/actions/switchbot.get_keypad_info/ ; https://github.com/sblibs/pySwitchbot/blob/main/switchbot/devices/keypad_vision.py ; https://support.switch-bot.com/hc/en-us/articles/30218197172631-How-Many-Faces-Can-I-Add-to-My-SwitchBot-Keypad-Vision-and-Keypad-Vision-Pro

C1 is complete for the count fields exposed by this command. Next: source-only C2 review of credential-management operations and safeguards; no enrollment, deletion or credential write is authorized by this checkpoint.


## C2 source-only credential management review — 12 December 2026

Reviewed the pinned community implementation at `c28f97c81dd11d2c4e5f496076fa87413cdb0c2f`:
- `docs/PROTOCOL.md` (blob `e16e74f8d41b17f81c40d266ba125a65ff951c7c`)
- `custom_components/switchbot_keypad_manager/keypad.py` (blob `af68d2b1391f091789d23e9635fa20aed6f837cc`)
- `custom_components/switchbot_keypad_manager/__init__.py` and `services.yaml`.

Findings:
- The reference documents encrypted BLE commands for enrollment, validity, confirmation and deletion across PIN, NFC, fingerprint, face and palm. Its stated hardware verification is on Keypad Vision Pro; it does not establish that these write operations work safely on this Shire standard Vision.
- The keypad does not enumerate individual credential names or a complete slot table. The manager stores its own labels and attempts slot-level deletion when a slot is known or inferred. Unknown deletion searches candidate slots and stops when the aggregate count falls. That is destructive discovery and cannot establish which person or credential was removed.
- The reference explicitly documents a serious NFC edge case: deleting an empty slot can underflow the card counter and block later card enrollment until the keypad is re-added in the app. Its implementation guards NFC deletion with a slot-existence query; do not bypass this guard.
- The community integration registers credential-changing services as administrator-only, but authorization does not resolve the model-validation gap or make an unknown-slot delete identifiable. The bulk delete service is especially unsuitable for this live keypad.
- The standard Vision count response validated here omits face count, despite the app showing 12 faces. Consequently, count-delta verification cannot safely support unknown-face deletion on this model.

C2 conclusion: source review is complete; no credential write, enrollment, deletion, slot probing or configuration change was performed. There is no safe individual-credential management action to run against the live Shire keypad from the evidence currently available. Continue to manage credentials in the official app. Any future HA write trial needs a disposable test credential, an on-site operator, a verified standard-Vision procedure and an explicit decision about the temporary access change; do not use an unknown or household credential as a test.

Primary sources: https://github.com/Aggro600/SwitchBot-Keypad-Manager/blob/c28f97c81dd11d2c4e5f496076fa87413cdb0c2f/docs/PROTOCOL.md ; https://github.com/Aggro600/SwitchBot-Keypad-Manager/blob/c28f97c81dd11d2c4e5f496076fa87413cdb0c2f/custom_components/switchbot_keypad_manager/keypad.py ; https://github.com/Aggro600/SwitchBot-Keypad-Manager/blob/c28f97c81dd11d2c4e5f496076fa87413cdb0c2f/custom_components/switchbot_keypad_manager/__init__.py

Next: decide whether the project should remain read-only for this live device or whether to plan a controlled standard-Vision test using a disposable credential. No user action is needed for the read-only work completed so far.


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