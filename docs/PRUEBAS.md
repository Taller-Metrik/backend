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
| [Integración](#2-integración) | pytest + PostgreSQL | Endpoints con base real | 67/67 en 3 corridas; 5 fallas aisladas en las 5 corridas conjuntas (causa: reloj, ver sección 3) |
| [Funcionales](#3-funcionales) | pytest + PostgreSQL | Flujos de usuario completos | 10/10 en 3 corridas; ídem |
| [Caja blanca](#4-caja-blanca-cobertura-de-línea-y-rama) | pytest-cov (`--cov-branch`) | Ramas de módulos críticos | Rama 67,0 % → 71,5 % |
| [Carga y concurrencia](#5-carga-y-concurrencia) | Locust | 10, 50, 100, 200 usuarios | Error ≤ 0,04 % en todos los niveles |
| [Humo](#6-humo-producción) | `scripts/prueba_humo.py` | `/health` y `/api/v1/ml/info` en producción | 6/6 HTTP 200 |
| [Postman y caja negra](#7-postman-newman-y-caja-negra) | Newman | Integración, caja negra ([`CAJA_NEGRA.md`](CAJA_NEGRA.md)) y E2E de la API | 180/180 en 5 corridas |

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
(`test_informe_ambiente_validado` en run-1 y run-2, `test_dxf_trazo_crudo` en run-3, `test_acabados_con_presupuesto` en run-4 y
`test_cerco_errores` en run-5).

**Diagnóstico (2026-12-16, a partir de los `junit.xml` originales):**
- Las 5 fallas tienen **la misma firma**: el login responde 200 y la **primera petición autenticada siguiente** recibe
  `401 {"detail":"Credenciales inválidas"}` (en 4 de ellas dentro de la fixture `project`, en `tests/conftest.py:104`; en run-1, en el `GET` del informe). Ninguna es un defecto de la lógica que cada prueba verifica.
- El 401 sale de `get_current_user` (`app/core/deps.py`) cuando `decode_access_token` lanza `InvalidTokenError`. PyJWT 2.15.1 rechaza un token cuyo `iat` es **posterior a la hora actual** (`ImmatureSignatureError`), y `decode_access_token` no usa tolerancia (`leeway`).
- **Mecanismo reproducido:** al emitir el token con el reloj 1 s o 3 s adelantado y verificarlo con la hora real, el login da 200 y la siguiente petición da 401 «Credenciales inválidas» (con 0 s de diferencia, 201). Es exactamente el síntoma de las 5 fallas.
- **Causa más probable:** un salto del reloj hacia atrás de la máquina virtual de Docker Desktop (Windows) entre la emisión y la verificación del token. Es una hipótesis: los logs originales no registran la hora de cada prueba y no se pudo comprobar el salto.
- **Evidencia a favor del entorno:** 0 fallas en 25 repeticiones de las 4 pruebas en local (Python 3.12.10, SQLite, sin Docker) y 0 errores 401 en las 70 corridas del CI de GitHub (Linux, SQLite y PostgreSQL). Los únicos 2 CI en rojo fueron por un ID de evidencia duplicado (BU-61), ajeno a este problema.
- **Corrección recomendada (no aplicada, por tocar `app/`):** pasar `leeway=10` (segundos) en `jwt.decode` de `app/core/security.py`, la práctica habitual para tolerar diferencias de reloj. Mientras no se aplique, estas 4 pruebas pueden fallar de forma aislada en entornos con saltos de reloj; los resultados de las corridas se conservan sin editar.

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

## 7. Postman (Newman) y caja negra
- **Cubre:** la API ya levantada vista desde fuera: integración (PI-xx), flujo extremo a extremo y **caja negra** (PC-01 a PC-39, partición de equivalencia y valores límite), documentada caso por caso en [`CAJA_NEGRA.md`](CAJA_NEGRA.md). Colección: [`pruebas/postman/`](../pruebas/postman/README.md).
- **Reproducir:** `scripts/correr_postman.sh` (5 corridas; requiere Docker y Node)
- **Logs:** [`evidencias/postman/20261209-114329_7b4025c/`](../evidencias/postman/20261209-114329_7b4025c/resumen.md) (HTML, JSON, JUnit, log por corrida).
- **Resultado:** 180 de 180 comprobaciones en las 5 corridas, 5,66 ± 0,48 s, 0 inestables; los 39 casos de caja negra devolvieron el código esperado en las 5 corridas. `CAJA_NEGRA.md` se regenera con `python scripts/generar_caja_negra.py evidencias/postman/20261209-114329_7b4025c`.

## Determinismo
- **Semillas:** `PYTHONHASHSEED=0` en todas las corridas; simuladores de GPS y de recorridos de `tests/helpers.py` con `seed` explícita; Monte Carlo (`uncertainty.py`, `seed=0`) y bootstrap de la validación experimental (`DEFAULT_SEED`) con generador propio con semilla; Locust genera sus planos con `random.Random(seed)`. Las pruebas de caja blanca no usan azar.
- **Base de datos:** SQLite en memoria nueva por prueba por defecto (`tests/conftest.py`); PostgreSQL 16 desechable con `TEST_DATABASE_URL`, base recreada en cada corrida por `scripts/correr_pruebas.sh`. El CI corre ambas.
- **Versiones:** dependencias fijadas en [`requirements.txt`](../requirements.txt) y [`requirements-dev.txt`](../requirements-dev.txt) (pytest 9.2.0, pytest-cov 7.1.0, FastAPI 0.162.0, SQLAlchemy 2.1.8, ezdxf 1.4.5); Python 3.12; Newman 6.2.3; Locust 2.37.10 (imagen fija). Cada carpeta de logs trae `entorno.txt` con fecha, commit y versiones.
- **Límite:** el determinismo no es total: en las 5 corridas conjuntas hubo 5 fallas aisladas en 4 pruebas de integración, todas por un 401 al verificar el token (el reloj de la máquina virtual de Docker; sección 3). La lógica probada es determinista; la autenticación depende del reloj del entorno hasta que se aplique la tolerancia `leeway` recomendada.

## 8. Selección y justificación de las pruebas

MetriK es un backend FastAPI que calcula geometría (áreas, perímetros, suavizado de recorridos), procesa lecturas GPS, usa
modelos de ML clásicos (joblib) y guarda datos en PostgreSQL; corre en Cloud Run y lo consume una app Android. Los atributos
de calidad que importan son la **exactitud de la medición**, la **seguridad de la sesión**, el **rendimiento bajo
concurrencia** y la **disponibilidad tras desplegar**.

| Tipo | ¿Aplica? | Justificación (requisito o atributo de calidad) |
| --- | --- | --- |
| Unitarias | Sí | Los algoritmos (geometría, RDP, ortogonalización, GPS, escala, DXF) son funciones puras donde se juega la exactitud (RF-06, RF-07, RF-10, RF-13). |
| Caja blanca | Sí | La lógica del suavizado y de la precisión GPS tiene muchas ramas; la cobertura de rama muestra qué casos borde no se ejecutan (secciones 1 y 4). |
| Integración | Sí | Endpoints + base de datos + autenticación JWT: es donde se unen los componentes y donde se validan permisos y persistencia. |
| Funcionales | Sí | Flujos completos de usuario (registro → recorrido → plano → DXF) frente a los casos de uso CU-01 a CU-10. |
| Caja negra | Sí | La app y terceros consumen la API solo por su contrato: se validan entradas inválidas, límites y códigos HTTP ([`CAJA_NEGRA.md`](CAJA_NEGRA.md)). |
| Carga | Sí | Atributo de rendimiento: varias personas miden a la vez; el cálculo y bcrypt son costosos. Se midió hasta 200 usuarios y el punto de saturación. |
| Humo | Sí | Disponibilidad: tras cada despliegue a Cloud Run se comprueba `/health` y la carga de los modelos (`/api/v1/ml/info`). También lo hace el CD. |
| E2E | Sí, a nivel de API | Los flujos extremo a extremo de la API están en Newman (`integracion-e2e`) y en las pruebas funcionales. La parte desde la interfaz del celular pertenece al repositorio del frontend. |
| Agentes de IA | No aplica | El proyecto no incorpora agentes ni modelos de lenguaje: los modelos de ML (corrector de muros y clasificador de recorrido) son modelos clásicos evaluados con pruebas unitarias y de integración (`/api/v1/ml/info`). |
| Notebooks de Colab | No aplica | Las pruebas se ejecutan con scripts y pytest/Newman/Locust; no se usaron notebooks. |
