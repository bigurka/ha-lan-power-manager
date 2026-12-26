"""Device counters of the inventory: total, online and offline.

Ignored devices and the ones matched by a hide rule are not counted, as in the panel list.
The values follow the scans, so they add no traffic of their own.
"""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import COUNTERS, SIGNAL_DEVICES_UPDATED
from .entity import HUB_IDENTIFIER, unique_id
from .manager import NetworkManager

_ICONS = {"total": "mdi:devices", "online": "mdi:lan-connect", "offline": "mdi:lan-disconnect"}


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(LanPowerCounter(entry.runtime_data, kind) for kind in COUNTERS)


class LanPowerCounter(SensorEntity):
    """One count over the devices of the inventory."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, manager: NetworkManager, kind: str) -> None:
        self._manager = manager
        self._kind = kind
        self._attr_translation_key = f"devices_{kind}"
        self._attr_icon = _ICONS[kind]
        self._attr_unique_id = unique_id(manager.entry, "hub", kind)
        self._attr_device_info = DeviceInfo(identifiers={HUB_IDENTIFIER})

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_DEVICES_UPDATED, self.async_write_ha_state)
        )

    @property
    def native_value(self) -> int:
        store = self._manager.store
        devices = [d for d in store.devices.values() if not d.ignored and store.hidden_by(d) is None]
        if self._kind == "total":
            return len(devices)
        online = self._kind == "online"
        return sum(d.online is online for d in devices)
