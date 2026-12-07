"""Diagnostics for Whirlpool Cooking Sensors."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import CookingConfigEntry

TO_REDACT = {"Serial", "serial_number", "said", "thingName", "thingArn", "sessionId"}


def _capabilities(source_manager: Any, part: str | None) -> Any:
    try:
        cache = source_manager._aws_appliances_manager._capability_downloader._cache  # noqa: SLF001
    except AttributeError:
        return None
    return cache.get(part) if part else None


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: CookingConfigEntry
) -> dict[str, Any]:
    """Return raw state and capability file for each cooking appliance."""
    data = entry.runtime_data
    appliances = {}
    for index, appliance in enumerate(data.appliances):
        info = appliance.appliance_info
        thing_attrs = (info.raw_info or {}).get("attributes", {})
        part = thing_attrs.get("CapabilityPartNumber")
        appliances[f"appliance_{index}"] = {
            "name": appliance.name,
            "category": info.category,
            "model_number": info.model_number,
            "online": appliance.get_online(),
            "capability_part_number": part,
            "raw_info": async_redact_data(info.raw_info or {}, TO_REDACT),
            "state": async_redact_data(appliance.get_raw_data() or {}, TO_REDACT),
            "capabilities": _capabilities(data.source_entry.runtime_data, part),
        }
    return {"brand": data.brand, "appliances": appliances}
