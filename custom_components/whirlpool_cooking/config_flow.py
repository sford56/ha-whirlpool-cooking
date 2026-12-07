"""Config flow for Whirlpool Cooking Sensors."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, WHIRLPOOL_DOMAIN


class WhirlpoolCookingConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the cooking sensors on top of the Whirlpool integration."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm adding the sensors."""
        if not self.hass.config_entries.async_entries(WHIRLPOOL_DOMAIN):
            return self.async_abort(reason="whirlpool_missing")
        if user_input is not None:
            return self.async_create_entry(title="Cooking sensors", data={})
        return self.async_show_form(step_id="user")
