# B2 — Vision detection settings research

Baseline B1: b70e38094a5ddf4b59c761133378504221f14798; live build de0c926. Keep the B1 branch and Stage 1 PR separate.
Research only; no runtime changes.

## Sources

Aggro600/SwitchBot-Keypad-Manager (MIT; notice in keypad-vision-settings.md):
docs/PROTOCOL.md blob e16e74f8d41b17f81c40d266ba125a65ff951c7c,
custom_components/switchbot_keypad_manager/keypad_settings.py blob 5641cf7dbb2c5860d0b0dc765ee6478edb76abf9.
Reference hardware Vision Pro, November 2026 firmware. Existing local
keypad_vision_settings.py uses matching strict read decoders.

Official documentation:
- https://support.switch-bot.com/hc/en-us/articles/33370251138839
- https://support.switch-bot.com/hc/en-us/articles/33066333360919
- https://support.switch-bot.com/hc/en-us/articles/42715466869143
- https://uk.switch-bot.com/products/switchbot-keypad-vision

Standard Vision PIR and Pro radar are distinct hardware. Official app
recognition sensitivity affects wake-up behaviour; higher sensitivity
may help wake-up and lowering it may mitigate battery drain. Do not
assume a biometric matching threshold or physical distance mapping.
Auto/manual/custom schedule supported according to official help.
Official documentation specifies up to ten activation periods; reference
implementation reads at most three slots and rewrites all slots.
Do not implement schedule writes from this incomplete evidence.

## Proposed register mapping (not yet write-validated on standard Vision)

| Group | Read | Write prefix | Expected value |
| --- | --- | --- | --- |
| Sensitivity | 570F530108 | 570F520108 | 01 low, 02 medium, 03 high |
| Trigger | 570F53010A | 570F52010A | 01 auto, 02 manual, 03 schedule |
| Interval | 570F53010B | 570F52010B | seconds; reference UI range 5–60 |

Current observed baseline high/auto/15, raw values 03/01/0F.
Reference clamps unknown enum values and uses integer conversion for
interval. Do not copy clamping/coercion: reject unknown values and
validate actual app-supported interval choices, not merely UI bounds.
Reference retries reads and refreshes unrelated registers after a write.
Use explicit bounded exclusive connection, no automatic write retry,
fresh pre-read and verified post-read of all three detection fields.
Confirm cleanup before publishing values, preserve existing sensor IDs,
separate write diagnostics, opt-in controls. No automatic polling or
restore-state writes. Do not write unknown register 0109, fast unlock,
schedule data, credentials, alarms, or lock settings.

## Hardware evidence gates

First inspect exact app labels/options. Change sensitivity alone high
to medium, keep auto/15, return to app main screen; manual HA read
should return 02/01/0F. Restore high, repeat. Test interval separately
using a confirmed offered option, restore 15. Trigger manual test only
with owner physically available and alternative entry method; restore
auto promptly. Do not select schedule until schedule semantics understood.
Check other decoded groups unchanged, confirm physical app values and
normal face/keycode/fingerprint operation after later HA write trials.
Keep B1 active and unchanged during app-only research. No detection
setting has been changed by HA in this phase.
