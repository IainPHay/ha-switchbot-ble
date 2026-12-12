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

B5 panel displayed actual settings correctly on iPhone; manual refresh at 10:52 returned all six previous baseline groups. Initial C1 count read failed at 10:55:42. Diagnostic-only d6d334d deployed with 2,002 tests on HA 2026.12.2; user requested no further 2026.11.0 local testing. At 11:07 the iPhone showed success status 0x01, reply length six. Reference Keypad Manager keypad.py at c28f97c accepts the common six-byte prefix; it supplies face and palm only for replies of at least eight bytes. Updated decoder accepts the six-byte Standard response, returns only PIN/NFC/fingerprint counts, omits face, and retains previous longer-format validation. These three field positions are reference-derived and still require comparison with the official app. No raw bytes or credential information collected. Frontend accepts only absent Standard face (not null or malformed values); labels partial read and Not reported. Pro remains strict. Mobile grid is two columns. Build, Ruff, 35 browser assertions and 2,005 HA 2026.12.2 tests passed. No live deployment of this fix yet. Next: independently rebuild/verify package and trial, compare app counts, investigate face count separately without probing unknown commands. No enrolment, deletion or approval work in this stage.
