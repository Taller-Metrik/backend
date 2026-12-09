# Pruebas de la API con Postman (integración, caja negra y extremo a extremo)

> Las secciones entre marcadores `AUTO-GENERATED` las escribe `scripts/generar_readmes_pruebas.py` desde el
> código y desde `resultados/`. No editarlas a mano: volver a correr el script.

## 1. Escenario

Se prueba la **API ya levantada, desde afuera, como lo haría la app**: consultas HTTP reales contra la misma imagen
de producción conectada a PostgreSQL 16, en un servidor local desechable (`docker-compose.pruebas.yml`). Nunca se
prueba contra producción.

- **00 Preparación:** registra un usuario nuevo con un correo único (`{{$guid}}`), inicia sesión, crea un proyecto
  y guarda dos recorridos simulados con semilla fija: una sala de 5 × 4 m (debe dar 20 m² ± 1,5) y un lote GPS de
  40 × 25 m (debe dar 1000 m² ± 10 %).
- **01 Integración (PI):** cada endpoint con datos válidos. Por ejemplo, el ambiente en L debe dar 24 m² y 22 m de
  perímetro, y los DXF deben traer sus capas.
- **02 Caja negra (PC):** clases de equivalencia y valores límite tomados de la especificación, sin mirar el
  código. Por ejemplo, contraseña de 7, 8, 72 y 73 caracteres, o altura de muro de 1,79, 1,80, 6,00 y 6,01 m.
- **03 Extremo a extremo (PE):** un usuario nuevo se registra, mide, exporta, valida, saca el informe y borra su
  proyecto. Después se comprueba que nadie más vea esos datos.
- **Criterio de aprobación:** cada consulta cumple sus aserciones `pm.test`: código HTTP, contenido de la respuesta
  y tiempo de respuesta menor a 5 s. Además, ninguna cambia de resultado entre corridas.

Para abrirla en Postman: importar la colección y el entorno, elegir «MetriK local» y hacer *Run collection*.
Primero va «00 Preparación».

## 2. Datos técnicos

<!-- AUTO-GENERATED:datos -->
| Dato | Valor |
| --- | --- |
| Herramienta | Postman (colección v2.1) ejecutada con Newman 6.2.3 |
| Entorno | Node v24.21.0 · Docker 29.7.2 |
| Base de datos / servidor | API (imagen del Dockerfile) + PostgreSQL 16, docker-compose.pruebas.yml |
| Commit probado | `1bb2f7e` |
| Fecha de la corrida | 2026-12-09 |
| Corridas guardadas | 5 |
| Comando (desde backend/, con Docker abierto) | `scripts/correr_postman.sh -n 5` |
<!-- /AUTO-GENERATED:datos -->

## 3. Código de prueba

<!-- AUTO-GENERATED:codigo -->
| Carpeta de la colección | Consultas | Casos |
| --- | --- | --- |
| 00 Preparación | 5 | datos de la prueba |
| 01 Integración | 21 | PI-01 a PI-21 |
| 02 Caja negra | 39 | PC-01 a PC-39 |
| 03 Extremo a extremo | 12 | PE-01 a PE-12 |
| **Total** | **77** |  |

Código: [`generar_coleccion.py`](generar_coleccion.py) (fuente de verdad) genera [`MetriK.postman_collection.json`](MetriK.postman_collection.json) y [`local.postman_environment.json`](local.postman_environment.json); [`package.json`](package.json) fija las versiones de Newman.
<!-- /AUTO-GENERATED:codigo -->

## 4. Salidas

<!-- AUTO-GENERATED:salidas -->
Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).

| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| run-1 | 180 | 180 | 0 | 0 | 0 | 3,17 | — |
| run-2 | 180 | 180 | 0 | 0 | 0 | 2,93 | — |
| run-3 | 180 | 180 | 0 | 0 | 0 | 3,14 | — |
| run-4 | 180 | 180 | 0 | 0 | 0 | 3,37 | — |
| run-5 | 180 | 180 | 0 | 0 | 0 | 3,23 | — |

**Tiempo por corrida:** 3,17 ± 0,16 s (media ± DE).

**Inestables** (resultado distinto entre corridas): 0.

Reportes originales en [`resultados/`](resultados): [`origen.txt`](resultados/origen.txt), [`resumen.csv`](resultados/resumen.csv), [`resumen.md`](resultados/resumen.md) y [`run-1/`](resultados/run-1), [`run-2/`](resultados/run-2), [`run-3/`](resultados/run-3), [`run-4/`](resultados/run-4), [`run-5/`](resultados/run-5).
<!-- /AUTO-GENERATED:salidas -->

La colección se corre en dos partes, que empiezan las dos con «00 Preparación»:
- integración + extremo a extremo;
- caja negra.

El resumen cuenta una sola vez las aserciones de la preparación.
