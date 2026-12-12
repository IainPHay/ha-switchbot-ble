"""Exercise real HA EventEntity state and HA's state machine, without BLE."""
from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant

from custom_components.ha_switchbot_ble.entity import EventDesc
from custom_components.ha_switchbot_ble.event import HistoryEvent
from custom_components.ha_switchbot_ble.sbble.core.history import record_key


def test_multiple_history_records_are_individually_published(tmp_path: Path):
    async def run():
        hass = HomeAssistant(str(tmp_path))
        older = {"timestamp": 1797074400, "sequence": 2, "type": "unlocked", "source": "keypad"}
        newer = {"timestamp": 1797074400, "sequence": 1, "type": "locked", "source": "keypad"}
        read = AsyncMock(side_effect=[[newer, older], []])
        event = object.__new__(HistoryEvent)
        event.hass = hass
        event.entity_id = "event.test_history"
        event._device = object()
        event.coordinator = SimpleNamespace(device_name="Test")
        event.entity_description = EventDesc(key="history", event_types=["locked", "unlocked"], read_fn=read)
        event._last_key = record_key(older) - 1
        published = []

        def write_state():
            hass.states.async_set(event.entity_id, event.state, event.state_attributes)
            state = hass.states.get(event.entity_id)
            published.append((state.state, state.attributes["event_type"]))

        event.async_write_ha_state = write_state
        await event.async_read_history()
        assert [kind for _, kind in published] == ["unlocked", "locked"]
        assert published[0][0] < published[1][0]
        assert event._last_key == record_key(newer)
        await event.async_read_history()
        assert len(published) == 2
        read.assert_awaited_with(event._device, record_key(newer))

    asyncio.run(run())
