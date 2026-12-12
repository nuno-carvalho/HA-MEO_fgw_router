"""Data update coordinator for Meo fiberchannel."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_SCAN_INTERVAL,
    CONF_TRACK_NEW_DEVICES,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TRACK_NEW_DEVICES,
    DOMAIN,
    KNOWN_DEVICES_FILE,
)
from .known_devices import KnownDevice, sync_known_devices
from .router import MeoRouterClient, RouterAuthError, RouterDevice, RouterError

_LOGGER = logging.getLogger(__name__)

type MeoConfigEntry = ConfigEntry[MeoFiberchannelCoordinator]


class MeoFiberchannelCoordinator(DataUpdateCoordinator[dict[str, RouterDevice]]):
    """Poll the router and keep known_devices.yaml in sync."""

    config_entry: MeoConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: MeoConfigEntry, client: MeoRouterClient
    ) -> None:
        minutes = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=minutes),
        )
        self.client = client
        self.known_devices: dict[str, KnownDevice] = {}
        self._known_path = hass.config.path(KNOWN_DEVICES_FILE)

    async def _async_update_data(self) -> dict[str, RouterDevice]:
        try:
            leases = await self.client.async_get_dhcp_leases()
        except RouterAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except RouterError as err:
            raise UpdateFailed(f"Error talking to the router: {err}") from err

        devices = {lease.mac: lease for lease in leases}
        track_new = self.config_entry.options.get(
            CONF_TRACK_NEW_DEVICES, DEFAULT_TRACK_NEW_DEVICES
        )
        self.known_devices = await self.hass.async_add_executor_job(
            sync_known_devices, self._known_path, devices, track_new
        )
        return devices
