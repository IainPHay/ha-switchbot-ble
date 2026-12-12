"""Experimental read-only Vision credential inventory.

Reference: Aggro600/SwitchBot-Keypad-Manager docs/PROTOCOL.md and keypad.py
(MIT, copyright 2026 Aggro600), revision c28f97c. Count layout observed
on Vision Pro; standard Vision requires physical validation. No credential
contents, identities, emergency counts, slot scanning or write commands.
"""

from __future__ import annotations

from ...core.const import Model
from ...core.errors import OperationError

COUNT_COMMAND = bytes.fromhex("570F530100")
SUPPORTED = (Model.KEYPAD_VISION, Model.KEYPAD_VISION_PRO)


def decode_counts(model: Model, reply: bytes) -> dict[str, int]:
    """Return normal credential counts only; malformed replies fail closed."""
    if model not in SUPPORTED:
        raise OperationError("Credential inventory is unsupported for this model")
    if reply[:1] in (b"\x04", b"\x05"):
        raise OperationError("Keypad rejected authentication")
    if reply[:1] == b"\x09":
        raise OperationError("Keypad busy")
    pro = model is Model.KEYPAD_VISION_PRO
    if len(reply) < (8 if pro else 6) or reply[0] != 1:
        status = f"0x{reply[0]:02X}" if reply else "missing"
        raise OperationError(
            f"Invalid credential count response (status={status}, length={len(reply)})"
        )
    # Standard Vision has no palm recognition. Do not interpret a nonzero
    # reported palm field on it as a supported feature.
    if not pro and len(reply) >= 8 and reply[7] != 0:
        raise OperationError("Unverified standard Vision count layout")
    # Standard Vision V28.48 returned success with six bytes in the
    # physical trial. The reference accepts this common prefix. The
    # face count is absent, not zero; retain it only if actually supplied.
    values = {"pin": reply[1], "nfc": reply[2], "fingerprint": reply[3]}
    if len(reply) >= 7:
        values["face"] = reply[6]
    if pro:
        values["palm"] = reply[7]
    # Official capacity is at most 100 per kind. Reject corrupt counters
    # including the NFC underflow sentinel; never turn them into zero.
    if any(value > 100 for value in values.values()):
        raise OperationError("Credential counter outside supported range")
    return values
