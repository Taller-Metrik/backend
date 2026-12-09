# Pruebas de integración del backend

> Las secciones entre marcadores `AUTO-GENERATED` las escribe `scripts/generar_readmes_pruebas.py` desde el
> código y desde `resultados/`. No editarlas a mano: volver a correr el script.

## 1. Escenario

Se prueba que **las piezas del backend funcionen juntas**: rutas HTTP de FastAPI, validación de esquemas
(Pydantic), autenticación JWT, servicios de cálculo y la **base de datos PostgreSQL real**. Cada prueba llama a un
endpoint con un cliente HTTP (httpx) y verifica tres cosas: el código de respuesta, el contenido del JSON o del
archivo devuelto, y que los datos queden guardados o borrados en la base.

- **Qué se cubre:** registro e inicio de sesión, proyectos y recorridos, exportación e importación DXF, informe
  PDF, geometría, GPS y su referencia, cerco, acabados, precios, validación, ML e importación de mediciones de campo.
- **Seguridad:** sin token se responde 401, y un usuario no puede ver ni modificar los datos de otro (404).
- **Base de datos:** PostgreSQL 16 desechable en Docker. Las tablas se crean y se borran en cada prueba, así que
  cada prueba parte de una base vacía.
- **Criterio de aprobación:** todas las pruebas pasan en todas las corridas y ninguna cambia de resultado
  (0 inestables).

## 2. Datos técnicos

<!-- AUTO-GENERATED:datos -->
| Dato | Valor |
| --- | --- |
| Herramienta | pytest 9.2.0 · pytest-asyncio · pytest-cov 7.1.0 |
| Lenguaje y entorno | Python 3.12.16 en Docker (python:3.12-slim, igual que el CI) |
| Sistema probado | FastAPI 0.162.0 · SQLAlchemy 2.1.8 |
| Base de datos / servidor | PostgreSQL 16 desechable en Docker |
| Commit probado | `1bb2f7e` |
| Fecha de la corrida | 2026-12-09 |
| Corridas guardadas | 3 |
| Comando (desde backend/, con Docker abierto) | `scripts/correr_pruebas.sh -n 3 -g integracion -d postgres` |
<!-- /AUTO-GENERATED:datos -->

## 3. Código de prueba

<!-- AUTO-GENERATED:codigo -->
| Archivo | Pruebas | Qué cubre (docstring del módulo) |
| --- | --- | --- |
| [`test_auth_api.py`](test_auth_api.py) | 8 | Pruebas de integración: endpoints de autenticación + base de datos. |
| [`test_dxf_api.py`](test_dxf_api.py) | 7 | Pruebas de integración: descarga del DXF desde la API. |
| [`test_dxf_import_api.py`](test_dxf_import_api.py) | 2 | Pruebas de integración: importar un plano DXF de LibreCAD/AutoCAD por la API (RF-11). |
| [`test_fence_api.py`](test_fence_api.py) | 7 | Pruebas de integración: metrado y presupuesto de cerco perimétrico (CU-09, RF-24, RF-27). |
| [`test_field_import_db.py`](test_field_import_db.py) | 2 | Pruebas de integración: importación de mediciones de campo a la base de datos. |
| [`test_finishes_api.py`](test_finishes_api.py) | 2 | Pruebas de integración: metrado de acabados con presupuesto (CU-07, RF-22, RF-24). |
| [`test_floor_plan_api.py`](test_floor_plan_api.py) | 3 | Pruebas de integración: plano de vivienda con varios ambientes (CU-08, RF-25, RF-26). |
| [`test_geometry_api.py`](test_geometry_api.py) | 5 | Pruebas de integración: endpoints de geometría (router + esquemas + servicios). |
| [`test_gps_api.py`](test_gps_api.py) | 4 | Pruebas de integración: endpoints GPS y recorrido exterior con base de datos. |
| [`test_gps_precision_api.py`](test_gps_precision_api.py) | 4 | Pruebas de integración: precisión GPS (esquinas fijadas, señal e incertidumbre) por la API. |
| [`test_gps_reference_api.py`](test_gps_reference_api.py) | 4 | Transporte GPS, renombrar planos, validación GPS por referencia y calibraciones. |
| [`test_ml_api.py`](test_ml_api.py) | 3 | Pruebas de integración: endpoints de ML con base de datos y modelos entrenados. |
| [`test_prices_api.py`](test_prices_api.py) | 3 | Pruebas de integración: catálogo de precios (RF-23). La tienda se simula: no se accede a internet. |
| [`test_projects_api.py`](test_projects_api.py) | 5 | Pruebas de integración: proyectos y recorridos con base de datos. |
| [`test_report_api.py`](test_report_api.py) | 4 | Pruebas de integración: informe técnico en PDF (CU-10, RF-28). |
| [`test_validation_api.py`](test_validation_api.py) | 4 | Pruebas de integración: medidas reales y reportes de error con base de datos. |
| **Total** | **67** |  |
<!-- /AUTO-GENERATED:codigo -->

## 4. Salidas

<!-- AUTO-GENERATED:salidas -->
Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).

| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 | 67 | 67 | 0 | 0 | 0 | 60,56 | 79,69 |
| run-2 | 67 | 67 | 0 | 0 | 0 | 64,67 | 79,69 |
| run-3 | 67 | 67 | 0 | 0 | 0 | 61,14 | 79,69 |

**Tiempo por corrida:** 62,12 ± 2,22 s (media ± DE).

**Inestables** (resultado distinto entre corridas): 0.

Reportes originales en [`resultados/`](resultados): [`entorno.txt`](resultados/entorno.txt), [`origen.txt`](resultados/origen.txt), [`resumen.csv`](resultados/resumen.csv), [`resumen.md`](resultados/resumen.md) y [`run-1/`](resultados/run-1), [`run-2/`](resultados/run-2), [`run-3/`](resultados/run-3).
<!-- /AUTO-GENERATED:salidas -->
