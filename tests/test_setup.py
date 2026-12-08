"""Exercise the real HA flow and BLE client with a simulated BLE transport."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
import pytest_asyncio
import voluptuous as vol
from bleak import BleakError
from homeassistant import config_entries
from homeassistant.core import HomeAssistant

from custom_components.gira_system_3000 import config_flow as cf
from custom_components.gira_system_3000 import gira_ble as ble
from custom_components.gira_system_3000 import async_setup, _platforms_for_device_type
from custom_components.gira_system_3000.climate import GiraThermostat
from custom_components.gira_system_3000.const import DOMAIN

ADDRESS = "AA:BB:CC:DD:EE:FF"
FRAMES = {
    "shutter": "69a71215f7032001f6100180",
    "thermostat": "69a71215f7014101fe10010c1a",
    "sensor": "69a71215f7019901ff10010c1a",
}


def info(frame, address=ADDRESS):
    return SimpleNamespace(address=address, name="Gira", manufacturer_data={1412: bytes.fromhex(frame)})


@pytest_asyncio.fixture
async def setup(tmp_path, monkeypatch):
    hass = HomeAssistant(str(tmp_path))
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    flow = cf.GiraSystem3000ConfigFlow()
    flow.hass, flow.handler, flow.flow_id = hass, DOMAIN, "test-flow"
    flow.context = {"source": "user"}
    peer = SimpleNamespace(is_connected=True, write_gatt_char=AsyncMock(), start_notify=AsyncMock())
    async def disconnect():
        peer.is_connected = False
    peer.disconnect = AsyncMock(side_effect=disconnect)
    connect = AsyncMock(return_value=peer)
    monkeypatch.setattr(ble, "establish_connection", connect)
    monkeypatch.setattr(cf.bluetooth, "async_ble_device_from_address", Mock(return_value=object()))
    monkeypatch.setattr(cf.bluetooth, "async_last_service_info", Mock(return_value=None))
    yield SimpleNamespace(hass=hass, flow=flow, peer=peer, connect=connect)
    await hass.async_stop()


@pytest.mark.parametrize("frame,expected", [
    (FRAMES["shutter"], "shutter"),
    (FRAMES["thermostat"], "thermostat"),
    ("6af51215f7006501ff10010644", "thermostat"),
    (FRAMES["sensor"], "sensor"),
    ("69a71215f7019901fe10010c1a", "sensor"),
    ("", None),
    (FRAMES["thermostat"][:-2], None),
    (FRAMES["sensor"] + "00", None),
    (FRAMES["shutter"] + FRAMES["thermostat"], None),
])
def test_identification(frame, expected):
    assert cf.detect_device_type(info(frame)) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("kind,command", [
    ("shutter", "f6032001fd100100"),
    ("thermostat", "f6006501f510010bf4"),
])
async def test_actuator_initialization(setup, kind, command):
    s = setup
    result = await s.flow.async_step_bluetooth(info(FRAMES[kind]))
    assert result["step_id"] == "confirm"
    s.connect.assert_not_awaited()
    data = {"name": "Test", "pairing_mode": True}
    if kind == "thermostat":
        data["target_temperature"] = 20.2
    result = await s.flow.async_step_confirm(result["data_schema"](data))
    assert result["type"] == "create_entry"
    assert result["data"] == {"address": ADDRESS, "name": "Test", "device_type": kind}
    assert s.connect.call_args.kwargs["pair"] is True
    assert s.peer.write_gatt_char.call_args.args[1] == bytes.fromhex(command)
    assert s.peer.write_gatt_char.call_args.kwargs["response"] is True
    s.peer.disconnect.assert_awaited_once()
    assert not s.peer.is_connected


@pytest.mark.asyncio
async def test_sensor_stays_passive(setup):
    result = await setup.flow.async_step_bluetooth(info(FRAMES["sensor"]))
    assert set(str(key) for key in result["data_schema"].schema) == {"name"}
    result = await setup.flow.async_step_confirm({"name": "Sensor"})
    assert result["type"] == "create_entry"
    setup.connect.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("pairing_mode", [False, None])
async def test_no_command_before_confirmation(setup, pairing_mode):
    await setup.flow.async_step_bluetooth(info(FRAMES["shutter"]))
    result = await setup.flow.async_step_confirm({"name": "Test", "pairing_mode": pairing_mode})
    assert result["errors"] == {"base": "activate_pairing"}
    setup.connect.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("error,expected", [
    (BleakError("pairing failed"), "pairing_failed"),
    (TimeoutError(), "pairing_failed"),
    (NotImplementedError(), "pairing_not_supported"),
])
async def test_failed_connection_does_not_create_entry(setup, error, expected):
    setup.connect.side_effect = error
    await setup.flow.async_step_bluetooth(info(FRAMES["shutter"]))
    result = await setup.flow.async_step_confirm({"name": "Test", "pairing_mode": True})
    assert result["type"] == "form"
    assert result["errors"] == {"base": expected}


@pytest.mark.asyncio
async def test_write_failure_closes_connection(setup):
    setup.peer.write_gatt_char.side_effect = BleakError("write failed")
    await setup.flow.async_step_bluetooth(info(FRAMES["shutter"]))
    result = await setup.flow.async_step_confirm({"name": "Test", "pairing_mode": True})
    assert result["errors"] == {"base": "pairing_failed"}
    assert not setup.peer.is_connected


@pytest.mark.asyncio
async def test_cancellation_closes_connection(setup):
    setup.peer.write_gatt_char.side_effect = asyncio.CancelledError()
    await setup.flow.async_step_bluetooth(info(FRAMES["shutter"]))
    with pytest.raises(asyncio.CancelledError):
        await setup.flow.async_step_confirm({"name": "Test", "pairing_mode": True})
    assert not setup.peer.is_connected


@pytest.mark.asyncio
async def test_nonconnectable_actuator(setup, monkeypatch):
    monkeypatch.setattr(cf.bluetooth, "async_ble_device_from_address", Mock(return_value=None))
    await setup.flow.async_step_bluetooth(info(FRAMES["shutter"]))
    result = await setup.flow.async_step_confirm({"name": "Test", "pairing_mode": True})
    assert result["errors"] == {"base": "cannot_connect"}
    setup.connect.assert_not_awaited()


@pytest.mark.asyncio
async def test_duplicate_address_and_selection(setup, monkeypatch):
    existing = SimpleNamespace(data={"address": ADDRESS.lower()}, unique_id=ADDRESS.lower())
    monkeypatch.setattr(setup.flow, "_async_current_entries", lambda: [existing])
    assert (await setup.flow.async_step_bluetooth(info(FRAMES["shutter"])))["reason"] == "already_configured"
    monkeypatch.setattr(cf.bluetooth, "async_discovered_service_info", lambda *a, **k: [info(FRAMES["shutter"])])
    assert (await setup.flow.async_step_user())["step_id"] == "scan"
    setup.connect.assert_not_awaited()


@pytest.mark.asyncio
async def test_unknown_frame_waits_passively(setup, monkeypatch):
    await setup.flow.async_step_bluetooth(info("0000"))
    wait = AsyncMock(side_effect=TimeoutError())
    monkeypatch.setattr(cf.bluetooth, "async_process_advertisements", wait)
    result = await setup.flow.async_step_identify({})
    assert result["errors"] == {"base": "not_identified"}
    wait.side_effect = None
    wait.return_value = info(FRAMES["shutter"])
    assert (await setup.flow.async_step_identify({}))["step_id"] == "confirm"
    setup.connect.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("temperature", [4, 31, float("inf"), float("nan")])
async def test_invalid_setpoint_rejected(setup, temperature):
    result = await setup.flow.async_step_bluetooth(info(FRAMES["thermostat"]))
    with pytest.raises(vol.Invalid):
        result["data_schema"]({"name": "Test", "pairing_mode": True, "target_temperature": temperature})


@pytest.mark.asyncio
async def test_manual_connection_and_idle_release(setup):
    client = ble.GiraBLEClient(setup.hass, ADDRESS, "Test")
    await client.send_command(None)
    setup.peer.write_gatt_char.assert_not_awaited()
    assert client.connected and client._idle_disconnect_handle is None
    await client.send_shutter_stop_command()
    assert client._idle_disconnect_handle is None
    await client.async_disconnect()
    assert not client.connected
    setup.peer.is_connected = True
    await client.send_shutter_stop_command()
    assert client._idle_disconnect_handle is not None
    assert client._idle_disconnect_handle.when() - setup.hass.loop.time() == pytest.approx(15, abs=1)
    await client.async_close()
    assert client._idle_disconnect_handle is None


@pytest.mark.parametrize("raw,expected", [(0x0C1A, 21), (0x0644, 16.04), (0x87CE, -0.5), (0x7FFF, None)])
def test_temperature_frames(raw, expected):
    assert ble._thermo_decode_temp_u16(raw) == expected


@pytest.mark.parametrize("current,target,expected", [(20, 21, "heating"), (20, 20, "idle"), (20, 19, "idle"), (None, 20, None)])
def test_demand_is_estimated(current, target, expected):
    entity = SimpleNamespace(current_temperature=current, target_temperature=target)
    assert GiraThermostat.hvac_action.fget(entity) == expected


@pytest.mark.asyncio
async def test_actions_registered_with_real_ha(setup):
    assert await async_setup(setup.hass, {})
    assert setup.hass.services.has_service(DOMAIN, "ble_connect")
    assert setup.hass.services.has_service(DOMAIN, "ble_disconnect")
    assert _platforms_for_device_type("thermostat") == ["climate", "sensor"]


def test_translations_cover_every_form():
    folder = Path(__file__).parents[1] / "custom_components/gira_system_3000"
    strings = json.loads((folder / "strings.json").read_text())
    for language in ("en", "de"):
        translated = json.loads((folder / f"translations/{language}.json").read_text())
        assert translated["config"]["step"].keys() == strings["config"]["step"].keys()
        assert translated["config"]["error"].keys() == strings["config"]["error"].keys()
