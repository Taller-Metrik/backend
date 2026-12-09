#!/usr/bin/env bash
# Prueba de carga y concurrencia con Locust contra el servidor local de docker-compose.pruebas.yml
# (la imagen de producción + PostgreSQL 16 desechable). Guarda los reportes ORIGINALES de Locust, fallas incluidas.
#
# Uso (desde backend/, en Git Bash o Linux, con Docker abierto):
#   scripts/correr_carga.sh                          # 10, 50, 100 y 200 usuarios · 3 min · 3 repeticiones
#   scripts/correr_carga.sh -u "10 50" -t 1m -n 2
#
#   -u  usuarios simultáneos a probar ("10 50 100 200")
#   -t  duración de cada corrida (3m)
#   -n  repeticiones de cada nivel (3)
#   -o  carpeta base de salida (../../evidencias/carga, fuera del repo)
#
# Cada corrida (base de datos nueva cada vez) queda en <salida>/<fecha>_<commit>/u<usuarios>/run-<k>/:
#   reporte.html (Locust) · locust_stats.csv, locust_stats_history.csv, locust_failures.csv, locust_exceptions.csv
#   locust.log (consola completa) · recursos.csv (CPU y RAM de la API y la base, cada 5 s) · entorno.txt
# Locust corre en su imagen oficial (versión fija), dentro de la misma red de Docker que la API.
set -euo pipefail

USUARIOS="10 50 100 200"
DURACION=3m
N=3
LOCUST_IMG=locustio/locust:2.37.10
BACKEND="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SALIDA_BASE="$(cd "$BACKEND/.." && pwd)/evidencias/carga"
COMPOSE=(docker compose -f "$BACKEND/docker-compose.pruebas.yml")

while getopts "u:t:n:o:h" opt; do
  case "$opt" in
    u) USUARIOS="$OPTARG" ;;
    t) DURACION="$OPTARG" ;;
    n) N="$OPTARG" ;;
    o) SALIDA_BASE="$OPTARG" ;;
    *) sed -n '2,17p' "$0"; exit 2 ;;
  esac
done

COMMIT="$(git -C "$BACKEND" rev-parse --short HEAD)"
SALIDA="$SALIDA_BASE/$(date +%Y%m%d-%H%M%S)_${COMMIT}"
mkdir -p "$SALIDA"
trap '"${COMPOSE[@]}" down -v >/dev/null 2>&1 || true' EXIT

"${COMPOSE[@]}" build -q api
docker pull -q "$LOCUST_IMG" >/dev/null

# Rutas que entiende Docker en Windows (Git Bash) y en Linux
win() { if command -v cygpath >/dev/null; then cygpath -w "$1"; else echo "$1"; fi; }

for u in $USUARIOS; do
  r=$(( u / 10 > 0 ? u / 10 : 1 ))  # todos los usuarios activos en ~10 s
  for k in $(seq 1 "$N"); do
    RUN="$SALIDA/u$u/run-$k"
    mkdir -p "$RUN"
    echo "== $u usuarios simultáneos · corrida $k de $N · $DURACION =="
    "${COMPOSE[@]}" down -v >/dev/null 2>&1 || true
    "${COMPOSE[@]}" up -d --wait >/dev/null 2>&1
    {
      echo "fecha: $(date -Iseconds)"
      echo "commit: $(git -C "$BACKEND" rev-parse HEAD)"
      echo "usuarios: $u · aparición: $r por segundo · duración: $DURACION"
      echo "locust: $LOCUST_IMG"
      echo "docker: $(docker --version)"
      echo "cpus: $(docker info --format '{{.NCPU}}') · memoria: $(docker info --format '{{.MemTotal}}') bytes"
      echo "servidor: docker-compose.pruebas.yml (uvicorn, 1 proceso) + postgres:16"
    } > "$RUN/entorno.txt"

    # Muestreo de CPU y memoria de los contenedores mientras dura la corrida
    echo "hora;contenedor;cpu;memoria" > "$RUN/recursos.csv"
    ( while true; do
        docker stats --no-stream --format "{{.Name}};{{.CPUPerc}};{{.MemUsage}}" \
          | grep metrik-pruebas | sed "s/^/$(date +%H:%M:%S);/" >> "$RUN/recursos.csv" || true
        sleep 5
      done ) &
    MUESTREO=$!

    # Locust sale con código 1 si hubo fallas: se registra y se sigue (las fallas son evidencia)
    MSYS_NO_PATHCONV=1 docker run --rm --network metrik-pruebas_default \
      -v "$(win "$BACKEND/pruebas/locust")":/mnt/locust:ro -v "$(win "$RUN")":/mnt/salida \
      "$LOCUST_IMG" -f /mnt/locust/locustfile.py --headless --host http://api:8080 \
      -u "$u" -r "$r" -t "$DURACION" --stop-timeout 10 \
      --csv /mnt/salida/locust --csv-full-history --html /mnt/salida/reporte.html \
      > "$RUN/locust.log" 2>&1 || true

    kill "$MUESTREO" 2>/dev/null || true
    wait "$MUESTREO" 2>/dev/null || true
    grep -E "^\s*Aggregated" "$RUN/locust.log" | tail -1 || echo "  (sin línea Aggregated: ver locust.log)"
  done
done

PYTHONIOENCODING=utf-8 python "$BACKEND/scripts/resumir_carga.py" "$SALIDA"
echo "Reportes en: $SALIDA"
