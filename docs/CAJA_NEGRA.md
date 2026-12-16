# Pruebas de caja negra de la API

39 casos (PC-01 a PC-39) de la carpeta «02 Caja negra» de la colección [`pruebas/postman/MetriK.postman_collection.json`](../pruebas/postman/README.md). Cada caso prueba el comportamiento externo de un endpoint **solo con entradas y salidas** (cuerpo enviado y código HTTP recibido), sin usar la implementación. Los métodos son partición de equivalencia (clases válidas e inválidas) y análisis de valores límite. Este documento lo genera [`scripts/generar_caja_negra.py`](../scripts/generar_caja_negra.py) desde la colección y los JSON originales de Newman: nada se copió a mano.

**Entorno común**

| Elemento | Valor |
|---|---|
| Servidor | docker-compose.pruebas.yml (API de la imagen del Dockerfile + postgres:16) (nunca producción) |
| Herramienta | Newman 6.2.3 (Node v22.19.0) |
| Commit | `7b4025c` |
| Fecha | 2026-12-09T11:45:37-05:00 |
| Corridas | 5 (base de datos nueva en cada una) |
| Reproducir | `scripts/correr_postman.sh` (requiere Docker y Node) |
| Logs y reportes | [`evidencias/postman/20261209-114329_7b4025c`](../evidencias/postman/20261209-114329_7b4025c/) (`run-N/caja-negra.json`, `.html`, `.log`, `junit-caja-negra.xml`) |

**Resultado:** 39 de 39 casos devolvieron el código esperado en las 5 corridas.

## Autenticación (RF-16)

