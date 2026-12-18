"""Timed actions on air purifiers."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from ..sbble.devices.air.air_purifier_base import AirPurifierBase
from ..sbble.schedules import shift_schedule
from . import entry_command, schedule_offset


def supports_schedule(entry: ConfigEntry) -> bool:
    device = entry.runtime_data.device
    return isinstance(device, AirPurifierBase) and device.schedule_supported


@entry_command("purifier/schedules", {}, supports_schedule)
async def ws_schedules(hass: HomeAssistant, entry: ConfigEntry, msg: dict) -> list[dict]:
    offset = schedule_offset()
    return [shift_schedule(item, item["start"] + offset)
            for item in await entry.runtime_data.device.read_schedules()]


COMMANDS = (ws_schedules,)
