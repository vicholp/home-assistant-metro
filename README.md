# Metro de Santiago (Home Assistant)

Integración personalizada de Home Assistant con el estado de las líneas y estaciones del Metro de Santiago.

## Fuente de datos

`https://www.metro.cl/api/estadoRedDetalle.php`: el JSON que usa el sitio de Metro. **No es una API oficial documentada**: no tiene contrato y puede cambiar sin aviso.

## Entidades

- `sensor.metro_de_santiago_linea_*` (L1–L6 y L4A): `operational` o `issues`.
  Atributos: `message`, `status_code`, `stations_total`, `affected_stations`.
- `sensor.metro_de_santiago_estaciones_afectadas`: cantidad de estaciones con problemas y `lines_with_issues`.

## Comportamiento

- Una línea es `operational` solo si Metro marca la línea y todas sus estaciones con estado `"1"`. Cualquier otro código cuenta como `issues`.
- Si la fuente no responde o el formato cambia, las entidades quedan `unavailable`. Nunca se asume "operativa" sin evidencia.
- Intervalo por defecto: 120 s (mínimo 60 s, configurable en *Configurar*). Se envía un User-Agent identificable.

## Pendiente

- Cierre por horario: aún no se verificó qué devuelve el JSON fuera del horario de servicio.
- Códigos de estado distintos de `"1"` no están documentados.

## Instalación (HACS)

*Repositorios personalizados* → URL de este repo → categoría **Integración**. Reinicia y añade **Metro de Santiago** en *Dispositivos y servicios*.

## Desarrollo

```
python3 -m unittest discover -s tests
```

Los tests cubren el parser (`network.py`), que no depende de Home Assistant.

## Entorno de pruebas (Docker)

```
cd dev && docker compose up -d   # HA en http://localhost:8123 (solo localhost)
```

Monta `custom_components/metro_santiago` en solo lectura. El estado de HA queda en `dev/config/` (ignorado por git). Verificado: con la fuente caída las entidades quedan `unavailable`, y se recuperan al volver.

## Licencia

MIT
