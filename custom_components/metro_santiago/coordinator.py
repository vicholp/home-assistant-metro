"""Data coordinator for Metro de Santiago."""

from __future__ import annotations

from datetime import timedelta
import logging

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import API_URL, DOMAIN, REQUEST_TIMEOUT, USER_AGENT
from .network import Line, NetworkParseError, parse_network

_LOGGER = logging.getLogger(__name__)


class MetroCoordinator(DataUpdateCoordinator[dict[str, Line]]):
    """Polls the Metro status JSON; failures make entities unavailable, never 'operational'."""

    def __init__(self, hass: HomeAssistant, scan_interval: int) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

    async def _async_update_data(self) -> dict[str, Line]:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                API_URL,
                headers={"User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT,
            ) as resp:
                resp.raise_for_status()
                payload = await resp.json(content_type=None)
            return parse_network(payload)
        except (ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Error fetching Metro status: {err}") from err
        except (NetworkParseError, ValueError) as err:
            raise UpdateFailed(f"Unexpected Metro payload: {err}") from err
