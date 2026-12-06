"""Sensors for Metro de Santiago: one per line, a network summary, and one per station (disabled by default)."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MetroCoordinator
from .network import STATE_ISSUES, STATE_OPERATIONAL, Line, Station


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: MetroCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [
        MetroLineSensor(coordinator, entry, line_id) for line_id in coordinator.data
    ]
    entities.append(MetroSummarySensor(coordinator, entry))
    async_add_entities(entities)

    # One sensor per station, created disabled: the user enables only the ones they care about.
    known: set[tuple[str, str]] = set()

    @callback
    def _add_new_stations() -> None:
        new = [
            MetroStationSensor(coordinator, entry, line_id, st.code)
            for line_id, line in coordinator.data.items()
            for st in line.stations
            if st.code and (line_id, st.code) not in known
        ]
        known.update((e.line_id, e.station_code) for e in new)
        if new:
            async_add_entities(new)

    _add_new_stations()
    # A station that first appears in a later update (e.g. a new one opens) also gets an entity.
    entry.async_on_unload(coordinator.async_add_listener(_add_new_stations))


class _MetroEntity(CoordinatorEntity[MetroCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MetroCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Metro de Santiago",
            manufacturer="Metro de Santiago",
            entry_type=DeviceEntryType.SERVICE,
        )


class MetroLineSensor(_MetroEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATE_OPERATIONAL, STATE_ISSUES]
    _attr_translation_key = "line_status"

    def __init__(self, coordinator: MetroCoordinator, entry: ConfigEntry, line_id: str) -> None:
        super().__init__(coordinator, entry)
        self._line_id = line_id
        self._attr_unique_id = f"{entry.entry_id}_{line_id}"
        self._attr_name = coordinator.data[line_id].name

    @property
    def _line(self) -> Line | None:
        return self.coordinator.data.get(self._line_id) if self.coordinator.data else None

    @property
    def available(self) -> bool:
        return super().available and self._line is not None

    @property
    def native_value(self) -> str | None:
        return self._line.state if self._line else None

    @property
    def extra_state_attributes(self) -> dict:
        if not (line := self._line):
            return {}
        return {
            "message": line.message,
            "status_code": line.status_code,
            "stations_total": len(line.stations),
            "affected_stations": [
                {
                    "code": s.code,
                    "name": s.name,
                    "status_code": s.status_code,
                    "description": s.description,
                    "message": s.message,
                }
                for s in line.affected_stations
            ],
        }


class MetroSummarySensor(_MetroEntity, SensorEntity):
    _attr_translation_key = "affected_stations"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: MetroCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_affected_stations"

    @property
    def native_value(self) -> int:
        return sum(len(line.affected_stations) for line in self.coordinator.data.values())

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "lines_with_issues": [
                line.name
                for line in self.coordinator.data.values()
                if line.state != STATE_OPERATIONAL
            ]
        }


class MetroStationSensor(_MetroEntity, SensorEntity):
    """Status of one station. Disabled by default (about 140 of them)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATE_OPERATIONAL, STATE_ISSUES]
    _attr_translation_key = "line_status"  # reuse the operational/issues state labels
    _attr_entity_registry_enabled_default = False

    def __init__(
        self, coordinator: MetroCoordinator, entry: ConfigEntry, line_id: str, station_code: str
    ) -> None:
        super().__init__(coordinator, entry)
        self.line_id = line_id
        self.station_code = station_code
        self._attr_unique_id = f"{entry.entry_id}_station_{line_id}_{station_code}"
        self._attr_name = self._station.name if self._station else f"{line_id} {station_code}"

    @property
    def _station(self) -> Station | None:
        line = self.coordinator.data.get(self.line_id) if self.coordinator.data else None
        if not line:
            return None
        return next((s for s in line.stations if s.code == self.station_code), None)

    @property
    def available(self) -> bool:
        return super().available and self._station is not None

    @property
    def native_value(self) -> str | None:
        if not (st := self._station):
            return None
        # Same rule as lines: only code "1" is operational, anything else is `issues`.
        return STATE_OPERATIONAL if st.operational else STATE_ISSUES

    @property
    def extra_state_attributes(self) -> dict:
        if not (st := self._station):
            return {}
        return {
            "line": self.coordinator.data[self.line_id].name,
            "code": st.code,
            "status_code": st.status_code,
            "description": st.description,
            "description_app": st.description_app,
            "message": st.message,
            "transfers": [t.upper() for t in st.transfers],
        }
