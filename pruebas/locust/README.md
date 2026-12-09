# Pruebas de carga de la API con Locust

> Las secciones entre marcadores `AUTO-GENERATED` las escribe `scripts/generar_readmes_pruebas.py` desde el
> código y desde `resultados/`. No editarlas a mano: volver a correr el script.

## 1. Escenario

Se mide **cómo responde la API cuando muchos usuarios la usan a la vez**. Cada usuario virtual («Topografo»):

1. se registra, inicia sesión y crea su proyecto;
2. mientras dura la prueba, repite lo que hace la app, con más lecturas que escrituras: listar proyectos, ver y
   guardar recorridos, analizar y suavizar, calcular área GPS, exportar DXF y sacar el informe PDF.

- **Servidor:** la misma imagen de producción con PostgreSQL 16, en un servidor local desechable
  (`docker-compose.pruebas.yml`). La base de datos es nueva en cada corrida.
- **Niveles:** 10, 50, 100 y 200 usuarios simultáneos, 3 corridas de 3 minutos por nivel.
- **Datos de entrada:** los mismos recorridos simulados con semilla fija de la colección de Postman.
- **Qué se mide:** consultas por segundo, mediana, p95, p99 y máximo del tiempo de respuesta, fallas, y CPU y
  memoria de la API (`recursos.csv`). Toda respuesta distinta de la esperada cuenta como falla.
- **Criterio de aprobación:** 0 fallas en todos los niveles. El nivel donde el p95 sube con fuerza marca el punto
  de saturación en este ambiente.

## 2. Datos técnicos

<!-- AUTO-GENERATED:datos -->
| Dato | Valor |
| --- | --- |
| Herramienta | Locust (imagen oficial `locustio/locust:2.37.10`) |
| Usuarios simultáneos | 10, 50, 100, 200 |
| Duración y repeticiones | 3m por corrida · 3 corridas por nivel |
| Base de datos / servidor | API (imagen del Dockerfile) + PostgreSQL 16, docker-compose.pruebas.yml |
| Commit probado | `2b4afdb` |
| Fecha de la corrida | 2026-12-08 |
| Corridas guardadas | 12 |
| Comando (desde backend/, con Docker abierto) | `scripts/correr_carga.sh` |
<!-- /AUTO-GENERATED:datos -->

## 3. Código de prueba

<!-- AUTO-GENERATED:codigo -->
| Tarea del usuario virtual «Topografo» | Peso | Proporción |
| --- | --- | --- |
| `listar_proyectos` | 4 | 25 % |
| `ver_recorrido` | 3 | 19 % |
| `guardar_recorrido` | 2 | 12 % |
| `guardar_terreno_gps` | 1 | 6 % |
| `analizar_poligono` | 2 | 12 % |
| `suavizar` | 1 | 6 % |
| `area_gps` | 1 | 6 % |
| `exportar_dxf` | 1 | 6 % |
| `informe_pdf` | 1 | 6 % |

Entre una tarea y otra cada usuario espera de 1 a 3 s.

Código: [`locustfile.py`](locustfile.py).
<!-- /AUTO-GENERATED:codigo -->

## 4. Salidas

<!-- AUTO-GENERATED:salidas -->
Generado desde los `locust_stats.csv` originales de Locust (fila «Aggregated» de cada corrida `u*/run-*`).

| Usuarios simultáneos | Corridas | Pedidos | Fallas | Error (%) | Pedidos/s (media ± DE) | Mediana (ms) | p95 (ms, media ± DE) | Máx. (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 3 | 2715 | 0 | 0,00 | 5,07 ± 0,04 | 7 | 42 ± 1 | 276 |
| 50 | 3 | 13643 | 0 | 0,00 | 25,40 ± 0,07 | 9 | 64 ± 5 | 400 |
| 100 | 3 | 27109 | 0 | 0,00 | 50,39 ± 0,17 | 13 | 110 ± 0 | 586 |
| 200 | 3 | 50916 | 0 | 0,00 | 94,61 ± 2,01 | 44 | 620 ± 271 | 9809 |

#### Detalle por corrida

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

Reportes originales en [`resultados/`](resultados): [`origen.txt`](resultados/origen.txt), [`resumen.csv`](resultados/resumen.csv), [`resumen.md`](resultados/resumen.md) y [`capturas/`](resultados/capturas), [`u10/`](resultados/u10), [`u100/`](resultados/u100), [`u200/`](resultados/u200), [`u50/`](resultados/u50).
<!-- /AUTO-GENERATED:salidas -->

En `resultados/u100/` solo están las 3 corridas válidas. Hubo una corrida que se interrumpió a los ~25 s y se
repitió; esa no se copió aquí, y queda en la carpeta original de evidencias.
