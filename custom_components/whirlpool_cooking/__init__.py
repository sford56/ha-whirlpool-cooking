"""Read-only sensors for Whirlpool/KitchenAid/Maytag ranges and ovens.

The official ``whirlpool`` integration already connects to the appliance cloud
and receives live state for cooking appliances that its library does not model
yet (they land in ``unsupported_appliances``). This integration reuses those
appliance objects from the loaded ``whirlpool`` config entry, so it needs no
login, opens no second connection and never sends commands.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging

from whirlpool.appliance import Appliance

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady

from .const import COOKING_CATEGORY, WHIRLPOOL_DOMAIN

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


@dataclass
class CookingData:
    """Runtime data: the cooking appliances and where they came from."""

    appliances: list[Appliance]
    source_entry: ConfigEntry
    brand: str


type CookingConfigEntry = ConfigEntry[CookingData]


def _cooking_appliances(manager) -> list[Appliance]:
    """Return awsiot cooking appliances the official integration doesn't model."""
    found: dict[str, Appliance] = {}
    candidates = list(getattr(manager, "unsupported_appliances", []))
    candidates += list(getattr(manager, "ovens", []))
    for appliance in candidates:
        info = getattr(appliance, "appliance_info", None)
        if info is None or info.category != COOKING_CATEGORY:
            continue
        # Only appliances that carry the awsiot raw-state API.
        if not hasattr(appliance, "get_raw_data"):
            continue
        found.setdefault(appliance.said, appliance)
    return list(found.values())


async def async_setup_entry(hass: HomeAssistant, entry: CookingConfigEntry) -> bool:
    """Set up the cooking sensors from the loaded Whirlpool entry."""
    source = next(
        (
            e
            for e in hass.config_entries.async_entries(WHIRLPOOL_DOMAIN)
            if e.state is ConfigEntryState.LOADED
        ),
        None,
    )
    if source is None:
        raise ConfigEntryNotReady("The Whirlpool integration is not loaded yet")

    appliances = _cooking_appliances(source.runtime_data)
    if not appliances:
        raise ConfigEntryNotReady(
            "The Whirlpool integration has no cooking appliance on this account yet"
        )

    entry.runtime_data = CookingData(
        appliances=appliances,
        source_entry=source,
        brand=source.data.get("brand", "Whirlpool"),
    )

    # When the Whirlpool entry reloads or unloads, its appliance objects are
    # replaced, so reload this entry to pick up the new ones.
    @callback
    def _source_changed() -> None:
        if source.state is not ConfigEntryState.LOADED:
            _LOGGER.debug("Whirlpool entry is %s, reloading", source.state)
            hass.config_entries.async_schedule_reload(entry.entry_id)

    remove = source.async_on_state_change(_source_changed)

    @callback
    def _remove_listener() -> None:
        try:
            remove()
        except ValueError:
            # Already cleared when the Whirlpool entry unloaded.
            pass

    entry.async_on_unload(_remove_listener)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CookingConfigEntry) -> bool:
    """Unload the cooking sensors."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
