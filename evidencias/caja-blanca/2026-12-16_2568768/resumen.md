# Caja blanca — después de BB-01 a BB-23 (162 pruebas unitarias)

Total del paquete `app/`: línea **81.6 %**, rama **71.5 %** (`3186/3904` líneas, `518/724` ramas). `app/main.py` está excluido en `pyproject.toml`.

## Módulos críticos

| Módulo | Líneas cubiertas | Línea | Ramas cubiertas | Rama |
|---|---|---|---|---|
| **Geometría** | | | | |
| `services/geometry.py` | 86/86 | 100.0 % | 20/20 | 100.0 % |
| **Suavizado (RDP, ortogonalización, cierre)** | | | | |
| `services/smoothing.py` | 179/181 | 98.9 % | 66/68 | 97.1 % |
| **GPS** | | | | |
| `services/gps.py` | 211/219 | 96.4 % | 46/54 | 85.2 % |
| `services/gps_core.py` | 28/28 | 100.0 % | 2/2 | 100.0 % |
| `services/gps_precision.py` | 113/113 | 100.0 % | 21/22 | 95.5 % |
| `services/gps_reference.py` | 42/42 | 100.0 % | 7/8 | 87.5 % |
| **Escala** | | | | |
| `services/scale.py` | 29/29 | 100.0 % | 10/10 | 100.0 % |
| **DXF** | | | | |
| `services/dxf_export.py` | 91/91 | 100.0 % | 21/22 | 95.5 % |
| `services/dxf_import.py` | 97/100 | 97.0 % | 32/36 | 88.9 % |
| `services/raw_trace.py` | 28/28 | 100.0 % | 11/12 | 91.7 % |

## Sin cubrir en los módulos críticos

- `services/smoothing.py`
  - líneas: 274, 308
  - rama en línea 273: 1/2 cubiertas (falta ir a 274)
  - rama en línea 307: 1/2 cubiertas (falta ir a 308)
- `services/gps.py`
  - líneas: 130, 131, 132, 159, 175, 199, 213, 245
  - rama en línea 129: 1/2 cubiertas (falta ir a 130)
  - rama en línea 158: 1/2 cubiertas (falta ir a 159)
  - rama en línea 174: 1/2 cubiertas (falta ir a 175)
  - rama en línea 198: 1/2 cubiertas (falta ir a 199)
  - rama en línea 212: 1/2 cubiertas (falta ir a 213)
  - rama en línea 244: 1/2 cubiertas (falta ir a 245)
  - rama en línea 270: 1/2 cubiertas (falta ir a 272)
  - rama en línea 328: 1/2 cubiertas (falta ir a 330)
- `services/gps_precision.py`
  - rama en línea 172: 1/2 cubiertas (falta ir a 183)
- `services/gps_reference.py`
  - rama en línea 57: 1/2 cubiertas (falta ir a 70)
- `services/dxf_export.py`
  - rama en línea 155: 1/2 cubiertas (falta ir a 164)
- `services/dxf_import.py`
  - líneas: 83, 84, 173
  - rama en línea 131: 1/2 cubiertas (falta ir a 129)
  - rama en línea 137: 1/2 cubiertas (falta ir a 133)
  - rama en línea 172: 1/2 cubiertas (falta ir a 173)
  - rama en línea 178: 1/2 cubiertas (falta ir a 159)
- `services/raw_trace.py`
  - rama en línea 30: 1/2 cubiertas (falta ir a 28)

## Todos los módulos

