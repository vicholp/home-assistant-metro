"""Pure parser for Metro de Santiago's network status JSON (no Home Assistant imports)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

STATUS_OK = "1"

STATE_OPERATIONAL = "operational"
STATE_ISSUES = "issues"

LINE_NAMES = {
    "l1": "Línea 1",
    "l2": "Línea 2",
    "l3": "Línea 3",
    "l4": "Línea 4",
    "l4a": "Línea 4A",
    "l5": "Línea 5",
    "l6": "Línea 6",
}


class NetworkParseError(ValueError):
    """The payload does not look like the expected Metro status JSON."""


@dataclass(frozen=True)
class Station:
    code: str
    name: str
    status_code: str
    description: str
    description_app: str  # short app text, e.g. "Habilitada"
    message: str
    transfers: tuple[str, ...]

    @property
    def operational(self) -> bool:
        return self.status_code == STATUS_OK


@dataclass(frozen=True)
class Line:
    line_id: str
    name: str
    status_code: str
    message: str
    stations: tuple[Station, ...] = field(default_factory=tuple)

    @property
    def affected_stations(self) -> tuple[Station, ...]:
        return tuple(s for s in self.stations if not s.operational)

    @property
    def state(self) -> str:
        """`operational` only with positive evidence; any other code is `issues`."""
        if self.status_code == STATUS_OK and not self.affected_stations:
            return STATE_OPERATIONAL
        return STATE_ISSUES


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def parse_network(payload: Any) -> dict[str, Line]:
    """Parse the `estadoRedDetalle.php` payload into lines keyed by id (`l1`...)."""
    if not isinstance(payload, dict) or not payload:
        raise NetworkParseError("payload is not a non-empty object")

    lines: dict[str, Line] = {}
    for line_id, raw in payload.items():
        if not isinstance(raw, dict) or "estado" not in raw:
            continue  # ignore unknown top-level keys
        stations = []
        for s in raw.get("estaciones") or []:
            if not isinstance(s, dict) or "estado" not in s:
                continue
            transfers = tuple(
                t.strip().lower() for t in _text(s.get("combinacion")).split(",") if t.strip()
            )
            stations.append(
                Station(
                    code=_text(s.get("codigo")),
                    name=_text(s.get("nombre")),
                    status_code=_text(s.get("estado")),
                    description=_text(s.get("descripcion")),
                    description_app=_text(s.get("descripcion_app")),
                    message=_text(s.get("mensaje")),
                    transfers=transfers,
                )
            )
        message = _text(raw.get("mensaje")) or _text(raw.get("mensaje_app"))
        lines[line_id] = Line(
            line_id=line_id,
            name=LINE_NAMES.get(line_id, line_id.upper()),
            status_code=_text(raw.get("estado")),
            message=message,
            stations=tuple(stations),
        )

    if not lines:
        raise NetworkParseError("no lines found in payload")
    return lines
