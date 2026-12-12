"""Device tracker platform for Meo fiberchannel."""

from __future__ import annotations

from homeassistant.components.device_tracker import ScannerEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_TRACK_NEW_DEVICES, DEFAULT_TRACK_NEW_DEVICES
from .coordinator import MeoConfigEntry, MeoFiberchannelCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create one tracker per MAC address listed by the router.

    Home Assistant disables these entities by default (the MAC is not known to
    another integration); the user enables the ones to follow in the UI.
    """
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new_devices() -> None:
        new = set(coordinator.data) - known
        if new:
            known.update(new)
            async_add_entities(
                MeoDeviceTracker(coordinator, mac) for mac in sorted(new)
            )

    _add_new_devices()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_devices))


class MeoDeviceTracker(CoordinatorEntity[MeoFiberchannelCoordinator], ScannerEntity):
    """A device tracked through the router's DHCP lease table."""

    _attr_has_entity_name = False

    def __init__(self, coordinator: MeoFiberchannelCoordinator, mac: str) -> None:
        super().__init__(coordinator)
        self._mac = mac
        device = coordinator.data.get(mac)
        self._attr_name = (device.hostname if device else "") or mac

    @property
    def entity_registry_enabled_default(self) -> bool:
        """Entities start disabled; the user enables the ones to follow.

        The base class enables the entity when another integration already
        knows the MAC. That would create devices for this config entry while
        it is being added, and Home Assistant would then show its "devices
        found" dialog. Starting everything disabled avoids that.
        """
        options = self.coordinator.config_entry.options
        return bool(options.get(CONF_TRACK_NEW_DEVICES, DEFAULT_TRACK_NEW_DEVICES))

    @property
    def mac_address(self) -> str:
        return self._mac

    @property
    def is_connected(self) -> bool:
        device = self.coordinator.data.get(self._mac)
        return bool(device and device.active)

    @property
    def ip_address(self) -> str | None:
        device = self.coordinator.data.get(self._mac)
        return device.ip if device else None

    @property
    def hostname(self) -> str | None:
        device = self.coordinator.data.get(self._mac)
        return (device.hostname or None) if device else None
