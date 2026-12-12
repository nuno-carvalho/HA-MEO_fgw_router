"""Data update coordinator for Meo fiberchannel."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN
from .router import MeoRouterClient, RouterAuthError, RouterDevice, RouterError

_LOGGER = logging.getLogger(__name__)

type MeoConfigEntry = ConfigEntry[MeoFiberchannelCoordinator]


class MeoFiberchannelCoordinator(DataUpdateCoordinator[dict[str, RouterDevice]]):
    """Poll the router's DHCP lease table."""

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

    async def _async_update_data(self) -> dict[str, RouterDevice]:
        try:
            leases = await self.client.async_get_dhcp_leases()
        except RouterAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except RouterError as err:
            raise UpdateFailed(f"Error talking to the router: {err}") from err
        return {lease.mac: lease for lease in leases}
