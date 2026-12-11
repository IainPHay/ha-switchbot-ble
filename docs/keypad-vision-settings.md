# Vision settings — offline development increment

Baseline: KifKick/ha-switchbot-ble 1.1.0, commit 797d60159d199dc61c578054f5e863e5e0fdf008.
This increment is intentionally not wired to Home Assistant or a physical
device. No config changes, credential operations, pairing changes, or
background reads. It is not a release.

## Evidence

- [Aggro600 protocol notes](https://github.com/Aggro600/SwitchBot-Keypad-Manager/blob/main/docs/PROTOCOL.md)
  and [settings implementation](https://github.com/Aggro600/SwitchBot-Keypad-Manager/blob/main/custom_components/switchbot_keypad_manager/keypad_settings.py):
  detailed settings reads verified by that author on Vision Pro; standard
  Vision compatibility still unconfirmed. Six comfort-setting read groups
  (backlight, sensitivity, trigger, interval, volume, language) only.
- [PySwitchbot Vision implementation](https://github.com/sblibs/pySwitchbot/blob/main/switchbot/devices/keypad_vision.py)
  (blob ef824ebdba25e18f051bee8a7b4961bd3c1b931f) and
  [tests](https://github.com/sblibs/pySwitchbot/blob/main/tests/test_keypad_vision.py)
  (blob a6d7b922b8990ab13538e7f70d280f1e1fa15f59): basic-information support
  and tests for both models; not independent confirmation of the six
  extended reads.
- [Home Assistant core](https://github.com/home-assistant/core/blob/dev/homeassistant/components/switchbot/services.py):
  a response-only get_keypad_info action exists on the reviewed development
  branch, but it uses the native integration and is not equivalent to this
  extended settings reader. Its release availability has not been established.
- [Official BLE documentation](https://github.com/OpenWonderLabs/SwitchBotAPI-BLE/blob/latest/devicetypes/keypad.md)
  describes advertisements; it does not independently establish the six
  extended settings replies.

## Validation and limitations

A valid read must contain status 1 and sufficient payload bytes. Unknown
field values remain unknown; do not clamp values. A malformed or busy reply
stops the sequence, returning partial results; unknown field values do not
prevent other independent groups being decoded. No reply is classified as
unsupported without device evidence. The interval 5–60 and backlight 1–5
are reference UI ranges, not proven firmware limits on both models.
The default 20-second asynchronous timeout is a provisional test limit,
not a guaranteed hardware cleanup time. The caller must enforce single
workflow ownership, no retries, and safe disconnect before live use.
Transport exceptions other than timeout and external cancellation propagate.
Fresh attempt results are separate from the library's merge cache.

The original basic-info parser interprets firmware as one byte / 10
(maximum 25.5), so it cannot represent a user-reported app version such as
28.48. Do not expose that decoded number as the app version without
hardware evidence. Similarly, both base libraries use truthiness for the
tamper configuration byte, whereas the reference distinguishes 1 and 2.
This increment leaves the existing basic-info parser unchanged, including
its recorded regression snapshots. Do not infer any security configuration
from the new comfort settings.

The next integration increment must review connection ownership, interaction
with sequence-triggered refresh, timeout cancellation, reliable cleanup,
freshness reporting, dynamic entities and translations. Run repository CI,
then validate on each hardware model; no physical operation was tested here.

## Reference attribution

Protocol reference from Aggro600/SwitchBot-Keypad-Manager. The following
upstream MIT notice is retained:

MIT License

Copyright (c) 2026 Aggro600

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
