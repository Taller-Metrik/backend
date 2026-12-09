# Pruebas de la API contra el servidor real (Postman/Newman y Locust)

Las pruebas unitarias, de integración y funcionales de pytest están en `tests/`. Esta carpeta tiene las que se
corren **contra la API levantada** (la misma imagen de producción con PostgreSQL 16), en un servidor local
desechable (`docker-compose.pruebas.yml`); nunca contra Cloud Run ni la base de producción.

```
pruebas/
├── postman/
│   ├── MetriK.postman_collection.json   ← importar en Postman (Import → archivo)
│   ├── local.postman_environment.json   ← entorno: base_url = http://localhost:8000/api/v1
│   ├── casos_caja_negra.json            ← datos de la carpeta «02 Caja negra» (39 casos)
│   ├── generar_coleccion.py             ← genera los tres JSON de arriba (fuente de verdad)
│   └── package.json                     ← Newman y newman-reporter-htmlextra con versión fija
└── locust/
    └── locustfile.py                    ← usuario virtual de la prueba de carga
```

## Colección de Postman

| Carpeta | Tipo de prueba | Casos |
| --- | --- | --- |
| 00 Preparación | (datos) usuario, sesión, proyecto, recorrido interior y exterior | 5 pedidos |
| 01 Integración | integración, cada endpoint contra API + PostgreSQL | PI-01 a PI-21 |
| 02 Caja negra | clases de equivalencia y valores límite según los esquemas de la API | PC-01 a PC-39 |
| 03 Extremo a extremo | flujo completo de un usuario nuevo (registro → informe → borrar) | PE-01 a PE-12 |

Para abrirla en Postman: levantar el servidor, importar la colección y el entorno, elegir el entorno
«MetriK local» y usar *Run collection*. La carpeta de caja negra se corre en el *Collection Runner* cargando
`casos_caja_negra.json` como archivo de datos.

## Ejecución por script (evidencias)

Desde `backend/`, en Git Bash o Linux, con Docker abierto:

```bash
scripts/correr_postman.sh -n 5                          # Newman, 5 corridas
scripts/correr_carga.sh                                 # Locust, 10/50/100/200 usuarios · 3 min · 3 repeticiones
docker compose -f docker-compose.pruebas.yml up -d --build --wait   # solo el servidor, para Postman a mano
```

Los reportes ORIGINALES de cada corrida (HTML, JUnit XML, JSON, CSV y la consola completa, fallas incluidas)
quedan fuera del repositorio, en `../evidencias/postman/` y `../evidencias/carga/`, con un `resumen.md`
generado desde esos archivos por `scripts/resumir_corridas.py` y `scripts/resumir_carga.py`.

Si se cambia la colección, editar `generar_coleccion.py` y volver a correrlo (`python generar_coleccion.py`);
los JSON generados se versionan para poder importarlos directo en Postman.
