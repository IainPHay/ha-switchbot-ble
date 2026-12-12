"""Experimental bounded manual Vision history snapshot.

The existing keypad history parser and opensb (82febe1, MIT) agree on
the Keypad Touch layout. Vision hardware support remains unverified.
No credential secrets, raw packets, slot enumeration or device writes.
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
import time
from typing import Any

from ...core.errors import OperationError
from ...core.history import SET_CURSOR
from .keypad_history import READ_NEXT, parse_keypad_record

MAX_RECORDS = 10
PUBLIC_FIELDS = ("timestamp", "sequence", "source", "type", "source_code", "action_code")


def check_reply(reply: bytes, context: str) -> None:
    if reply[:1] != b"\x01":
        status = f"0x{reply[0]:02X}" if reply else "missing"
        raise OperationError(f"Vision history {context} rejected (status={status}, length={len(reply)})")


async def read_snapshot(exchange: Callable[[bytes], Awaitable[bytes]]) -> dict[str, Any]:
    """Read at most ten recent records; distinguish end, limit and malformed reply."""
    check_reply(await exchange(bytes.fromhex(SET_CURSOR) + int(time.time()).to_bytes(4, "big")), "cursor")
    records = []
    seen = set()
    for _ in range(MAX_RECORDS):
        reply = await exchange(bytes.fromhex(READ_NEXT))
        check_reply(reply, "read")
        # Accept documented explicit terminators, not truncated successes.
        if len(reply) < 11:
            raise OperationError(f"Invalid Vision history record (length={len(reply)})")
        if not any(reply[3:]) or reply[8:11] == b"\xff\xff\xff":
            return {"records": records, "end_reached": True}
        record = parse_keypad_record(reply)
        if record is None or not record["timestamp"]:
            raise OperationError("Invalid Vision history record")
        key = (record["timestamp"], record["sequence"])
        if key in seen:
            raise OperationError("Repeated Vision history record")
        seen.add(key)
        records.append({k: record[k] for k in PUBLIC_FIELDS})
    return {"records": records, "end_reached": False}
