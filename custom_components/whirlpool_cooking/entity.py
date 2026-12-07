"""Base entity for Whirlpool Cooking Sensors."""

from __future__ import annotations

from typing import Any

from whirlpool.appliance import Appliance

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN


def get_path(data: dict[str, Any] | None, path: tuple[str, ...]) -> Any:
    """Walk the raw state along path; None if any step is missing."""
    value: Any = data
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


class CookingEntity(Entity):
    """A read-only entity backed by the appliance's raw cloud state."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, appliance: Appliance, brand: str, key: str) -> None:
        """Initialize the entity."""
        self._appliance = appliance
        info = appliance.appliance_info
        self._attr_unique_id = f"{appliance.said}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, appliance.said)},
            name=appliance.name or appliance.said,
            manufacturer=brand,
            model=info.model_number,
            serial_number=info.serial_number or None,
            sw_version=get_path(appliance.get_raw_data(), ("systemVersion",)),
        )

    @property
    def raw(self) -> dict[str, Any] | None:
        """Return the appliance's raw state."""
        return self._appliance.get_raw_data()

    def path(self, *path: str) -> Any:
        """Return a value from the raw state."""
        return get_path(self.raw, path)

    @property
    def available(self) -> bool:
        """Available while the appliance is online and has sent state."""
        return bool(self._appliance.get_online()) and self.raw is not None

    async def async_added_to_hass(self) -> None:
        """Subscribe to state pushes."""
        self._appliance.register_attr_callback(self._handle_update)

    async def async_will_remove_from_hass(self) -> None:
        """Unsubscribe from state pushes."""
        self._appliance.unregister_attr_callback(self._handle_update)

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()
