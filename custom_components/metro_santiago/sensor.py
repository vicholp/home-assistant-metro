"""Sensors for Metro de Santiago: one per line plus a network summary."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MetroCoordinator
from .network import STATE_ISSUES, STATE_OPERATIONAL, Line


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: MetroCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [
        MetroLineSensor(coordinator, entry, line_id) for line_id in coordinator.data
    ]
    entities.append(MetroSummarySensor(coordinator, entry))
    async_add_entities(entities)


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
