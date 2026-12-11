"""Vision settings catalogue: manual-only, read-only, model-specific entities."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from homeassistant.const import Platform
import pytest

from custom_components.ha_switchbot_ble import entity as entity_mod
from custom_components.ha_switchbot_ble.catalog import BY_MODEL
from custom_components.ha_switchbot_ble.sbble import Model
from custom_components.ha_switchbot_ble.sbble.devices.keypads.keypad_vision_settings import (
    SETTINGS_KEYS,
)


@pytest.mark.parametrize("model", [Model.KEYPAD_VISION, Model.KEYPAD_VISION_PRO])
def test_vision_catalog(model):
    spec = BY_MODEL[model]
    assert spec.refresh is None
    items = [item for item in spec.entities if item.key.startswith("vision_")]
    assert {item.key for item in items if item.add == "dynamic"} == {
        f"vision_{key}" for key in SETTINGS_KEYS
    }
    assert all(item.set_fn is None and item.poll_fn is None for item in items)
    button = next(item for item in spec.items(Platform.BUTTON) if item.key == "refresh_settings")
    device = SimpleNamespace(read_vision_settings=AsyncMock())
    asyncio.run(button.press_fn(device))
    device.read_vision_settings.assert_awaited_once_with()
    assert not spec.items(Platform.SWITCH)
    assert not spec.items(Platform.NUMBER)
    assert not spec.items(Platform.SELECT)
    root = Path(__file__).parents[1] / "custom_components/ha_switchbot_ble/translations"
    for lang in ("en", "en-GB"):
        translations = json.loads((root / f"{lang}.json").read_text())["entity"]
        for item in items:
            translated = translations[item.platform.value][item.translation_key]
            assert translated["name"]
            if getattr(item, "options", None):
                assert set(item.options) == set(translated["state"])


@pytest.mark.parametrize("model", [Model.KEYPAD_VISION, Model.KEYPAD_VISION_PRO])
def test_dynamic_vision_entities_wait_for_valid_read(model):
    items = [item for item in BY_MODEL[model].entities if item.add == "dynamic"]
    listeners = []
    device = SimpleNamespace(
        data={"vision_backlight_level": None, "vision_key_tone": None},
        subscribe=lambda cb: listeners.append(cb) or (lambda: None),
    )
    added = []
    entity_mod._async_add_when_reported(
        SimpleNamespace(device=device),
        SimpleNamespace(async_on_unload=lambda _: None),
        items,
        MagicMock(side_effect=lambda _coordinator, item: item.key),
        lambda ents: added.extend(ents),
    )
    assert not added
    device.data.update(vision_backlight_level=3, vision_key_tone=False)
    listeners[0]()
    assert set(added) == {"vision_backlight_level", "vision_key_tone"}
    device.data.update(vision_backlight_level=None, vision_key_tone=None)
    listeners[0]()
    assert len(added) == 2
    device.data["vision_key_tone"] = True
    listeners[0]()
    assert len(added) == 2

