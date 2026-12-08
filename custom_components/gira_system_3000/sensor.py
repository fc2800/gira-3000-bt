"""Sensor platform for Gira System 3000 BT sensors and thermostats."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .gira_ble import GiraPassiveBluetoothDataUpdateCoordinator


@dataclass(frozen=True)
class _Runtime:
    coordinator: GiraPassiveBluetoothDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensors supported by this Gira device type."""
    data = hass.data[DOMAIN][entry.entry_id]
    runtime = _Runtime(coordinator=data["coordinator"])
    device_type = data.get("device_type", entry.data.get("device_type", "sensor"))

    if device_type == "thermostat":
        async_add_entities([GiraThermostatTemperatureSensor(runtime, entry)])
    elif device_type == "sensor":
        async_add_entities(
            [
                GiraTemperatureSensor(runtime, entry),
                GiraBrightnessSensor(runtime, entry),
            ]
        )


class _Base(CoordinatorEntity[GiraPassiveBluetoothDataUpdateCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, runtime: _Runtime, entry: ConfigEntry) -> None:
        super().__init__(runtime.coordinator)
        self._entry = entry
        self._base_name = entry.data.get("name", "Gira Sensor")

    @property
    def available(self) -> bool:
        return bool(self.coordinator.data)


class GiraTemperatureSensor(_Base):
    _attr_device_class = "temperature"
    _attr_native_unit_of_measurement = "°C"
    _attr_state_class = "measurement"

    def __init__(self, runtime: _Runtime, entry: ConfigEntry) -> None:
        super().__init__(runtime, entry)
        self._attr_unique_id = f"{entry.unique_id}_temp"
        self._attr_name = f"{self._base_name} Temperatur"

    @property
    def native_value(self) -> float | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("sensor_temperature")


class GiraBrightnessSensor(_Base):
    _attr_device_class = "illuminance"
    _attr_native_unit_of_measurement = "lx"
    _attr_state_class = "measurement"

    def __init__(self, runtime: _Runtime, entry: ConfigEntry) -> None:
        super().__init__(runtime, entry)
        self._attr_unique_id = f"{entry.unique_id}_lux"
        self._attr_name = f"{self._base_name} Helligkeit"

    @property
    def native_value(self) -> float | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("sensor_brightness")


class GiraThermostatTemperatureSensor(_Base):
    """Expose the thermostat's received room temperature on its existing device."""

    _attr_name = "Raumtemperatur"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, runtime: _Runtime, entry: ConfigEntry) -> None:
        super().__init__(runtime, entry)
        device_id = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{device_id}_room_temperature"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=entry.data.get("name", "Gira Thermostat"),
            manufacturer="Gira",
            model="System 3000 BT Thermostat",
        )

    @property
    def native_value(self) -> float | None:
        """Read the same value as climate.current_temperature without polling."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("current_temperature")
