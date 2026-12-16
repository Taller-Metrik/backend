# Evidencias de las pruebas del backend (MetriK)

Reportes **originales** de cada herramienta (sin editar, fallas incluidas), generados con los scripts de `scripts/`
sobre el commit `7b4025c`, en Docker (Python 3.12, PostgreSQL 16 desechable). Cada prueba se corrió varias veces.

| Prueba | Herramienta | Corridas | Carpeta |
| --- | --- | --- | --- |
| Unitarias, integración y funcionales | pytest + pytest-cov | 5 | [`corridas/2026-12-09_111846_7b4025c_todas_postgres`](corridas/2026-12-09_111846_7b4025c_todas_postgres/) |
| Integración y caja negra de la API | Newman (Postman) | 5 | [`postman/20261209-114329_7b4025c`](postman/20261209-114329_7b4025c/) |
| Carga y concurrencia (10, 50, 100, 200 usuarios) | Locust | 3 por nivel | [`carga/20261209-114743_7b4025c`](carga/20261209-114743_7b4025c/) |

Cada corrida contiene su log completo (`pytest.log`, `*.log`), el reporte de la herramienta (`junit.xml`, `*.html`,
`*.json`, `locust_*.csv`) y `entorno.txt` con versiones y commit. Cómo se generaron: [`pruebas/README.md`](../pruebas/README.md).

## JSON de resultados ejecutados
- **Newman**: `integracion-e2e.json` y `caja-negra.json` en cada `run-N/` (pedido, respuesta y aserciones de cada caso; lo escribe la propia herramienta).
- **pytest**: `resultados.json` en cada `run-N/` (una entrada por prueba con su resultado, tiempo y mensaje de falla).
- **Locust**: `resultados_locust.json` en cada `uN/run-N/`.

Los JSON de pytest y Locust se derivan de sus reportes originales (`junit.xml`, `locust_stats.csv`) con
[`scripts/resultados_a_json.py`](../scripts/resultados_a_json.py), sin volver a ejecutar nada ni modificar los originales.

## Resultados

### pytest (216 pruebas por corrida)
Resultado sin maquillar: **ninguna de las 5 corridas salió limpia**; cada una tuvo 1 falla o error y la prueba que falla
cambia entre corridas (4 pruebas de integración). Las 5 fallas son el mismo `401 Credenciales inválidas` en la primera
petición autenticada tras un login correcto (token con `iat` posterior a la hora de verificación, probablemente un salto
del reloj de la VM de Docker). Diagnóstico completo y mecanismo reproducido en [`docs/PRUEBAS.md`](../docs/PRUEBAS.md#corridas-conjuntas-unitarias--integración--funcionales-postgresql-16).

### Resumen de 5 corridas

Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).

| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 | 216 | 215 | 1 | 0 | 0 | 235,33 | 89,45 |
| run-2 | 216 | 215 | 0 | 1 | 0 | 200,43 | 89,45 |
| run-3 | 216 | 215 | 0 | 1 | 0 | 164,73 | 89,45 |
| run-4 | 216 | 215 | 1 | 0 | 0 | 155,38 | 89,45 |
| run-5 | 216 | 215 | 0 | 1 | 0 | 160,43 | 89,45 |

**Tiempo por corrida:** 183,26 ± 34,09 s (media ± DE).

**Inestables** (resultado distinto entre corridas): 4.
- `tests.integration.test_dxf_api::test_dxf_trazo_crudo`: run-1=aprobada, run-2=aprobada, run-3=error, run-4=aprobada, run-5=aprobada
- `tests.integration.test_fence_api::test_cerco_errores`: run-1=aprobada, run-2=aprobada, run-3=aprobada, run-4=aprobada, run-5=error
- `tests.integration.test_finishes_api::test_acabados_con_presupuesto`: run-1=aprobada, run-2=aprobada, run-3=aprobada, run-4=fallida, run-5=aprobada
- `tests.integration.test_report_api::test_informe_ambiente_validado`: run-1=fallida, run-2=error, run-3=aprobada, run-4=aprobada, run-5=aprobada


### Newman (Postman)
### Resumen de 5 corridas

Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).

| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 | 180 | 180 | 0 | 0 | 0 | 5,52 | — |
| run-2 | 180 | 180 | 0 | 0 | 0 | 6,49 | — |
| run-3 | 180 | 180 | 0 | 0 | 0 | 5,66 | — |
| run-4 | 180 | 180 | 0 | 0 | 0 | 5,34 | — |
| run-5 | 180 | 180 | 0 | 0 | 0 | 5,31 | — |

**Tiempo por corrida:** 5,66 ± 0,48 s (media ± DE).

**Inestables** (resultado distinto entre corridas): 0.


### Locust (carga y concurrencia)
### Prueba de carga: 4 niveles de usuarios simultáneos

Generado desde los `locust_stats.csv` originales de Locust (fila «Aggregated» de cada corrida `u*/run-*`).

| Usuarios simultáneos | Corridas | Pedidos | Fallas | Error (%) | Pedidos/s (media ± DE) | Mediana (ms) | p95 (ms, media ± DE) | Máx. (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 3 | 2678 | 1 | 0,04 | 5,42 ± 0,12 | 11 | 128 ± 30 | 6174 |
| 50 | 3 | 13475 | 0 | 0,00 | 27,18 ± 0,21 | 14 | 190 ± 66 | 1057 |
| 100 | 3 | 26260 | 9 | 0,03 | 53,02 ± 0,34 | 29 | 380 ± 44 | 4220 |
| 200 | 3 | 39347 | 3 | 0,01 | 79,16 ± 5,76 | 377 | 2933 ± 709 | 28539 |

#### Detalle por corrida

| Usuarios | Corrida | Pedidos | Fallas | Pedidos/s | p95 (ms) | p99 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | run-1 | 873 | 0 | 5,30 | 140 | 450 |
| 10 | run-2 | 892 | 0 | 5,42 | 150 | 550 |
| 10 | run-3 | 913 | 1 | 5,54 | 94 | 450 |
| 50 | run-1 | 4511 | 0 | 27,24 | 120 | 510 |
| 50 | run-2 | 4457 | 0 | 26,96 | 250 | 640 |
| 50 | run-3 | 4507 | 0 | 27,36 | 200 | 600 |
| 100 | run-1 | 8706 | 9 | 52,65 | 400 | 1200 |
| 100 | run-2 | 8782 | 0 | 53,29 | 330 | 980 |
| 100 | run-3 | 8772 | 0 | 53,12 | 410 | 1000 |
| 200 | run-1 | 13887 | 0 | 83,98 | 2300 | 5000 |
| 200 | run-2 | 13377 | 3 | 80,73 | 2800 | 5500 |
| 200 | run-3 | 12083 | 0 | 72,78 | 3700 | 7500 |


Hasta 100 usuarios la API responde bien (mediana 29 ms); a 200 usuarios se satura (p95 ≈ 2,9 s y el rendimiento deja de crecer).

## Visor local
`python generar_visor.py` genera un `index.html` para navegar los reportes desde esta carpeta. La cobertura HTML
(`htmlcov/`) no se sube al repositorio; el resumen de cobertura está en `coverage.xml` de cada corrida.
