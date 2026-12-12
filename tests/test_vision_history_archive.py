"""Configurable Vision history polling and archive tests."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

from custom_components.ha_switchbot_ble.coordinator import SwitchbotDataUpdateCoordinator
from custom_components.ha_switchbot_ble.sbble.devices.keypads.keypad_vision_base import (
    KeypadVisionBase,
)


class FakeEntryStore:
    def __init__(self):
        self.data = {}

    def section(self, entry_id, name):
        return dict(self.data.get(entry_id, {}).get(name, {}))

    def async_set(self, entry_id, name, key, value):
        self.data.setdefault(entry_id, {}).setdefault(name, {})[str(key)] = value


def keypad_record(
    timestamp=1797074400,
    sequence=1,
    source="fingerprint",
    event="unlocked",
    source_code=3,
    action_code=0,
):
    return {
        "timestamp": timestamp,
        "sequence": sequence,
        "source": source,
        "type": event,
        "source_code": source_code,
        "action_code": action_code,
    }


@pytest.mark.parametrize(
    ("option", "expected"), [(None, timedelta(minutes=60)), (90, timedelta(minutes=90))]
)
def test_vision_history_poll_uses_configured_interval(option, expected):
    entry = SimpleNamespace(
        options={} if option is None else {"vision_history_interval": option},
        async_on_unload=Mock(),
    )
    coordinator = SimpleNamespace(
        device=object.__new__(KeypadVisionBase),
        config_entry=entry,
        hass=object(),
    )
    cancel = Mock()
    with patch(
        "custom_components.ha_switchbot_ble.coordinator.async_track_time_interval",
        return_value=cancel,
    ) as track:
        SwitchbotDataUpdateCoordinator.async_start_vision_history_poll(coordinator)
    assert track.call_args.args[2] == expected
    entry.async_on_unload.assert_called_once_with(cancel)


def test_zero_disables_vision_history_poll():
    entry = SimpleNamespace(options={"vision_history_interval": 0}, async_on_unload=Mock())
    coordinator = SimpleNamespace(
        device=object.__new__(KeypadVisionBase), config_entry=entry, hass=object()
    )
    with patch("custom_components.ha_switchbot_ble.coordinator.async_track_time_interval") as track:
        SwitchbotDataUpdateCoordinator.async_start_vision_history_poll(coordinator)
    track.assert_not_called()
    entry.async_on_unload.assert_not_called()


def test_non_vision_device_does_not_start_history_poll():
    entry = SimpleNamespace(options={"vision_history_interval": 60}, async_on_unload=Mock())
    coordinator = SimpleNamespace(device=object(), config_entry=entry, hass=object())
    with patch("custom_components.ha_switchbot_ble.coordinator.async_track_time_interval") as track:
        SwitchbotDataUpdateCoordinator.async_start_vision_history_poll(coordinator)
    track.assert_not_called()


def test_history_archive_deduplicates_and_warns_once_at_limit():
    async def run():
        store = FakeEntryStore()
        hass = SimpleNamespace(
            services=SimpleNamespace(
                has_service=Mock(return_value=True),
                async_call=AsyncMock(),
            )
        )
        coordinator = SimpleNamespace(
            hass=hass,
            config_entry=SimpleNamespace(entry_id="vision-entry"),
            device_name="Keypad Vision 6A37",
            _vision_history_archive_lock=asyncio.Lock(),
        )
        record = keypad_record()
        with patch(
            "custom_components.ha_switchbot_ble.coordinator.entry_store", return_value=store
        ):
            await SwitchbotDataUpdateCoordinator._archive_vision_history(
                coordinator, [record], False
            )
            await SwitchbotDataUpdateCoordinator._archive_vision_history(
                coordinator, [record], False
            )
            await SwitchbotDataUpdateCoordinator._archive_vision_history(
                coordinator, [record], True
            )
            await SwitchbotDataUpdateCoordinator._archive_vision_history(
                coordinator, [record], False
            )

        calls = hass.services.async_call.await_args_list
        assert len(calls) == 3  # one event row and two cap notices
        messages = [call.args[2]["message"] for call in calls]
        assert sum("ten-record limit" in message for message in messages) == 2
        assert sum("device time 2026-12-12T" in message for message in messages) == 1
        assert "credential" not in " ".join(messages).lower()
        assert len(store.section("vision-entry", "vision_activity")["logged_keys"]) == 1

    asyncio.run(run())


def test_history_archive_skips_when_logbook_unavailable():
    async def run():
        store = FakeEntryStore()
        hass = SimpleNamespace(
            services=SimpleNamespace(
                has_service=Mock(return_value=False),
                async_call=AsyncMock(),
            )
        )
        coordinator = SimpleNamespace(
            hass=hass,
            config_entry=SimpleNamespace(entry_id="vision-entry"),
            device_name="Keypad Vision 6A37",
            _vision_history_archive_lock=asyncio.Lock(),
        )
        with patch(
            "custom_components.ha_switchbot_ble.coordinator.entry_store", return_value=store
        ):
            await SwitchbotDataUpdateCoordinator._archive_vision_history(
                coordinator, [keypad_record()], True
            )
        hass.services.async_call.assert_not_awaited()
        assert store.section("vision-entry", "vision_activity") == {}

    asyncio.run(run())