| ID | Caso | Entrada | Método | Esperado | Resultado obtenido |
|---|---|---|---|---|---|
| PC-01 | Contraseña de 7 (límite − 1) | `POST /auth/register` · `{"email":"caja.GUID@pruebas.metrik.pe","full_name":"Caja Negra","password":"aaaaaaa"}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-02 | Contraseña de 8 (límite) | `POST /auth/register` · `{"email":"caja.GUID@pruebas.metrik.pe","full_name":"Caja Negra","password":"aaaaaaaa"}` | Valores límite | HTTP 201 | HTTP 201 en 5/5 corridas |
| PC-03 | Contraseña de 72 (límite) | `POST /auth/register` · `{"email":"caja.GUID@pruebas.metrik.pe","full_name":"Caja Negra","password":"a×72"}` | Valores límite | HTTP 201 | HTTP 201 en 5/5 corridas |
| PC-04 | Contraseña de 73 (límite + 1) | `POST /auth/register` · `{"email":"caja.GUID@pruebas.metrik.pe","full_name":"Caja Negra","password":"a×73"}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-05 | Correo con formato inválido | `POST /auth/register` · `{"email":"no-es-correo","full_name":"Caja Negra","password":"aaaaaaaa"}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-06 | Correo ya registrado | `POST /auth/register` · `{"email":"{{email}}","full_name":"Otra","password":"aaaaaaaa"}` | Partición de equivalencia | HTTP 409 | HTTP 409 en 5/5 corridas |

## Proyectos

| ID | Caso | Entrada | Método | Esperado | Resultado obtenido |
|---|---|---|---|---|---|
| PC-07 | Nombre de proyecto vacío (límite − 1) | `POST /projects` · `{"name":""}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-08 | Nombre de 120 caracteres (límite) | `POST /projects` · `{"name":"P×120"}` | Valores límite | HTTP 201 | HTTP 201 en 5/5 corridas |
| PC-09 | Nombre de 121 caracteres (límite + 1) | `POST /projects` · `{"name":"P×121"}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-22 | Recorrido exterior con 2 lecturas | `POST /projects/{{project_id}}/surveys` · `{"name":"Lote","mode":"exterior","gps_points":[{"lat":-8.13000596,"lon":-79.03997876,"accuracy_m":3.0,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-23 | Recorrido sin nombre | `POST /projects/{{project_id}}/surveys` · `{"name":"","mode":"interior","points":[[0.0214,0.0541],[0.0567,-0.0038],[0.0629,0.0239],[0.1269,0.0003],[0.1922,0.0742],[0.2597,0.0653],[0.2827,0.1008` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |

## Geometría y escala (RF-06, RF-07, RF-10)

| ID | Caso | Entrada | Método | Esperado | Resultado obtenido |
|---|---|---|---|---|---|
| PC-10 | 3 vértices (mínimo) | `POST /geometry/analyze` · `{"vertices":[[0,0],[4,0],[0,3]]}` | Valores límite | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-11 | 2 vértices (mínimo − 1) | `POST /geometry/analyze` · `{"vertices":[[0,0],[4,0]]}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-12 | Vértices de tipo texto | `POST /geometry/analyze` · `{"vertices":"abc"}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-13 | Cuerpo sin vértices | `POST /geometry/analyze` · `{}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-14 | Escala normalizada 1:50 | `POST /geometry/scale` · `{"lengths_m":[5],"denominator":50}` | Partición de equivalencia | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-15 | Escala no normalizada 1:33 | `POST /geometry/scale` · `{"lengths_m":[5],"denominator":33}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |

## GPS (RF-08, RF-09)

| ID | Caso | Entrada | Método | Esperado | Resultado obtenido |
|---|---|---|---|---|---|
| PC-16 | 3 lecturas GPS (mínimo) | `POST /gps/area` · `{"points":[{"lat":-8.13000596,"lon":-79.03997876,"accuracy_m":3.0,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.03997824,"accuracy_m":3.0,"timestamp` | Valores límite | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-17 | 2 lecturas GPS (mínimo − 1) | `POST /gps/area` · `{"points":[{"lat":-8.13000596,"lon":-79.03997876,"accuracy_m":3.0,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.03997824,"accuracy_m":3.0,"timestamp` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-18 | Latitud 90,0001 (fuera de rango) | `POST /gps/area` · `{"points":[{"lat":90.0001,"lon":-79.03997876,"accuracy_m":3.0,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.03997824,"accuracy_m":3.0,"timestamp_s":` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-19 | Precisión negativa | `POST /gps/area` · `{"points":[{"lat":-8.13000596,"lon":-79.03997876,"accuracy_m":-1,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.03997824,"accuracy_m":3.0,"timestamp_` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-20 | Transporte desconocido | `POST /gps/area` · `{"points":[{"lat":-8.13000596,"lon":-79.03997876,"accuracy_m":3.0,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.03997824,"accuracy_m":3.0,"timestamp` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-21 | Precisión máxima 0 | `POST /gps/area` · `{"points":[{"lat":-8.13000596,"lon":-79.03997876,"accuracy_m":3.0,"timestamp_s":0.0},{"lat":-8.12999868,"lon":-79.03997824,"accuracy_m":3.0,"timestamp` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |

## Recorridos, acabados, cerco y validación

| ID | Caso | Entrada | Método | Esperado | Resultado obtenido |
|---|---|---|---|---|---|
| PC-24 | Tipo de cerco desconocido | `POST /surveys/{{survey_ext}}/fence` · `{"kind":"madera"}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-25 | Portón en un lado que no existe | `POST /surveys/{{survey_ext}}/fence` · `{"kind":"wire","gates":[{"side":9,"width_m":3}]}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-26 | Precio negativo | `POST /surveys/{{survey_ext}}/fence` · `{"kind":"wire","prices":{"posts_total":-1}}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-27 | Recorrido inexistente | `POST /surveys/999999/fence` · `{"kind":"wire"}` | Partición de equivalencia | HTTP 404 | HTTP 404 en 5/5 corridas |
| PC-28 | Altura 1,79 m (límite − 0,01) | `POST /surveys/{{survey_int}}/finishes` · `{"height_m":1.79}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-29 | Altura 1,80 m (límite) | `POST /surveys/{{survey_int}}/finishes` · `{"height_m":1.8}` | Valores límite | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-30 | Altura 6,00 m (límite) | `POST /surveys/{{survey_int}}/finishes` · `{"height_m":6.0}` | Valores límite | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-31 | Altura 6,01 m (límite + 0,01) | `POST /surveys/{{survey_int}}/finishes` · `{"height_m":6.01}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-32 | Acabados en un terreno GPS | `POST /surveys/{{survey_ext}}/finishes` · `{"height_m":2.5}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-33 | 1 lectura de wincha (mínimo) | `PUT /surveys/{{survey_int}}/references` · `{"walls":[{"wall_index":0,"readings_m":[5.0]}]}` | Valores límite | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-34 | 5 lecturas (máximo) | `PUT /surveys/{{survey_int}}/references` · `{"walls":[{"wall_index":0,"readings_m":[5.0,5.0,5.0,5.0,5.0]}]}` | Valores límite | HTTP 200 | HTTP 200 en 5/5 corridas |
| PC-35 | 6 lecturas (máximo + 1) | `PUT /surveys/{{survey_int}}/references` · `{"walls":[{"wall_index":0,"readings_m":[5.0,5.0,5.0,5.0,5.0,5.0]}]}` | Valores límite | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-36 | Sin lecturas | `PUT /surveys/{{survey_int}}/references` · `{"walls":[{"wall_index":0,"readings_m":[]}]}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-37 | Índice de muro −1 | `PUT /surveys/{{survey_int}}/references` · `{"walls":[{"wall_index":-1,"readings_m":[5.0]}]}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-38 | Área real 0 | `PUT /surveys/{{survey_int}}/references` · `{"walls":[{"wall_index":0,"readings_m":[5.0]}],"real_area_m2":0}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
| PC-39 | Sin muros | `PUT /surveys/{{survey_int}}/references` · `{"walls":[]}` | Partición de equivalencia | HTTP 422 | HTTP 422 en 5/5 corridas |
