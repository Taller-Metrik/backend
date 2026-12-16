# Caja blanca — línea base (139 pruebas unitarias, antes de BB-xx)

Total del paquete `app/`: línea **80.5 %**, rama **67.0 %** (`3141/3904` líneas, `485/724` ramas). `app/main.py` está excluido en `pyproject.toml`.

## Módulos críticos

| Módulo | Líneas cubiertas | Línea | Ramas cubiertas | Rama |
|---|---|---|---|---|
| **Geometría** | | | | |
| `services/geometry.py` | 86/86 | 100.0 % | 20/20 | 100.0 % |
| **Suavizado (RDP, ortogonalización, cierre)** | | | | |
| `services/smoothing.py` | 174/181 | 96.1 % | 59/68 | 86.8 % |
| **GPS** | | | | |
| `services/gps.py` | 209/219 | 95.4 % | 44/54 | 81.5 % |
| `services/gps_core.py` | 27/28 | 96.4 % | 1/2 | 50.0 % |
| `services/gps_precision.py` | 108/113 | 95.6 % | 15/22 | 68.2 % |
| `services/gps_reference.py` | 22/42 | 52.4 % | 0/8 | 0.0 % |
| **Escala** | | | | |
| `services/scale.py` | 25/29 | 86.2 % | 7/10 | 70.0 % |
| **DXF** | | | | |
| `services/dxf_export.py` | 90/91 | 98.9 % | 20/22 | 90.9 % |
| `services/dxf_import.py` | 90/100 | 90.0 % | 26/36 | 72.2 % |
| `services/raw_trace.py` | 28/28 | 100.0 % | 11/12 | 91.7 % |

## Sin cubrir en los módulos críticos

- `services/smoothing.py`
  - líneas: 36, 63, 75, 233, 251, 274, 308
  - rama en línea 35: 1/2 cubiertas (falta ir a 36)
  - rama en línea 62: 1/2 cubiertas (falta ir a 63)
  - rama en línea 74: 1/2 cubiertas (falta ir a 75)
  - rama en línea 151: 1/2 cubiertas (falta ir a 150)
  - rama en línea 230: 1/2 cubiertas (falta ir a 228)
  - rama en línea 232: 1/2 cubiertas (falta ir a 233)
  - rama en línea 250: 1/2 cubiertas (falta ir a 251)
  - rama en línea 273: 1/2 cubiertas (falta ir a 274)
  - rama en línea 307: 1/2 cubiertas (falta ir a 308)
- `services/gps.py`
  - líneas: 86, 130, 131, 132, 159, 172, 175, 199, 213, 245
  - rama en línea 85: 1/2 cubiertas (falta ir a 86)
  - rama en línea 129: 1/2 cubiertas (falta ir a 130)
  - rama en línea 158: 1/2 cubiertas (falta ir a 159)
  - rama en línea 171: 1/2 cubiertas (falta ir a 172)
  - rama en línea 174: 1/2 cubiertas (falta ir a 175)
  - rama en línea 198: 1/2 cubiertas (falta ir a 199)
  - rama en línea 212: 1/2 cubiertas (falta ir a 213)
  - rama en línea 244: 1/2 cubiertas (falta ir a 245)
  - rama en línea 270: 1/2 cubiertas (falta ir a 272)
  - rama en línea 328: 1/2 cubiertas (falta ir a 330)
- `services/gps_core.py`
  - líneas: 36
  - rama en línea 35: 1/2 cubiertas (falta ir a 36)
- `services/gps_precision.py`
  - líneas: 84, 90, 133, 165, 214
  - rama en línea 83: 1/2 cubiertas (falta ir a 84)
  - rama en línea 89: 1/2 cubiertas (falta ir a 90)
  - rama en línea 131: 1/2 cubiertas (falta ir a 133)
  - rama en línea 158: 1/2 cubiertas (falta ir a 161)
  - rama en línea 164: 1/2 cubiertas (falta ir a 165)
  - rama en línea 172: 1/2 cubiertas (falta ir a 183)
  - rama en línea 213: 1/2 cubiertas (falta ir a 214)
