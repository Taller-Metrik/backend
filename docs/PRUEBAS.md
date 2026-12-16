# Pruebas del backend MetriK: índice, comandos y evidencias

Todos los números de este documento salen de ejecuciones reales cuyos logs están en el repositorio (enlaces en cada
sección). Las corridas de pytest, Newman y Locust se hicieron el 2026-12-09 sobre el commit `7b4025c` (README de
cada carpeta en [`../evidencias/README.md`](../evidencias/README.md)); la caja blanca y el humo, el 2026-12-16.

**Conteo de pruebas** (`pytest --collect-only -q`): **216** = 139 unitarias + 67 de integración + 10 funcionales
(más 180 aserciones de Postman, que no son pruebas de pytest). Con las 23 pruebas de caja blanca (BB-01 a BB-23)
agregadas el 2026-12-16 las unitarias pasan a 162 y el total a 239.

| Tipo | Herramienta | Qué cubre | Resultado resumido |
| --- | --- | --- | --- |
| [Unitarias](#1-unitarias) | pytest | Algoritmos aislados | 139/139 en 3 corridas · 162/162 con BB-xx |
| [Integración](#2-integración) | pytest + PostgreSQL | Endpoints con base real | 67/67 en 3 corridas; inestabilidad en las 5 corridas conjuntas |
| [Funcionales](#3-funcionales) | pytest + PostgreSQL | Flujos de usuario completos | 10/10 en 3 corridas; ídem |
| [Caja blanca](#4-caja-blanca-cobertura-de-línea-y-rama) | pytest-cov (`--cov-branch`) | Ramas de módulos críticos | Rama 67,0 % → 71,5 % |
| [Carga y concurrencia](#5-carga-y-concurrencia) | Locust | 10, 50, 100, 200 usuarios | Error ≤ 0,04 % en todos los niveles |
| [Humo](#6-humo-producción) | `scripts/prueba_humo.py` | `/health` y `/api/v1/ml/info` en producción | 6/6 HTTP 200 |
| [Postman](#7-postman-newman) | Newman | Integración y caja negra de la API | 180/180 en 5 corridas |

## 1. Unitarias
- **Cubre:** geometría, suavizado (RDP, ortogonalización, cierre), GPS, escala, DXF, ML, seguridad, informes. Sin red; las pocas que usan base, SQLite en memoria nueva por prueba. Detalle por archivo: [`tests/unit/README.md`](../tests/unit/README.md).
- **Reproducir:** `pytest tests/unit` · en Docker, 3 corridas: `scripts/correr_pruebas.sh -n 3 -g unitarias -d sqlite`
- **Logs:** [`tests/unit/resultados/`](../tests/unit/resultados/) (`run-N/pytest.log`, `junit.xml`, `coverage.xml`, `entorno.txt`, `resumen.md`).
- **Resultado:** 139 de 139 en cada una de las 3 corridas (19,1 / 23,5 / 26,8 s), cobertura 80,46 %, 0 inestables. Commit `1bb2f7e`, SQLite.

## 2. Integración
- **Cubre:** endpoints FastAPI con base real (auth, proyectos, geometría, GPS, DXF, cercos, acabados, precios, informe, validación). Detalle: [`tests/integration/README.md`](../tests/integration/README.md).
- **Reproducir:** `pytest tests/integration` (SQLite) o con PostgreSQL: `TEST_DATABASE_URL=postgresql+asyncpg://usuario:clave@localhost:5432/metrik_test pytest tests/integration` · en Docker: `scripts/correr_pruebas.sh -n 3 -g integracion -d postgres`
- **Logs:** [`tests/integration/resultados/`](../tests/integration/resultados/).
- **Resultado:** 67 de 67 en las 3 corridas (60,6 / 64,7 / 61,1 s), cobertura 79,69 %.

## 3. Funcionales
- **Cubre:** flujos completos (registro → recorrido → plano → DXF, ML, validación, exterior). Detalle: [`tests/functional/README.md`](../tests/functional/README.md).
- **Reproducir:** `pytest tests/functional` · en Docker: `scripts/correr_pruebas.sh -n 3 -g funcionales -d postgres`
- **Logs:** [`tests/functional/resultados/`](../tests/functional/resultados/).
- **Resultado:** 10 de 10 en las 3 corridas (32,9 / 27,7 / 28,1 s), cobertura 66,68 %.

### Corridas conjuntas (unitarias + integración + funcionales, PostgreSQL 16)
5 corridas de las 216 pruebas: [`evidencias/corridas/2026-12-09_111846_7b4025c_todas_postgres/`](../evidencias/corridas/2026-12-09_111846_7b4025c_todas_postgres/resumen.md).
**Ninguna salió limpia:** cada una tuvo 1 falla o error (215/216) y la prueba que falla cambia entre corridas
(4 pruebas de integración inestables: `test_dxf_trazo_crudo`, `test_cerco_errores`, `test_acabados_con_presupuesto`,
`test_informe_ambiente_validado`). Las corridas por tipo de arriba (3 de 3 verdes) y el CI del PR #39 (SQLite y
PostgreSQL en verde) no reproducen el fallo; la causa sigue **sin diagnosticar** (ver pendientes).

## 4. Caja blanca (cobertura de línea y rama)
- **Cubre:** qué líneas y ramas de `app/` ejecutan las pruebas unitarias, con foco en geometría, suavizado, GPS, escala y DXF. Las pruebas BB-01 a BB-23 ([`tests/unit/test_caja_blanca.py`](../tests/unit/test_caja_blanca.py)) cubren ramas que la línea base dejó sin ejecutar.
- **Reproducir:** `pytest tests/unit --cov=app --cov-branch --cov-report=xml --cov-report=term-missing` y luego `python scripts/resumen_cobertura.py <carpeta con coverage.xml>`
- **Logs:** [`evidencias/caja-blanca/`](../evidencias/caja-blanca/README.md): [línea base `49f4812`](../evidencias/caja-blanca/2026-12-16_49f4812/resumen.md) y [con BB-xx `2568768`](../evidencias/caja-blanca/2026-12-16_2568768/resumen.md).
- **Resultado:** 139/139 → 162/162 pasan. Paquete `app/`: línea 80,5 % → 81,6 %, rama 67,0 % → 71,5 %.

| Módulo crítico | Rama antes | Rama después |
| --- | --- | --- |
| `geometry.py` | 100 % | 100 % |
| `smoothing.py` | 86,8 % | 97,1 % |
| `gps.py` / `gps_core.py` | 81,5 % / 50,0 % | 85,2 % / 100 % |
| `gps_precision.py` / `gps_reference.py` | 68,2 % / 0 % | 95,5 % / 87,5 % |
| `scale.py` | 70,0 % | 100 % |
| `dxf_export.py` / `dxf_import.py` | 90,9 % / 72,2 % | 95,5 % / 88,9 % |

Las ramas que quedan sin cubrir están listadas en el [README de caja blanca](../evidencias/caja-blanca/README.md).

## 5. Carga y concurrencia
- **Cubre:** mezcla de pedidos de usuarios simulados contra la imagen de producción local + PostgreSQL 16 desechable ([`pruebas/locust/`](../pruebas/locust/README.md)). Nunca contra producción.
- **Reproducir:** `scripts/correr_carga.sh` (10, 50, 100 y 200 usuarios, 3 min, 3 repeticiones; requiere Docker)
- **Logs:** [`evidencias/carga/20261209-114743_7b4025c/`](../evidencias/carga/20261209-114743_7b4025c/resumen.md) (HTML, CSV, `locust.log`, `recursos.csv` por corrida).
- **Resultado:**

| Usuarios | Pedidos | Fallas | Error | Pedidos/s | Mediana | p95 (media) |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 2678 | 1 | 0,04 % | 5,42 | 11 ms | 128 ms |
| 50 | 13475 | 0 | 0,00 % | 27,18 | 14 ms | 190 ms |
| 100 | 26260 | 9 | 0,03 % | 53,02 | 29 ms | 380 ms |
| 200 | 39347 | 3 | 0,01 % | 79,16 | 377 ms | 2933 ms |

A 200 usuarios el p95 sube a ~2,9 s y el máximo a 28,5 s: es el punto de saturación observado en la máquina de prueba.

## 6. Humo (producción)
- **Cubre:** que la API desplegada responde: `GET /health` y `GET /api/v1/ml/info` en `https://metrik-api-6loikcfm6a-uk.a.run.app`. Solo lecturas.
- **Reproducir:** `python scripts/prueba_humo.py --salida evidencias/humo/<fecha>_<commit>` (opciones: `--url`, `--rondas`)
- **Logs:** [`evidencias/humo/2026-12-16_9f25177/`](../evidencias/humo/2026-12-16_9f25177/humo.log) (`humo.log`, `humo.json`). Se ejecutó con el script aún sin commitear sobre `9f25177`.
- **Resultado (2026-12-16 00:13 -05):** 6/6 HTTP 200; tiempos 0,310 / 0,469 / 0,883 s (mín/mediana/máx). La primera petición (0,883 s) no cumple el criterio de arranque en frío (> 2 s y ≥ 3× la mediana). Un primer intento previo falló al imprimir en la consola de Windows (`UnicodeEncodeError`, corregido) sin guardar log, así que el arranque en frío de esa primera tanda no se midió.

## 7. Postman (Newman)
- **Cubre:** la API ya levantada vista desde fuera (integración, caja negra y extremo a extremo): [`pruebas/postman/`](../pruebas/postman/README.md).
- **Reproducir:** `scripts/correr_postman.sh` (5 corridas; requiere Docker y Node)
- **Logs:** [`evidencias/postman/20261209-114329_7b4025c/`](../evidencias/postman/20261209-114329_7b4025c/resumen.md) (HTML, JSON, JUnit, log por corrida).
- **Resultado:** 180 de 180 en las 5 corridas, 5,66 ± 0,48 s, 0 inestables.

## Determinismo
- **Semillas:** `PYTHONHASHSEED=0` en todas las corridas; simuladores de GPS y de recorridos de `tests/helpers.py` con `seed` explícita; Monte Carlo (`uncertainty.py`, `seed=0`) y bootstrap de la validación experimental (`DEFAULT_SEED`) con generador propio con semilla; Locust genera sus planos con `random.Random(seed)`. Las pruebas de caja blanca no usan azar.
- **Base de datos:** SQLite en memoria nueva por prueba por defecto (`tests/conftest.py`); PostgreSQL 16 desechable con `TEST_DATABASE_URL`, base recreada en cada corrida por `scripts/correr_pruebas.sh`. El CI corre ambas.
- **Versiones:** dependencias fijadas en [`requirements.txt`](../requirements.txt) y [`requirements-dev.txt`](../requirements-dev.txt) (pytest 9.2.0, pytest-cov 7.1.0, FastAPI 0.162.0, SQLAlchemy 2.1.8, ezdxf 1.4.5); Python 3.12; Newman 6.2.3; Locust 2.37.10 (imagen fija). Cada carpeta de logs trae `entorno.txt` con fecha, commit y versiones.
- **Límite:** el determinismo no es total: en las 5 corridas conjuntas hubo 4 pruebas de integración inestables (sección 3). No se afirma estabilidad de esas pruebas hasta diagnosticarlas.
