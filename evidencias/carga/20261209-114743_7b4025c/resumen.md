# Prueba de carga: 4 niveles de usuarios simultáneos

Generado desde los `locust_stats.csv` originales de Locust (fila «Aggregated» de cada corrida `u*/run-*`).

| Usuarios simultáneos | Corridas | Pedidos | Fallas | Error (%) | Pedidos/s (media ± DE) | Mediana (ms) | p95 (ms, media ± DE) | Máx. (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 3 | 2678 | 1 | 0,04 | 5,42 ± 0,12 | 11 | 128 ± 30 | 6174 |
| 50 | 3 | 13475 | 0 | 0,00 | 27,18 ± 0,21 | 14 | 190 ± 66 | 1057 |
| 100 | 3 | 26260 | 9 | 0,03 | 53,02 ± 0,34 | 29 | 380 ± 44 | 4220 |
| 200 | 3 | 39347 | 3 | 0,01 | 79,16 ± 5,76 | 377 | 2933 ± 709 | 28539 |

## Detalle por corrida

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
