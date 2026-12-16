# Resumen de 5 corridas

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
