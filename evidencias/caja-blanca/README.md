# Caja blanca: cobertura de línea y de rama (`tests/unit`)

Comando: `pytest tests/unit --cov=app --cov-branch --cov-report=xml --cov-report=term-missing`
(SQLite en memoria, `PYTHONHASHSEED=0`). El resumen por módulo sale de `coverage.xml` con
[`scripts/resumen_cobertura.py`](../../scripts/resumen_cobertura.py).

| Corrida | Commit | Pruebas | Línea (`app/`) | Rama (`app/`) | Carpeta |
| --- | --- | --- | --- | --- | --- |
| Línea base | `49f4812` | 139 | 80,5 % | 67,0 % | [`2026-12-16_49f4812`](2026-12-16_49f4812/resumen.md) |
| Con BB-01 a BB-23 | `2568768` | 162 | 81,6 % | 71,5 % | [`2026-12-16_2568768`](2026-12-16_2568768/resumen.md) |

Cada carpeta tiene `pytest.log`, `coverage.xml`, `resumen.md` y `entorno.txt` (fecha, commit, Python, SO).
Las pruebas nuevas están en [`tests/unit/test_caja_blanca.py`](../../tests/unit/test_caja_blanca.py).

## Ramas de módulos críticos que siguen sin cubrir (corrida `2568768`)
- `smoothing.py:274` y `:308`: comprobaciones defensivas (`< 3` lados/vértices tras fusionar) que el filtro previo
  (`len(edges) < 3`) deja prácticamente inalcanzables; no se fuerzan con entradas reales.
- `gps.py`: matriz singular del suavizador RTS (130-132), percentil de un solo valor (159), recta con < 2 puntos (199),
  rectas casi paralelas (213), vértice sin recta vecina (245) y dos ramas de `use_kalman`/épsilon (270, 328).
  Son bordes numéricos; el camino principal (continuo y stop-and-go) sí está cubierto.
- `dxf_import.py:83-84, 173` y bordes de bucles en 131, 137, 172, 178: errores de geometría del contorno y cadenas de líneas abiertas.
- `gps_precision.py:172`, `gps_reference.py:57`, `dxf_export.py:155`, `raw_trace.py:30`: una rama de dos por línea.
