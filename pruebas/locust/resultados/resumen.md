# Prueba de carga: 4 niveles de usuarios simultáneos

Generado desde los `locust_stats.csv` originales de Locust (fila «Aggregated» de cada corrida `u*/run-*`).

| Usuarios simultáneos | Corridas | Pedidos | Fallas | Error (%) | Pedidos/s (media ± DE) | Mediana (ms) | p95 (ms, media ± DE) | Máx. (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 3 | 2715 | 0 | 0,00 | 5,07 ± 0,04 | 7 | 42 ± 1 | 276 |
| 50 | 3 | 13643 | 0 | 0,00 | 25,40 ± 0,07 | 9 | 64 ± 5 | 400 |
| 100 | 3 | 27109 | 0 | 0,00 | 50,39 ± 0,17 | 13 | 110 ± 0 | 586 |
| 200 | 3 | 50916 | 0 | 0,00 | 94,61 ± 2,01 | 44 | 620 ± 271 | 9809 |

## Detalle por corrida

| Usuarios | Corrida | Pedidos | Fallas | Pedidos/s | p95 (ms) | p99 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | run-1 | 912 | 0 | 5,10 | 43 | 220 |
| 10 | run-2 | 907 | 0 | 5,08 | 42 | 220 |
| 10 | run-3 | 896 | 0 | 5,02 | 41 | 220 |
| 50 | run-1 | 4537 | 0 | 25,35 | 66 | 280 |
| 50 | run-2 | 4564 | 0 | 25,48 | 68 | 300 |
| 50 | run-3 | 4542 | 0 | 25,37 | 59 | 270 |
| 100 | run-1 | 9070 | 0 | 50,58 | 110 | 340 |
| 100 | run-2 | 9032 | 0 | 50,36 | 110 | 370 |
| 100 | run-3 | 9007 | 0 | 50,24 | 110 | 340 |
| 200 | run-1 | 17249 | 0 | 95,86 | 500 | 1700 |
| 200 | run-2 | 16548 | 0 | 92,28 | 930 | 3300 |
| 200 | run-3 | 17119 | 0 | 95,68 | 430 | 2100 |
