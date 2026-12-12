"""Device tracker platform for Meo fiberchannel."""

from __future__ import annotations

from homeassistant.components.device_tracker import ScannerEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MeoConfigEntry, MeoFiberchannelCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create trackers for devices marked ``track: true`` in known_devices.yaml."""
    coordinator = entry.runtime_data
    tracked: set[str] = set()

    @callback
    def _sync_entities() -> None:
        wanted = {
            mac for mac, known in coordinator.known_devices.items() if known.track
        }

        new = wanted - tracked
        if new:
            tracked.update(new)
            async_add_entities(MeoDeviceTracker(coordinator, mac) for mac in new)

        removed = tracked - wanted
        if removed:
            registry = er.async_get(hass)
            for mac in removed:
                # ScannerEntity uses the MAC address as its unique id.
                entity_id = registry.async_get_entity_id(
                    "device_tracker", DOMAIN, mac
                )
                if entity_id:
                    registry.async_remove(entity_id)
            tracked.difference_update(removed)

    _sync_entities()
    entry.async_on_unload(coordinator.async_add_listener(_sync_entities))


class MeoDeviceTracker(CoordinatorEntity[MeoFiberchannelCoordinator], ScannerEntity):
    """A device tracked through the router's DHCP lease table."""

    _attr_has_entity_name = False

    def __init__(self, coordinator: MeoFiberchannelCoordinator, mac: str) -> None:
        super().__init__(coordinator)
        self._mac = mac

    @property
    def entity_registry_enabled_default(self) -> bool:
        """Enable by default.

        ScannerEntity disables itself when the MAC is not known to another
        integration. Here the user explicitly opted in with ``track: true``,
        so the entity must always be enabled.
        """
        return True

    @property
    def name(self) -> str:
        known = self.coordinator.known_devices.get(self._mac)
        return known.name if known else self._mac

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
