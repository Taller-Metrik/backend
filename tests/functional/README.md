# Pruebas funcionales del backend

> Las secciones entre marcadores `AUTO-GENERATED` las escribe `scripts/generar_readmes_pruebas.py` desde el
> código y desde `resultados/`. No editarlas a mano: volver a correr el script.

## 1. Escenario

Cada prueba recorre **un caso de uso completo, como lo haría la app**, encadenando varias llamadas a la API
contra PostgreSQL real. Lo que se verifica es el resultado final que recibe el usuario.

- **Casos de uso cubiertos:**
  - cuenta de usuario (RF-16);
  - levantamiento interior (CU-01);
  - medición exterior con GPS (CU-02);
  - del trazo crudo al plano a escala (CU-01, CU-03, CU-05);
  - del recorrido al archivo CAD (CU-04);
  - validación de campo contra la wincha (CU-06);
  - mejora de la medida con ML (RF-15 y RF-14);
  - del DXF comparativo a las tablas de error (OE3).
- **Datos de entrada:** recorridos y lecturas simulados con semilla fija, con el resultado correcto conocido de
  antemano (por ejemplo, el área real del ambiente).
- **Base de datos:** PostgreSQL 16 desechable en Docker, vacía al empezar cada prueba.
- **Criterio de aprobación:** el flujo completo termina con los códigos y los valores esperados en todas las
  corridas (0 inestables).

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
| Comando (desde backend/, con Docker abierto) | `scripts/correr_pruebas.sh -n 3 -g funcionales -d postgres` |
<!-- /AUTO-GENERATED:datos -->

## 3. Código de prueba

<!-- AUTO-GENERATED:codigo -->
| Archivo | Pruebas | Qué cubre (docstring del módulo) |
| --- | --- | --- |
| [`test_flujo_dxf.py`](test_flujo_dxf.py) | 1 | Pruebas funcionales: del recorrido al archivo CAD (CU-04). |
| [`test_flujo_exterior.py`](test_flujo_exterior.py) | 2 | Pruebas funcionales: caso de uso de medición exterior con GPS (CU-02). |
| [`test_flujo_ml.py`](test_flujo_ml.py) | 1 | Pruebas funcionales: el ML mejora la medida frente a la wincha (RF-15 + RF-14). |
| [`test_flujo_plano.py`](test_flujo_plano.py) | 2 | Pruebas funcionales: del trazo crudo al plano a escala (CU-01, CU-03, CU-05). |
| [`test_flujo_recorrido.py`](test_flujo_recorrido.py) | 1 | Pruebas funcionales: caso de uso de levantamiento interior completo (CU-01). |
| [`test_flujo_usuario.py`](test_flujo_usuario.py) | 1 | Pruebas funcionales: caso de uso completo de cuenta de usuario (RF-16). |
| [`test_flujo_validacion.py`](test_flujo_validacion.py) | 1 | Pruebas funcionales: validación de campo app vs wincha (CU-06). |
| [`test_flujo_validacion_experimental.py`](test_flujo_validacion_experimental.py) | 1 | Prueba funcional: del DXF «comparar» y la planilla de wincha a las tablas de error (OE3). |
| **Total** | **10** |  |
<!-- /AUTO-GENERATED:codigo -->

## 4. Salidas

<!-- AUTO-GENERATED:salidas -->
Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).

| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 | 10 | 10 | 0 | 0 | 0 | 32,92 | 66,68 |
| run-2 | 10 | 10 | 0 | 0 | 0 | 27,66 | 66,68 |
| run-3 | 10 | 10 | 0 | 0 | 0 | 28,12 | 66,68 |

**Tiempo por corrida:** 29,57 ± 2,91 s (media ± DE).

**Inestables** (resultado distinto entre corridas): 0.

Reportes originales en [`resultados/`](resultados): [`entorno.txt`](resultados/entorno.txt), [`origen.txt`](resultados/origen.txt), [`resumen.csv`](resultados/resumen.csv), [`resumen.md`](resultados/resumen.md) y [`run-1/`](resultados/run-1), [`run-2/`](resultados/run-2), [`run-3/`](resultados/run-3).
<!-- /AUTO-GENERATED:salidas -->