| Módulo | Líneas cubiertas | Línea | Ramas cubiertas | Rama |
|---|---|---|---|---|
| `core/config.py` | 46/47 | 97.9 % | 11/12 | 91.7 % |
| `core/database.py` | 12/18 | 66.7 % | 2/2 | 100.0 % |
| `core/deps.py` | 12/21 | 57.1 % | 0/2 | 0.0 % |
| `core/security.py` | 30/31 | 96.8 % | 1/2 | 50.0 % |
| `models/__init__.py` | 7/7 | 100.0 % | 0/0 | — |
| `models/field_data.py` | 45/45 | 100.0 % | 0/0 | — |
| `models/price.py` | 24/24 | 100.0 % | 0/0 | — |
| `models/project.py` | 13/13 | 100.0 % | 0/0 | — |
| `models/reference.py` | 16/16 | 100.0 % | 0/0 | — |
| `models/survey.py` | 48/48 | 100.0 % | 0/0 | — |
| `models/user.py` | 12/12 | 100.0 % | 0/0 | — |
| `routes/auth.py` | 16/28 | 57.1 % | 0/2 | 0.0 % |
| `routes/fence.py` | 13/38 | 34.2 % | 0/10 | 0.0 % |
| `routes/field.py` | 57/96 | 59.4 % | 0/12 | 0.0 % |
| `routes/finishes.py` | 15/43 | 34.9 % | 0/14 | 0.0 % |
| `routes/floor_plan.py` | 15/44 | 34.1 % | 0/8 | 0.0 % |
| `routes/geometry.py` | 20/52 | 38.5 % | 0/0 | — |
| `routes/gps.py` | 14/32 | 43.8 % | 0/0 | — |
| `routes/ml.py` | 30/44 | 68.2 % | 0/0 | — |
| `routes/prices.py` | 15/26 | 57.7 % | 0/0 | — |
| `routes/projects.py` | 34/90 | 37.8 % | 0/2 | 0.0 % |
| `routes/report.py` | 7/12 | 58.3 % | 0/0 | — |
| `routes/validation.py` | 19/48 | 39.6 % | 0/0 | — |
| `schemas/auth.py` | 19/19 | 100.0 % | 0/0 | — |
| `schemas/fence.py` | 60/60 | 100.0 % | 0/0 | — |
| `schemas/finishes.py` | 25/25 | 100.0 % | 0/0 | — |
| `schemas/floor_plan.py` | 23/23 | 100.0 % | 0/0 | — |
| `schemas/geometry.py` | 67/67 | 100.0 % | 0/0 | — |
| `schemas/gps.py` | 43/43 | 100.0 % | 0/0 | — |
| `schemas/prices.py` | 19/19 | 100.0 % | 0/0 | — |
| `schemas/project.py` | 87/87 | 100.0 % | 10/10 | 100.0 % |
| `schemas/validation.py` | 39/39 | 100.0 % | 0/0 | — |
| `services/budget.py` | 60/60 | 100.0 % | 6/6 | 100.0 % |
| `services/dxf_export.py` | 91/91 | 100.0 % | 21/22 | 95.5 % |
| `services/dxf_import.py` | 97/100 | 97.0 % | 32/36 | 88.9 % |
| `services/experimental_validation.py` | 243/262 | 92.8 % | 59/74 | 79.7 % |
| `services/fence.py` | 163/165 | 98.8 % | 32/34 | 94.1 % |
| `services/fence_prices.py` | 18/33 | 54.5 % | 0/6 | 0.0 % |
| `services/field_import.py` | 98/104 | 94.2 % | 21/24 | 87.5 % |
| `services/field_importer.py` | 0/127 | 0.0 % | 0/40 | 0.0 % |
| `services/finishes.py` | 72/73 | 98.6 % | 13/14 | 92.9 % |
| `services/floor_plan.py` | 174/184 | 94.6 % | 59/68 | 86.8 % |
| `services/geometry.py` | 86/86 | 100.0 % | 20/20 | 100.0 % |
| `services/gps.py` | 211/219 | 96.4 % | 46/54 | 85.2 % |
| `services/gps_core.py` | 28/28 | 100.0 % | 2/2 | 100.0 % |
| `services/gps_precision.py` | 113/113 | 100.0 % | 21/22 | 95.5 % |
| `services/gps_reference.py` | 42/42 | 100.0 % | 7/8 | 87.5 % |
| `services/ml_features.py` | 21/21 | 100.0 % | 2/2 | 100.0 % |
| `services/ml_service.py` | 54/62 | 87.1 % | 4/6 | 66.7 % |
| `services/price_catalog.py` | 50/81 | 61.7 % | 4/14 | 28.6 % |
| `services/price_scraper.py` | 0/8 | 0.0 % | 0/2 | 0.0 % |
| `services/price_service.py` | 30/65 | 46.2 % | 0/16 | 0.0 % |
| `services/project_service.py` | 50/98 | 51.0 % | 6/12 | 50.0 % |
| `services/raw_trace.py` | 28/28 | 100.0 % | 11/12 | 91.7 % |
| `services/report_pdf.py` | 173/177 | 97.7 % | 33/38 | 86.8 % |
| `services/report_service.py` | 33/56 | 58.9 % | 4/8 | 50.0 % |
| `services/scale.py` | 29/29 | 100.0 % | 10/10 | 100.0 % |
| `services/smoothing.py` | 179/181 | 98.9 % | 66/68 | 97.1 % |
| `services/uncertainty.py` | 52/55 | 94.5 % | 7/10 | 70.0 % |
| `services/user_service.py` | 12/28 | 42.9 % | 0/2 | 0.0 % |
| `services/validation.py` | 61/61 | 100.0 % | 8/8 | 100.0 % |
| `services/validation_service.py` | 16/50 | 32.0 % | 0/10 | 0.0 % |
