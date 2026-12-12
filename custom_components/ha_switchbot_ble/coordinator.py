"""Coordinator: advertisements, polling and the periodic settings read."""

import asyncio
import contextlib
from datetime import UTC, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any, override

from bleak.exc import BleakError
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.active_update_coordinator import (
    ActiveBluetoothDataUpdateCoordinator,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.start import async_at_started

from .const import CONF_VISION_HISTORY_INTERVAL, DEFAULT_VISION_HISTORY_INTERVAL
from .sbble import Device, Model, OperationError
from .sbble.devices.keypads.keypad_vision_base import KeypadVisionBase
from .storage import entry_store

if TYPE_CHECKING:
    from bleak.backends.device import BLEDevice

    from .catalog import ModelSpec


_LOGGER = logging.getLogger(__name__)

DEVICE_STARTUP_TIMEOUT = 30
SETTINGS_REFRESH_INTERVAL = timedelta(hours=6)
BLE_ERRORS = (OperationError, BleakError, TimeoutError)

type SwitchbotConfigEntry = ConfigEntry[SwitchbotDataUpdateCoordinator]


class SwitchbotDataUpdateCoordinator(ActiveBluetoothDataUpdateCoordinator[None]):
    """Coordinator of one device: advertisements, polling and availability."""

    def __init__(
        self,
        hass: HomeAssistant,
        logger: logging.Logger,
        ble_device: BLEDevice,
        device: Device,
        base_unique_id: str,
        device_name: str,
        connectable: bool,
        model: Model,
        config_entry: ConfigEntry,
        spec: ModelSpec,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass=hass,
            logger=logger,
            address=ble_device.address,
            needs_poll_method=self._needs_poll,
            poll_method=self._async_update,
            mode=bluetooth.BluetoothScanningMode.ACTIVE,
            connectable=connectable,
        )
        self.ble_device = ble_device
        self.device = device
        self.device_name = device_name
        self.base_unique_id = base_unique_id
        self.model = model
        self.config_entry = config_entry
        self.spec = spec
        self.channels: tuple[int | None, ...] = (
            tuple(range(1, spec.channels + 1)) if spec.channels > 1 else (None,)
        )
        self._ready_event = asyncio.Event()
        self._vision_history_archive_lock = asyncio.Lock()
        self._was_unavailable = True

    @callback
    def _needs_poll(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        seconds_since_last_poll: float | None,
    ) -> bool:
        # Only poll if hass is running, we need to poll,
        # and we actually have a way to connect to the device
        return (
            self.hass.state is CoreState.running
            and self.connectable
            and self.device.poll_needed(seconds_since_last_poll)
            and bool(
                bluetooth.async_ble_device_from_address(
                    self.hass, service_info.device.address, connectable=True
                )
            )
        )

    async def _async_update(
        self, service_info: bluetooth.BluetoothServiceInfoBleak
    ) -> None:
        """Poll the device."""
        await self.device.update()

    @callback
    @override
    def _async_handle_unavailable(
        self, service_info: bluetooth.BluetoothServiceInfoBleak
    ) -> None:
        """Handle the device going unavailable."""
        super()._async_handle_unavailable(service_info)
        self._was_unavailable = True
        _LOGGER.info("Device %s is unavailable", self.device_name)

    @callback
    @override
    def _async_handle_bluetooth_event(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        """Handle a Bluetooth event."""
        self.ble_device = service_info.device
        if not (
            adv := self.device.parse_advertisement(
                service_info.device, service_info.advertisement
            )
        ):
            return
        self._ready_event.set()
        _LOGGER.debug(
            "%s: Switchbot data: %s", self.ble_device.address, self.device.data
        )
        if not self.device.advertisement_changed(adv) and not self._was_unavailable:
            return
        if self._was_unavailable:
            self._was_unavailable = False
            _LOGGER.info("Device %s is online", self.device_name)
        self.device.update_from_advertisement(adv)
        super()._async_handle_bluetooth_event(service_info, change)

    def data_for(self, channel: int | None) -> dict[str, Any]:
        """Parsed data of the device, or of one channel of a multi-channel relay."""
        if channel is None:
            return self.device.data
        return self.device.get_parsed_data(channel)

    @callback
    def async_start_settings_refresh(self) -> None:
        """Read the settings (spec.refresh) after startup, then every 6 h."""
        if (read := self.spec.refresh) is None:
            return
        entry, first = self.config_entry, True

        async def _refresh(_now: object = None) -> None:
            nonlocal first
            try:
                await read(self.device, first)
            except BLE_ERRORS as err:
                _LOGGER.warning("%s: reading settings failed: %s", self.device_name, err)
                return
            first = False

        @callback
        def _schedule_first(_hass: HomeAssistant) -> None:
            entry.async_on_unload(
                async_call_later(self.hass, self.spec.refresh_delay, _refresh)
            )

        entry.async_on_unload(async_at_started(self.hass, _schedule_first))
        entry.async_on_unload(
            async_track_time_interval(self.hass, _refresh, SETTINGS_REFRESH_INTERVAL)
        )

    async def async_read_vision_history(self) -> dict[str, Any]:
        """Read a bounded snapshot and archive new rows in Home Assistant Activity."""
        if not isinstance(self.device, KeypadVisionBase):
            raise OperationError("Vision history is only available for Keypad Vision devices")
        snapshot = await self.device.read_vision_history()
        await self._archive_vision_history(snapshot["records"], snapshot["end_reached"])
        return snapshot

    def async_start_vision_history_poll(self) -> None:
        """Poll Vision history at the configured interval; the first read is after one interval."""
        if not isinstance(self.device, KeypadVisionBase):
            return
        interval = int(self.config_entry.options.get(
            CONF_VISION_HISTORY_INTERVAL, DEFAULT_VISION_HISTORY_INTERVAL
        ))
        if interval <= 0:
            return

        async def _poll(_now: object) -> None:
            try:
                await self.async_read_vision_history()
            except BLE_ERRORS as err:
                _LOGGER.warning("%s: automatic Vision history read failed: %s", self.device_name, err)

        self.config_entry.async_on_unload(
            async_track_time_interval(self.hass, _poll, timedelta(minutes=interval))
        )

    async def _archive_vision_history(
        self, records: list[dict[str, Any]], end_reached: bool
    ) -> None:
        """Write unseen, privacy-limited rows to Recorder-backed Logbook entries."""
        async with self._vision_history_archive_lock:
            store = entry_store(self.hass)
            section = store.section(self.config_entry.entry_id, "vision_activity")
            logged_keys = section.get("logged_keys", [])
            seen = set(logged_keys) if isinstance(logged_keys, list) else set()
            new_keys = list(logged_keys) if isinstance(logged_keys, list) else []
            if records and not self.hass.services.has_service("logbook", "log"):
                _LOGGER.warning(
                    "%s: Logbook service is unavailable; Vision history was not archived",
                    self.device_name,
                )
                return

            warned_at_limit = bool(section.get("limit_warning", False))
            if not end_reached and not warned_at_limit:
                try:
                    await self.hass.services.async_call(
                        "logbook", "log",
                        {
                            "name": f"{self.device_name} history limit",
                            "message": (
                                "A keypad read reached the ten-record limit; older events may not have "
                                "been archived. Check the Activity panel."
                            ),
                        },
                        blocking=True,
                    )
                except Exception:  # history rows can still be archived independently
                    _LOGGER.warning(
                        "%s: could not archive the Vision history limit notice", self.device_name, exc_info=True
                    )
                else:
                    store.async_set(
                        self.config_entry.entry_id, "vision_activity", "limit_warning", True
                    )
            elif end_reached and warned_at_limit:
                store.async_set(
                    self.config_entry.entry_id, "vision_activity", "limit_warning", None
                )

            for record in sorted(records, key=lambda item: (item["timestamp"], item["sequence"])):
                key = ":".join(str(record[field]) for field in (
                    "timestamp", "sequence", "source_code", "action_code"
                ))
                if key in seen:
                    continue
                device_time = datetime.fromtimestamp(int(record["timestamp"]), tz=UTC).isoformat()
                event_type = str(record["type"]).replace("_", " ")
                source = str(record["source"]).replace("_", " ")
                message = (
                    f"Keypad reported {event_type} via {source}; "
                    f"device time {device_time}; sequence {record['sequence']}"
                )
                try:
                    await self.hass.services.async_call(
                        "logbook", "log",
                        {"name": f"{self.device_name} activity", "message": message},
                        blocking=True,
                    )
                except Exception:  # keep the manual snapshot usable if Logbook is unavailable
                    _LOGGER.warning(
                        "%s: could not archive a Vision history row", self.device_name, exc_info=True
                    )
                    continue
                seen.add(key)
                new_keys.append(key)
                store.async_set(
                    self.config_entry.entry_id, "vision_activity", "logged_keys",
                    new_keys[-512:],
                )

    async def async_wait_ready(self) -> bool:
        """Wait for the device to be ready."""
        with contextlib.suppress(TimeoutError):
            async with asyncio.timeout(DEVICE_STARTUP_TIMEOUT):
                await self._ready_event.wait()
                return True
        return False