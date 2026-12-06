# Metro de Santiago (Home Assistant)

> ## ⚠️ NO LO USES
> **Este proyecto está 100% generado y mantenido por IA (Claude), sin revisión humana línea a línea.**
> No está pensado para que lo use nadie. No lo instales, no lo recomiendes, no dependas de él.
> No hay soporte, ni garantías, ni estabilidad: puede romperse, cambiar o desaparecer sin aviso.
> No se atienden issues ni PRs.
> Es público solo porque es un espejo de un repo personal de experimentación.
>
> **Este README está escrito para el agente (Claude), no para humanos.**
> Es el contexto para retomar el trabajo: qué hay, qué se decidió y por qué, qué falta, qué no tocar.

## Qué es

Integración custom de HA (`metro_santiago`) con el estado de líneas y estaciones del Metro de Santiago. Sin credenciales, un solo config entry.

## Fuente

`https://www.metro.cl/api/estadoRedDetalle.php`: JSON que usa el sitio de Metro. **No oficial, sin contrato**, puede cambiar. `estado == "1"` = operativo; cualquier otro código cuenta como `issues`.

## Estructura

- `custom_components/metro_santiago/network.py`: parser puro (sin imports de HA). Es lo que cubren los tests.
- `coordinator.py`: `DataUpdateCoordinator`. Cualquier fallo → `UpdateFailed` → entidades `unavailable`.
- `sensor.py`: un enum sensor por línea (`operational`/`issues`, L1–L6 y L4A) + sensor de estaciones afectadas + **un sensor por estación (143, deshabilitados por defecto)**. El usuario habilita solo los que le interesan en *Entidades*; HA recarga la integración al habilitar uno. Estaciones nuevas que aparezcan después reciben entidad automáticamente (también deshabilitada).
- `config_flow.py`: una sola instancia + options flow (`scan_interval`, 60–3600 s, default 120).

## Estaciones

- El JSON trae por estación: `nombre` (las de combinación llevan sufijo de línea, ej. "San Pablo L1"), `codigo` (único), `estado`, `descripcion`, `descripcion_app`, `combinacion`, `mensaje`.
- `unique_id` = `<entry>_station_<línea>_<código>`. Mismo criterio que las líneas: solo `"1"` es `operational`.
- Verificado en HA real: 143 entidades creadas deshabilitadas, al habilitar `sensor.metro_de_santiago_toesca` queda `operational` con atributos (`line`, `code`, `status_code`, `description`, `description_app`, `message`, `transfers`).
- Pendiente por decisión del dueño: un estado `closed` explícito para el código `2`; esperar a verlo en datos reales.
- Referencia pública: `tobalowar/metro-santiago-ha` (GitHub) hace lo mismo con la misma fuente, pero crea todas las entidades habilitadas, usa el código como estado entero y consulta cada 60 s. Su README muestra una estación con `estado: 2` y `descripcion_app: "Cierre temporal"`: indicio (de una muestra de un tercero, **no verificado por mí**) de que `2` = cierre temporal. No se usa para decidir nada todavía.

## Decisiones (no revertir sin motivo)

- Una línea es `operational` solo si la línea y todas sus estaciones tienen `estado == "1"`.
- Nunca asumir "operativa" sin evidencia: error de red o formato inesperado = `unavailable`, no `operational`.
- User-Agent identificable (`const.USER_AGENT`).

## Pendiente / sin verificar

- Qué devuelve el JSON fuera del horario de servicio (cierre nocturno).
- Significado de códigos de estado distintos de `"1"` (posible `2` = cierre temporal según el repo de referencia; sin confirmar).

## Probar

```
python3 -B -m unittest discover -s tests          # parser
cd dev && docker compose up -d                    # HA en 127.0.0.1:8123, estado en dev/config/ (gitignored)
```

El HA de dev monta la integración en solo lectura. Para probar junto a `dmc`, montar ambos `custom_components/*` en el mismo `/config`. El estado de HA lo escribe root: para editarlo, usar un contenedor (`docker run -i -v ...`), no el usuario normal.

Verificado en HA real: setup, 8 sensores, y con la fuente caída quedan `unavailable` y se recuperan.

## Repo y mirror

- Fuente: GitLab `vicho-dev/slop/home-assistant/metro-santiago`. Espejo público: GitHub `vicholp/home-assistant-metro`.
- CI (`.gitlab-ci.yml`): `leak-scan` (gitleaks sobre todo el historial, en `.pre`) → `mirror-to-github` (stage `deploy`, plantilla compartida `vicho-dev/gitlab-templates-legacy`). El mirror NO puede ir en `.pre`: GitLab no crea pipelines con solo jobs `.pre`/`.post`.
- Hooks locales en `.githooks/` (activar con `safe-adopt`), reglas en `.gitleaks.toml`. Los términos privados viven en `~/.config/safe-repo/deny-terms.txt`; el CI remoto aún no los usa.
- Commits con identidad `Claude <noreply@anthropic.com>`, nunca la del dueño. Mantener el trailer `Claude-Session`.

## Licencia

MIT
