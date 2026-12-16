# Pruebas unitarias del backend

> Las secciones entre marcadores `AUTO-GENERATED` las escribe `scripts/generar_readmes_pruebas.py` desde el
> código y desde `resultados/`. No editarlas a mano: volver a correr el script.

## 1. Escenario

Se prueba **cada función o módulo del backend por separado**, sin servidor web ni red. Cada prueba arma su propia
entrada, llama a la función y compara la salida con un valor **conocido de antemano**. Por ejemplo, un
rectángulo de 5 × 4 m debe dar 20 m², una escala 1:50 debe estar normalizada y un DXF exportado debe tener sus
capas y unidades.

- **Qué se cubre:** geometría (área, perímetro, distancia y escala), suavizado del trazo, GPS (área,
  precisión e incertidumbre U95), exportación e importación DXF, informe PDF, validación contra la wincha,
  metrado de acabados, cerco, catálogo de precios, modelos de ML, seguridad (contraseñas y JWT) y configuración.
- **Datos de entrada:** recorridos y lecturas simulados con semilla fija (`tests/fixtures/` y `tests/helpers.py`),
  así que cada corrida usa exactamente los mismos datos.
- **Base de datos:** las pocas pruebas que la necesitan usan SQLite en memoria, nueva para cada prueba.
- **Criterio de aprobación:** todas las aserciones se cumplen en todas las corridas y ninguna prueba cambia de
  resultado entre corridas (0 inestables). La cobertura se mide con pytest-cov.

## 2. Datos técnicos

<!-- AUTO-GENERATED:datos -->
| Dato | Valor |
| --- | --- |
| Herramienta | pytest 9.2.0 · pytest-asyncio · pytest-cov 7.1.0 |
| Lenguaje y entorno | Python 3.12.16 en Docker (python:3.12-slim, igual que el CI) |
| Sistema probado | FastAPI 0.162.0 · SQLAlchemy 2.1.8 |
| Base de datos / servidor | SQLite en memoria (sin servidor) |
| Commit probado | `1bb2f7e` |
| Fecha de la corrida | 2026-12-09 |
| Corridas guardadas | 3 |
| Comando (desde backend/, con Docker abierto) | `scripts/correr_pruebas.sh -n 3 -g unitarias -d sqlite` |
<!-- /AUTO-GENERATED:datos -->

## 3. Código de prueba

<!-- AUTO-GENERATED:codigo -->
| Archivo | Pruebas | Qué cubre (docstring del módulo) |
| --- | --- | --- |
| [`test_app_routes.py`](test_app_routes.py) | 1 | Pruebas del registro de routers de la API. |
| [`test_caja_blanca.py`](test_caja_blanca.py) | 23 | Pruebas unitarias de caja blanca (BB-01 a BB-23): ramas sin cubrir en escala, suavizado, GPS y DXF; ver [`evidencias/caja-blanca`](../../evidencias/caja-blanca/README.md). |
| [`test_config.py`](test_config.py) | 1 | Pruebas unitarias de la configuración de la base de datos. |
| [`test_dxf_export.py`](test_dxf_export.py) | 6 | Pruebas unitarias de la exportación DXF (RF-04, RF-12). |
| [`test_dxf_import.py`](test_dxf_import.py) | 7 | Pruebas unitarias de la importación de planos DXF de LibreCAD/AutoCAD (RF-11, observación del profesor). |
| [`test_experimental_validation.py`](test_experimental_validation.py) | 7 | Pruebas unitarias de la validación experimental (OE3): app sin suavizar vs suavizada vs wincha. |
| [`test_fence.py`](test_fence.py) | 12 | Pruebas unitarias del metrado de cerco perimétrico y del presupuesto (CU-09, RF-24, RF-27). |
| [`test_field_import.py`](test_field_import.py) | 3 | Pruebas unitarias del lector de volcados y de la reconstrucción por pasos (importación de campo). |
| [`test_finishes.py`](test_finishes.py) | 3 | Pruebas unitarias del metrado de acabados de un ambiente (CU-07, RF-22). |
| [`test_floor_plan.py`](test_floor_plan.py) | 8 | Pruebas unitarias del plano de vivienda con varios ambientes (CU-08, RF-25, RF-26). |
| [`test_geometry.py`](test_geometry.py) | 8 | Pruebas unitarias del cálculo geométrico (RF-06, RF-07). |
| [`test_gps.py`](test_gps.py) | 8 | Pruebas unitarias del modo exterior GPS (RF-08, RF-09). |
| [`test_gps_precision.py`](test_gps_precision.py) | 12 | Pruebas unitarias de la mejora de precisión GPS (RF-18 a RF-21). |
| [`test_ml.py`](test_ml.py) | 6 | Pruebas unitarias de variables y uso de los modelos de ML (RF-15). |
| [`test_price_catalog.py`](test_price_catalog.py) | 4 | Pruebas unitarias del catálogo de precios por scraping (RF-23). No acceden a internet. |
| [`test_raw_trace.py`](test_raw_trace.py) | 6 | Pruebas unitarias del trazo crudo (antes del suavizado) y su exportación DXF. |
| [`test_report_pdf.py`](test_report_pdf.py) | 9 | Pruebas unitarias del informe técnico de la medición (CU-10, RF-28). |
| [`test_resumir_carga.py`](test_resumir_carga.py) | 3 | Pruebas unitarias del resumen de la prueba de carga (reportes CSV originales de Locust). |
| [`test_resumir_corridas.py`](test_resumir_corridas.py) | 3 | Pruebas unitarias del resumen de varias corridas de pruebas (reportes JUnit originales de pytest). |
| [`test_scale.py`](test_scale.py) | 5 | Pruebas unitarias de escalas y calibración de planos (RF-10, RF-11). |
| [`test_security.py`](test_security.py) | 7 | Pruebas unitarias de seguridad: hash de contraseñas y tokens JWT. |
| [`test_smoothing.py`](test_smoothing.py) | 9 | Pruebas unitarias del suavizado de trazos (RF-02, RF-05). |
| [`test_survey_processing.py`](test_survey_processing.py) | 5 | Pruebas unitarias del procesamiento de recorridos (sin base de datos). |
| [`test_validation.py`](test_validation.py) | 6 | Pruebas unitarias del cálculo del margen de error (RF-13, RF-14). |
| **Total** | **162** |  |
<!-- /AUTO-GENERATED:codigo -->

## 4. Salidas

<!-- AUTO-GENERATED:salidas -->
Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).

| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 | 139 | 139 | 0 | 0 | 0 | 19,07 | 80,46 |
| run-2 | 139 | 139 | 0 | 0 | 0 | 23,54 | 80,46 |
| run-3 | 139 | 139 | 0 | 0 | 0 | 26,77 | 80,46 |

**Tiempo por corrida:** 23,13 ± 3,86 s (media ± DE).

**Inestables** (resultado distinto entre corridas): 0.

Reportes originales en [`resultados/`](resultados): [`entorno.txt`](resultados/entorno.txt), [`origen.txt`](resultados/origen.txt), [`resumen.csv`](resultados/resumen.csv), [`resumen.md`](resultados/resumen.md) y [`run-1/`](resultados/run-1), [`run-2/`](resultados/run-2), [`run-3/`](resultados/run-3).
<!-- /AUTO-GENERATED:salidas -->