- `services/gps_reference.py`
  - líneas: 40, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71
  - rama en línea 53: 0/2 cubiertas (falta ir a 54,55)
  - rama en línea 57: 0/2 cubiertas (falta ir a 58,70)
  - rama en línea 58: 0/2 cubiertas (falta ir a 59,60)
  - rama en línea 63: 0/2 cubiertas (falta ir a 64,65)
- `services/scale.py`
  - líneas: 36, 42, 45, 50
  - rama en línea 31: 1/2 cubiertas (falta ir a 36)
  - rama en línea 41: 1/2 cubiertas (falta ir a 42)
  - rama en línea 44: 1/2 cubiertas (falta ir a 45)
- `services/dxf_export.py`
  - líneas: 60
  - rama en línea 59: 1/2 cubiertas (falta ir a 60)
  - rama en línea 155: 1/2 cubiertas (falta ir a 164)
- `services/dxf_import.py`
  - líneas: 65, 67, 83, 84, 134, 135, 136, 137, 138, 173
  - rama en línea 64: 1/2 cubiertas (falta ir a 65)
  - rama en línea 66: 1/2 cubiertas (falta ir a 67)
  - rama en línea 131: 1/2 cubiertas (falta ir a 129)
  - rama en línea 133: 1/2 cubiertas (falta ir a 134)
  - rama en línea 134: 0/2 cubiertas (falta ir a 135,136)
  - rama en línea 137: 0/2 cubiertas (falta ir a 133,138)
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
| `services/dxf_export.py` | 90/91 | 98.9 % | 20/22 | 90.9 % |
| `services/dxf_import.py` | 90/100 | 90.0 % | 26/36 | 72.2 % |
| `services/experimental_validation.py` | 243/262 | 92.8 % | 59/74 | 79.7 % |
| `services/fence.py` | 163/165 | 98.8 % | 32/34 | 94.1 % |
| `services/fence_prices.py` | 18/33 | 54.5 % | 0/6 | 0.0 % |
| `services/field_import.py` | 98/104 | 94.2 % | 21/24 | 87.5 % |
| `services/field_importer.py` | 0/127 | 0.0 % | 0/40 | 0.0 % |
| `services/finishes.py` | 72/73 | 98.6 % | 13/14 | 92.9 % |
| `services/floor_plan.py` | 174/184 | 94.6 % | 59/68 | 86.8 % |
| `services/geometry.py` | 86/86 | 100.0 % | 20/20 | 100.0 % |
| `services/gps.py` | 209/219 | 95.4 % | 44/54 | 81.5 % |
| `services/gps_core.py` | 27/28 | 96.4 % | 1/2 | 50.0 % |
| `services/gps_precision.py` | 108/113 | 95.6 % | 15/22 | 68.2 % |
| `services/gps_reference.py` | 22/42 | 52.4 % | 0/8 | 0.0 % |
| `services/ml_features.py` | 21/21 | 100.0 % | 2/2 | 100.0 % |
| `services/ml_service.py` | 54/62 | 87.1 % | 4/6 | 66.7 % |
| `services/price_catalog.py` | 50/81 | 61.7 % | 4/14 | 28.6 % |
| `services/price_scraper.py` | 0/8 | 0.0 % | 0/2 | 0.0 % |
| `services/price_service.py` | 30/65 | 46.2 % | 0/16 | 0.0 % |
| `services/project_service.py` | 50/98 | 51.0 % | 6/12 | 50.0 % |
| `services/raw_trace.py` | 28/28 | 100.0 % | 11/12 | 91.7 % |
| `services/report_pdf.py` | 173/177 | 97.7 % | 33/38 | 86.8 % |
| `services/report_service.py` | 33/56 | 58.9 % | 4/8 | 50.0 % |
| `services/scale.py` | 25/29 | 86.2 % | 7/10 | 70.0 % |
| `services/smoothing.py` | 174/181 | 96.1 % | 59/68 | 86.8 % |
| `services/uncertainty.py` | 52/55 | 94.5 % | 7/10 | 70.0 % |
| `services/user_service.py` | 12/28 | 42.9 % | 0/2 | 0.0 % |
| `services/validation.py` | 61/61 | 100.0 % | 8/8 | 100.0 % |
| `services/validation_service.py` | 16/50 | 32.0 % | 0/10 | 0.0 % |
