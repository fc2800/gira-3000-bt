"""Discover Gira devices and verify actuator setup after physical activation."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from bleak import BleakError
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.device_registry import format_mac
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import (
    DOMAIN,
    GIRA_MANUFACTURER_ID,
    SENSOR_BRIGHTNESS_PREFIX,
    SENSOR_FRAME_LENGTH,
    SENSOR_TEMPERATURE_PREFIX,
    SHUTTER_POS_PREFIX,
    THERMO_CURRENT_TEMP_PREFIX,
    THERMO_TARGET_TEMP_PREFIX,
)
from .gira_ble import GiraBLEClient
from .shutter_geometry import GEOMETRY_OPTIONS

_LOGGER = logging.getLogger(__name__)
DEVICE_TYPES = {
    "shutter": "Shutter / Jalousie",
    "thermostat": "Thermostat",
    "sensor": "Sensor",
}
_FRAMES = {
    "shutter": ((SHUTTER_POS_PREFIX, 1),),
    "thermostat": ((THERMO_CURRENT_TEMP_PREFIX, 2), (THERMO_TARGET_TEMP_PREFIX, 2)),
    "sensor": ((SENSOR_TEMPERATURE_PREFIX, 2), (SENSOR_BRIGHTNESS_PREFIX, 2)),
}


def detect_device_type(info: BluetoothServiceInfoBleak) -> str | None:
    """Recognize complete supported telegrams, never the MAC or name alone."""
    payload = info.manufacturer_data.get(GIRA_MANUFACTURER_ID, b"")
    matches = set()
    for device_type, frames in _FRAMES.items():
        for prefix, size in frames:
            offset = payload.find(prefix)
            if offset < 0 or len(payload) < offset + len(prefix) + size:
                continue
            if device_type == "sensor" and (
                len(payload) != SENSOR_FRAME_LENGTH or offset != 4
            ):
                continue
            matches.add(device_type)
    return matches.pop() if len(matches) == 1 else None


class GiraSystem3000ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Keep discovery passive until the user activates pairing on the device."""

    VERSION = 1
    MINOR_VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return GiraShutterOptionsFlow()

    def __init__(self) -> None:
        self._discovered_device_info: BluetoothServiceInfoBleak | None = None
        self._discovered_address: str | None = None
        self._discovered_name: str | None = None
        self._device_type: str | None = None

    def _is_configured(self, address: str) -> bool:
        return any(
            format_mac(entry.data.get("address", entry.unique_id or ""))
            == format_mac(address)
            for entry in self._async_current_entries()
        )

    async def _select_device(
        self, info: BluetoothServiceInfoBleak, *, raise_on_progress: bool = True
    ) -> FlowResult:
        if self._is_configured(info.address):
            return self.async_abort(reason="already_configured")
        await self.async_set_unique_id(
            format_mac(info.address), raise_on_progress=raise_on_progress
        )
        self._abort_if_unique_id_configured()
        self._discovered_device_info = info
        self._discovered_address = info.address.upper()
        self._discovered_name = info.name or f"Gira {info.address[-5:]}"
        self._device_type = detect_device_type(info)
        self.context["title_placeholders"] = {
            "name": self._discovered_name,
            "address": self._discovered_address,
        }
        return await self.async_step_identify()

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        if GIRA_MANUFACTURER_ID not in discovery_info.manufacturer_data:
            return self.async_abort(reason="not_supported")
        return await self._select_device(discovery_info)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        devices = {
            info.address.upper(): info
            for info in bluetooth.async_discovered_service_info(self.hass, connectable=False)
            if GIRA_MANUFACTURER_ID in info.manufacturer_data
            and not self._is_configured(info.address)
        }
        errors = {}
        if user_input is not None:
            if info := devices.get(user_input.get("address", "").upper()):
                return await self._select_device(info, raise_on_progress=False)
            errors["base"] = "device_not_found"
        if not devices:
            return self.async_show_form(step_id="scan", data_schema=vol.Schema({}))
        choices = {
            address: f"{info.name or 'Gira'} ({address})"
            for address, info in sorted(devices.items())
        }
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("address"): vol.In(choices)}),
            errors=errors,
        )

    async def async_step_scan(self, user_input=None) -> FlowResult:
        return await self.async_step_user()

    async def async_step_identify(self, user_input=None) -> FlowResult:
        info = bluetooth.async_last_service_info(
            self.hass, self._discovered_address, connectable=False
        ) or self._discovered_device_info
        self._device_type = self._device_type or detect_device_type(info)
        errors = {}
        if self._device_type is None and user_input is not None:
            try:
                info = await bluetooth.async_process_advertisements(
                    self.hass,
                    lambda info: detect_device_type(info) is not None,
                    {"address": self._discovered_address, "connectable": False},
                    bluetooth.BluetoothScanningMode.ACTIVE,
                    20,
                )
                self._device_type = detect_device_type(info)
            except TimeoutError:
                errors["base"] = "not_identified"
        if self._device_type is not None:
            return await self.async_step_confirm()
        return self.async_show_form(
            step_id="identify",
            data_schema=vol.Schema({}),
            description_placeholders={"address": self._discovered_address},
            errors=errors,
        )

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if self._device_type is None:
            return await self.async_step_identify()
        errors = {}
        if user_input is not None:
            if self._is_configured(self._discovered_address):
                return self.async_abort(reason="already_configured")
            self._discovered_name = user_input["name"]
            if self._device_type != "sensor" and not user_input.get("pairing_mode"):
                errors["base"] = "activate_pairing"
            else:
                if self._device_type != "sensor":
                    if bluetooth.async_ble_device_from_address(
                        self.hass, self._discovered_address, connectable=True
                    ) is None:
                        errors["base"] = "cannot_connect"
                    else:
                        try:
                            await self._pair_and_test(user_input)
                        except NotImplementedError:
                            errors["base"] = "pairing_not_supported"
                        except (BleakError, UpdateFailed, TimeoutError) as err:
                            _LOGGER.warning("Setup failed for %s: %s", self._discovered_address, err)
                            errors["base"] = "pairing_failed"
                if not errors:
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=self._discovered_name,
                        data={
                            "address": self._discovered_address,
                            "name": self._discovered_name,
                            "device_type": self._device_type,
                        },
                    )

        schema = {vol.Required("name", default=self._discovered_name): str}
        if self._device_type != "sensor":
            schema[vol.Required("pairing_mode", default=False)] = bool
        if self._device_type == "thermostat":
            schema[vol.Required("target_temperature")] = vol.All(
                vol.Coerce(float), vol.Range(min=5, max=30)
            )
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema(schema),
            description_placeholders={
                "address": self._discovered_address,
                "device_type": DEVICE_TYPES[self._device_type],
            },
            errors=errors,
        )

    async def _pair_and_test(self, user_input: dict[str, Any]) -> None:
        """Use the existing pair-on-command path and release its connection."""
        client = GiraBLEClient(self.hass, self._discovered_address, self._discovered_name)
        try:
            async with asyncio.timeout(50):
                if self._device_type == "shutter":
                    await client.send_shutter_stop_command()
                else:
                    await client.send_thermostat_set_target_temperature(
                        user_input["target_temperature"]
                    )
        finally:
            await client.async_close()


class GiraShutterOptionsFlow(config_entries.OptionsFlow):
    """Configure the optional geometric correction per shutter."""

    async def async_step_init(self, user_input=None):
        if self.config_entry.data.get("device_type", "shutter") != "shutter":
            return self.async_abort(reason="not_a_shutter")
        self.context["title_placeholders"] = {"name": self.config_entry.title}
        errors = {}
        values = dict(self.config_entry.options)
        if user_input is not None:
            from math import isfinite

            values.update(user_input)
            for key, (default, minimum, maximum) in GEOMETRY_OPTIONS.items():
                try:
                    value = float(values.get(key, default))
                    if not isfinite(value) or not minimum <= value <= maximum:
                        raise ValueError
                except (TypeError, ValueError, OverflowError):
                    errors[key] = "invalid_dimension"
                else:
                    values[key] = value
            if not errors:
                return self.async_create_entry(title="", data=values)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(key, default=values.get(key, default)): vol.All(
                    vol.Coerce(float), vol.Range(min=minimum, max=maximum)
                )
                for key, (default, minimum, maximum) in GEOMETRY_OPTIONS.items()
            }),
            description_placeholders={"name": self.config_entry.title},
            errors=errors,
        )
