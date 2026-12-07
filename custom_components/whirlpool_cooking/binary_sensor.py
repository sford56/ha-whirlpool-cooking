"""Binary sensors for Whirlpool Cooking Sensors (read-only)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CookingConfigEntry
from .entity import CookingEntity, get_path

Raw = dict[str, Any] | None


def _flag(*path: str, invert: bool = False) -> Callable[[Raw], bool | None]:
    def fn(raw: Raw) -> bool | None:
        value = get_path(raw, path)
        if isinstance(value, str):
            lowered = value.lower()
            if lowered in ("on", "true", "locked", "open", "enabled"):
                value = True
            elif lowered in ("off", "false", "unlocked", "closed", "disabled"):
                value = False
            else:
                return None
        if not isinstance(value, bool):
            return None
        return not value if invert else value

    return fn


def _door_open(raw: Raw) -> bool | None:
    value = get_path(raw, ("primaryCavity", "doorStatus"))
    if not isinstance(value, str):
        return None
    return value.lower() == "open"


@dataclass(frozen=True, kw_only=True)
class CookingBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a cooking binary sensor."""

    value_fn: Callable[[Raw], bool | None]


BINARY_SENSORS: tuple[CookingBinarySensorDescription, ...] = (
    CookingBinarySensorDescription(
        key="door",
        device_class=BinarySensorDeviceClass.DOOR,
        value_fn=_door_open,
    ),
    CookingBinarySensorDescription(
        key="oven_light",
        device_class=BinarySensorDeviceClass.LIGHT,
        value_fn=_flag("primaryCavity", "cavityLight"),
    ),
    CookingBinarySensorDescription(
        # Lock device class: on means unlocked.
        key="door_lock",
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=_flag("primaryCavity", "doorLockStatus", invert=True),
    ),
    CookingBinarySensorDescription(
        key="cooktop",
        value_fn=_flag("cooktopStatus"),
    ),
    CookingBinarySensorDescription(
        key="warm_zone",
        value_fn=_flag("warmZoneStatus"),
    ),
    CookingBinarySensorDescription(
        key="probe",
        device_class=BinarySensorDeviceClass.PLUG,
        entity_registry_enabled_default=False,
        value_fn=_flag("primaryCavity", "probeState"),
    ),
    CookingBinarySensorDescription(
        key="remote_start",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_flag("remoteStartEnable"),
    ),
    CookingBinarySensorDescription(
        # Lock device class: on means unlocked.
        key="control_lock",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_flag("hmiControlLockout", invert=True),
    ),
    CookingBinarySensorDescription(
        key="sabbath_mode",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_flag("sabbathMode"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CookingConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    data = entry.runtime_data
    async_add_entities(
        CookingBinarySensor(appliance, data.brand, description)
        for appliance in data.appliances
        for description in BINARY_SENSORS
    )


class CookingBinarySensor(CookingEntity, BinarySensorEntity):
    """A read-only cooking binary sensor."""

    entity_description: CookingBinarySensorDescription

    def __init__(
        self, appliance, brand: str, description: CookingBinarySensorDescription
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(appliance, brand, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the value from the raw state."""
        return self.entity_description.value_fn(self.raw)
