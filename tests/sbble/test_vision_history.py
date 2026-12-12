"""Offline experimental Vision history tests using real encrypted transport."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.ha_switchbot_ble.sbble import MODELS, Model, OperationError
from custom_components.ha_switchbot_ble.sbble.core import connection as conn_mod
from custom_components.ha_switchbot_ble.sbble.devices.keypads.keypad_vision_history import (
    MAX_RECORDS,
    read_snapshot,
)
from tests.sbble.test_transport import BLE, KEY, FakeClient, _connect


def record(timestamp=1797074400, sequence=1, source=6, action=0):
    return b"\x01\x00\x00" + timestamp.to_bytes(4, "big") + bytes([sequence, source, action, 12])


END = b"\x01" + bytes(10)


def device_for(model=Model.KEYPAD_VISION):
    return MODELS[model].cls(BLE, key_id="ab", encryption_key=KEY)


@pytest.mark.parametrize("model", [Model.KEYPAD_VISION, Model.KEYPAD_VISION_PRO])
def test_snapshot_over_encrypted_transport(model):
    async def run():
        device = device_for(model)
        before = dict(device.data)
        replies = iter([b"\x01", record(), record(sequence=2, source=3), END])
        seen = []

        def respond(command):
            seen.append(command)
            return next(replies)

        client = FakeClient(respond, True)
        with _connect([client]):
            result = await device.read_vision_history()
        assert result == {"records": [
            {"timestamp": 1797074400, "sequence": 1, "source": "face",
             "type": "unlocked", "source_code": 6, "action_code": 0},
            {"timestamp": 1797074400, "sequence": 2, "source": "fingerprint",
             "type": "unlocked", "source_code": 3, "action_code": 0},
        ], "end_reached": True}
        assert len(seen) == 4
        assert not client.is_connected
        assert not device._vision_reading
        assert device.data == before

    asyncio.run(run())


@pytest.mark.parametrize("reply", [b"", b"\x01", b"\x02", b"\x05", record(timestamp=0)])
def test_bad_record_fails_closed(reply):
    async def run():
        exchange = AsyncMock(side_effect=[b"\x01", reply])
        with pytest.raises(OperationError):
            await read_snapshot(exchange)
        assert exchange.await_count == 2

    asyncio.run(run())


def test_limit_and_empty_snapshot():
    async def run():
        exchange = AsyncMock(side_effect=[b"\x01"] + [
            record(sequence=i) for i in range(MAX_RECORDS)
        ])
        result = await read_snapshot(exchange)
        assert len(result["records"]) == MAX_RECORDS
        assert not result["end_reached"]
        assert exchange.await_count == MAX_RECORDS + 1
        empty = await read_snapshot(AsyncMock(side_effect=[b"\x01", END]))
        assert empty == {"records": [], "end_reached": True}

    asyncio.run(run())


def test_repeated_record_does_not_return_partial_results():
    async def run():
        exchange = AsyncMock(side_effect=[b"\x01", record(), record()])
        with pytest.raises(OperationError, match="Repeated"):
            await read_snapshot(exchange)

    asyncio.run(run())


def test_rejected_cursor_stops_immediately():
    async def run():
        exchange = AsyncMock(return_value=b"\x05")
        with pytest.raises(OperationError, match="cursor rejected"):
            await read_snapshot(exchange)
        assert exchange.await_count == 1

    asyncio.run(run())


def test_busy_guard_never_connects():
    async def run():
        device = device_for()
        establish = AsyncMock()
        with patch.object(conn_mod, "establish_connection", establish):
            async with device._conn.lock:
                with pytest.raises(OperationError, match="busy"):
                    await device.read_vision_history()
            device._vision_reading = True
            with pytest.raises(OperationError, match="in progress"):
                await device.read_vision_history()
            establish.assert_not_awaited()

    asyncio.run(run())


def test_disconnect_failure_does_not_publish_snapshot():
    from bleak.exc import BleakError

    async def run():
        device = device_for()
        replies = iter([b"\x01", record(), END])
        client = FakeClient(lambda _: next(replies), True)
        client.disconnect = AsyncMock(side_effect=BleakError("disconnect failed"))
        before = dict(device.data)
        with _connect([client]), pytest.raises(OperationError, match="disconnect failed"):
            await device.read_vision_history()
        assert device.data == before
        assert not device._vision_reading
        assert not device._conn.lock.locked()

    asyncio.run(run())


def test_history_cancellation_releases_transport():
    async def run():
        device = device_for()
        client = FakeClient(lambda _: b"\x01", True)
        entered = asyncio.Event()
        original = client.write_gatt_char

        async def pause(*args):
            if len(client.written) == 1:
                entered.set()
                await asyncio.Future()
            await original(*args)

        client.write_gatt_char = pause
        with _connect([client]):
            task = asyncio.create_task(device.read_vision_history())
            await entered.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert not client.is_connected
        assert not device._vision_reading
        assert not device._conn.lock.locked()

    asyncio.run(run())


def test_unknown_source_is_not_inferred():
    async def run():
        result = await read_snapshot(AsyncMock(side_effect=[
            b"\x01", record(source=99, action=9), END,
        ]))
        assert result["records"][0]["source"] == "unknown"
        assert result["records"][0]["type"] == "unknown"
        assert result["records"][0]["source_code"] == 99

    asyncio.run(run())
