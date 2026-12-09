# Pruebas de la API contra el servidor real (Postman/Newman y Locust)

Las pruebas unitarias, de integración y funcionales de pytest están en `tests/`. Esta carpeta tiene las que se
corren **contra la API levantada** (la misma imagen de producción con PostgreSQL 16), en un servidor local
desechable (`docker-compose.pruebas.yml`); nunca contra Cloud Run ni la base de producción.

```
pruebas/
├── postman/
│   ├── README.md                        ← escenario, datos técnicos y salidas
│   ├── MetriK.postman_collection.json   ← importar en Postman (Import → archivo)
│   ├── local.postman_environment.json   ← entorno: base_url = http://localhost:8000/api/v1
│   ├── generar_coleccion.py             ← genera los dos JSON de arriba (fuente de verdad)
│   ├── package.json                     ← Newman y newman-reporter-htmlextra con versión fija
│   └── resultados/                      ← reportes originales de las corridas
└── locust/
    ├── README.md                        ← escenario, datos técnicos y salidas
    ├── locustfile.py                    ← usuario virtual de la prueba de carga
    └── resultados/                      ← reportes originales de las corridas
```

## Documentación de cada tipo de prueba

Cada tipo de prueba tiene su carpeta con tres cosas: un `README.md` (escenario, datos técnicos, código de prueba y
salidas), el código de prueba y `resultados/` con los reportes originales de las corridas.

| Tipo de prueba | Herramienta | Carpeta |
| --- | --- | --- |
| Unitarias | pytest | [`tests/unit/`](../tests/unit/README.md) |
| Integración | pytest + PostgreSQL 16 | [`tests/integration/`](../tests/integration/README.md) |
| Funcionales | pytest + PostgreSQL 16 | [`tests/functional/`](../tests/functional/README.md) |
| API: integración, caja negra y extremo a extremo | Postman / Newman | [`pruebas/postman/`](postman/README.md) |
| Carga | Locust | [`pruebas/locust/`](locust/README.md) |

Las secciones de datos técnicos, código y salidas las genera `scripts/generar_readmes_pruebas.py`. Para
actualizarlas después de una corrida nueva (desde `backend/`):

```bash
python scripts/generar_readmes_pruebas.py --copiar unitarias=../evidencias/corridas/<carpeta>
python scripts/generar_readmes_pruebas.py
```

## Colección de Postman

| Carpeta | Tipo de prueba | Casos |
| --- | --- | --- |
| 00 Preparación | (datos) usuario, sesión, proyecto, recorrido interior y exterior | 5 pedidos |
| 01 Integración | integración, cada endpoint contra API + PostgreSQL | PI-01 a PI-21 |
| 02 Caja negra | clases de equivalencia y valores límite según los esquemas de la API | PC-01 a PC-39 |
| 03 Extremo a extremo | flujo completo de un usuario nuevo (registro → informe → borrar) | PE-01 a PE-12 |

Para abrirla en Postman: levantar el servidor, importar la colección y el entorno, elegir el entorno
«MetriK local» y usar *Run collection* (primero «00 Preparación», que crea el usuario, el proyecto y los
recorridos que usan las demás carpetas).

Cada caso es una consulta con su **JSON de entrada a la vista** y el código HTTP esperado en el nombre (por
ejemplo «PC-28 Altura 1,79 m (límite − 0,01) → 422»). Los scripts de la colección no arman datos: solo
comprueban la respuesta y guardan lo que devuelve la API (token, ids) para las consultas siguientes. El correo
de cada registro usa la variable dinámica `{{$guid}}` de Postman, porque no puede repetirse entre corridas.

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
