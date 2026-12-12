"""Offline tests for the experimental Vision count-only protocol."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

from bleak.exc import BleakError
import pytest

from custom_components.ha_switchbot_ble.sbble import MODELS, Model, OperationError
from custom_components.ha_switchbot_ble.sbble.core import connection as conn_mod
from custom_components.ha_switchbot_ble.sbble.devices.keypads.keypad_vision_counts import (
    COUNT_COMMAND,
    decode_counts,
)
from tests.sbble.test_transport import BLE, KEY, FakeClient, _connect

STANDARD = Model.KEYPAD_VISION
PRO = Model.KEYPAD_VISION_PRO
REPLY = bytes([1, 2, 0, 3, 1, 2, 4, 0])
EXPECTED = {"pin": 2, "nfc": 0, "fingerprint": 3, "face": 4}


def device_for(model=STANDARD):
    return MODELS[model].cls(BLE, key_id="ab", encryption_key=KEY)


@pytest.mark.parametrize("reply", [REPLY[:7], REPLY, REPLY + b"\x00\xff"])
def test_standard_counts(reply):
    assert decode_counts(STANDARD, reply) == EXPECTED


def test_pro_counts():
    assert decode_counts(PRO, REPLY[:7] + b"\x05") == EXPECTED | {"palm": 5}


@pytest.mark.parametrize(("model", "reply"), [
    (STANDARD, b""), (STANDARD, b"\x09"), (STANDARD, b"\x04"),
    (STANDARD, b"\x05"), (STANDARD, REPLY[:5]), (PRO, REPLY[:7]),
    (STANDARD, b"\x02" + REPLY[1:]),
    (STANDARD, REPLY[:2] + b"\xff" + REPLY[3:]),
    (STANDARD, REPLY[:7] + b"\x01"),
    (PRO, REPLY[:7] + b"\x65"),
    (Model.KEYPAD, REPLY),
])
def test_invalid_counts(model, reply):
    with pytest.raises(OperationError):
        decode_counts(model, reply)


@pytest.mark.parametrize("model", [STANDARD, PRO])
def test_explicit_read_over_real_encrypted_transport(model):
    async def run():
        device = device_for(model)
        device.merge({"battery": 68, "vision_voice_volume": "mute"})
        before = dict(device.data)
        seen = []

        def respond(command):
            seen.append(command)
            return REPLY

        client = FakeClient(respond, True)
        establish = AsyncMock(return_value=client)
        with patch.object(conn_mod, "establish_connection", establish):
            result = await device.read_vision_credential_counts()
        assert result == (EXPECTED if model is STANDARD else EXPECTED | {"palm": 0})
        assert seen == [COUNT_COMMAND]
        assert len(client.written) == 2
        assert establish.await_count == 1
        assert establish.await_args.kwargs["max_attempts"] == 1
        assert not client.is_connected
        assert not device._conn.lock.locked()
        assert device.data == before
        assert not device._vision_reading

    asyncio.run(run())


def test_busy_does_not_connect():
    async def run():
        device = device_for()
        establish = AsyncMock()
        with patch.object(conn_mod, "establish_connection", establish):
            async with device._conn.lock:
                with pytest.raises(OperationError, match="busy"):
                    await device.read_vision_credential_counts()
            device._vision_reading = True
            with pytest.raises(OperationError, match="in progress"):
                await device.read_vision_credential_counts()
            assert device._vision_reading
            establish.assert_not_awaited()

    asyncio.run(run())


def test_invalid_reply_releases_transport_without_retaining_data():
    async def run():
        device = device_for()
        before = dict(device.data)
        client = FakeClient(lambda _: b"\x09", True)
        with _connect([client]), pytest.raises(OperationError):
            await device.read_vision_credential_counts()
        assert not client.is_connected
        assert not device._vision_reading
        assert device.data == before

    asyncio.run(run())


def test_disconnect_error_does_not_return_counts():
    async def run():
        device = device_for()
        client = FakeClient(lambda _: REPLY, True)
        client.disconnect = AsyncMock(side_effect=BleakError("disconnect failed"))
        with _connect([client]), pytest.raises(OperationError, match="disconnect failed"):
            await device.read_vision_credential_counts()
        assert not device._vision_reading
        assert not device._conn.lock.locked()

    asyncio.run(run())


def test_cancelled_read_releases_transport():
    async def run():
        device = device_for()
        client = FakeClient(lambda _: REPLY, True)
        entered = asyncio.Event()
        original = client.write_gatt_char

        async def pause(*args):
            if len(client.written) == 1:
                entered.set()
                await asyncio.Future()
            await original(*args)

        client.write_gatt_char = pause
        with _connect([client]):
            task = asyncio.create_task(device.read_vision_credential_counts())
            await asyncio.wait_for(entered.wait(), 3)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert not client.is_connected
        assert not device._conn.lock.locked()
        assert not device._vision_reading

    asyncio.run(run())


@pytest.mark.parametrize(("model", "reply", "status", "length"), [
    (STANDARD, b"", "missing", 0),
    (STANDARD, bytes([1, 2, 3, 4, 5]), "0x01", 5),
    (STANDARD, bytes([2, 21, 22, 23, 24, 25, 26]), "0x02", 7),
    (PRO, REPLY[:7], "0x01", 7),
])
def test_invalid_count_diagnostics_are_bounded(model, reply, status, length):
    with pytest.raises(OperationError) as exc:
        decode_counts(model, reply)
    assert str(exc.value) == (
        f"Invalid credential count response (status={status}, length={length})"
    )


def test_standard_short_reply_does_not_invent_faces():
    assert decode_counts(STANDARD, REPLY[:6]) == {
        "pin": 2, "nfc": 0, "fingerprint": 3,
    }


def test_short_standard_reply_over_encrypted_transport():
    async def run():
        device = device_for()
        seen = []

        def respond(command):
            seen.append(command)
            return REPLY[:6]

        client = FakeClient(respond, True)
        with _connect([client]):
            counts = await device.read_vision_credential_counts()
        assert counts == {"pin": 2, "nfc": 0, "fingerprint": 3}
        assert seen == [COUNT_COMMAND]
        assert not client.is_connected
        assert not device._vision_reading

    asyncio.run(run())


def test_short_reply_still_rejects_corrupt_counter():
    with pytest.raises(OperationError, match="outside supported range"):
        decode_counts(STANDARD, bytes([1, 2, 255, 3, 0, 0]))
