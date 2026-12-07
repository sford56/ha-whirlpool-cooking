"""Sensors for Whirlpool Cooking Sensors (read-only)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import CookingConfigEntry
from .entity import CookingEntity, get_path

Raw = dict[str, Any] | None

# Epoch seconds before this are durations or placeholders, not timestamps.
_MIN_EPOCH = 1_000_000_000


def _str(*path: str) -> Callable[[Raw], str | None]:
    def fn(raw: Raw) -> str | None:
        value = get_path(raw, path)
        return value.lower() if isinstance(value, str) and value else None

    return fn


def _num(*path: str, zero_is_none: bool = False) -> Callable[[Raw], float | None]:
    def fn(raw: Raw) -> float | None:
        value = get_path(raw, path)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if zero_is_none and value == 0:
            return None
        return value

    return fn


def _ends_at(*path: str) -> Callable[[Raw], datetime | None]:
    def fn(raw: Raw) -> datetime | None:
        value = get_path(raw, path)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if value < _MIN_EPOCH:
            return None
        return dt_util.utc_from_timestamp(value)

    return fn


def _recipe(raw: Raw) -> str | None:
    value = get_path(raw, ("primaryCavity", "recipeId"))
    if not isinstance(value, str):
        return None
    return value or "none"


def _temp_unit(raw: Raw) -> str:
    unit = get_path(raw, ("temperatureUnit",))
    if isinstance(unit, str) and unit.lower() in ("c", "celsius"):
        return UnitOfTemperature.CELSIUS
    return UnitOfTemperature.FAHRENHEIT


@dataclass(frozen=True, kw_only=True)
class CookingSensorDescription(SensorEntityDescription):
    """Describes a cooking sensor."""

    value_fn: Callable[[Raw], Any]
    temperature: bool = False


SENSORS: tuple[CookingSensorDescription, ...] = (
    CookingSensorDescription(
        key="oven_state",
        value_fn=_str("primaryCavity", "cavityState"),
    ),
    CookingSensorDescription(
        key="cook_status",
        value_fn=_str("primaryCavity", "recipeExecutionState"),
    ),
    CookingSensorDescription(
        key="cook_mode",
        value_fn=_recipe,
    ),
    CookingSensorDescription(
        key="oven_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        temperature=True,
        suggested_display_precision=0,
        value_fn=_num("primaryCavity", "ovenDisplayTemperature"),
    ),
    CookingSensorDescription(
        key="target_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        temperature=True,
        suggested_display_precision=0,
        value_fn=_num("primaryCavity", "targetTemperature", zero_is_none=True),
    ),
    CookingSensorDescription(
        key="cook_timer_state",
        value_fn=_str("primaryCavity", "cookTimer", "state"),
    ),
    CookingSensorDescription(
        key="cook_timer_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=_num("primaryCavity", "cookTimer", "time", zero_is_none=True),
    ),
    CookingSensorDescription(
        key="cook_timer_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_ends_at("primaryCavity", "cookTimer", "timeComplete"),
    ),
    CookingSensorDescription(
        key="delay_timer_state",
        entity_registry_enabled_default=False,
        value_fn=_str("primaryCavity", "delayTimer", "state"),
    ),
    CookingSensorDescription(
        key="probe_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        temperature=True,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=_num("primaryCavity", "probeTemperature", zero_is_none=True),
    ),
    CookingSensorDescription(
        key="probe_target_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        temperature=True,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=_num("primaryCavity", "probeTargetTemperature", zero_is_none=True),
    ),
    CookingSensorDescription(
        key="appliance_clock",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_ends_at("currentTime"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CookingConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    data = entry.runtime_data
    async_add_entities(
        CookingSensor(appliance, data.brand, description)
        for appliance in data.appliances
        for description in SENSORS
    )


class CookingSensor(CookingEntity, SensorEntity):
    """A read-only cooking sensor."""

    entity_description: CookingSensorDescription

    def __init__(self, appliance, brand: str, description: CookingSensorDescription) -> None:
        """Initialize the sensor."""
        super().__init__(appliance, brand, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the value from the raw state."""
        return self.entity_description.value_fn(self.raw)

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Temperatures follow the unit the appliance reports."""
        if self.entity_description.temperature:
            return _temp_unit(self.raw)
        return self.entity_description.native_unit_of_measurement
