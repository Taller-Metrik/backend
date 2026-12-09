#!/usr/bin/env bash
# Corre la colección de Postman (pruebas/postman) N veces con Newman contra el servidor local de
# docker-compose.pruebas.yml (API + PostgreSQL 16 desechable) y guarda los reportes ORIGINALES de cada corrida.
#
# Uso (desde backend/, en Git Bash o Linux, con Docker abierto y Node instalado):
#   scripts/correr_postman.sh                # 5 corridas
#   scripts/correr_postman.sh -n 3 -o /c/ruta/salida
#   scripts/correr_postman.sh -k             # deja el servidor encendido al terminar
#
#   -n  número de corridas (5)
#   -o  carpeta base de salida (../../evidencias/postman, fuera del repo)
#   -k  no apagar el servidor al final
#
# Cada corrida queda en <salida>/<fecha>_<commit>/run-<k>/ con dos ejecuciones de Newman:
#   integracion-e2e  → carpetas 00 Preparación, 01 Integración y 03 Extremo a extremo
#   caja-negra       → carpetas 00 Preparación y 02 Caja negra, con los datos de casos_caja_negra.json
# y por cada una: junit-<nombre>.xml · <nombre>.html (htmlextra) · <nombre>.json · <nombre>.log (consola completa).
# Al final scripts/resumir_corridas.py escribe resumen.md y resumen.csv desde los XML (incluidas las fallas).
set -euo pipefail

N=5
MANTENER=0
BACKEND="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SALIDA_BASE="$(cd "$BACKEND/.." && pwd)/evidencias/postman"
POSTMAN="$BACKEND/pruebas/postman"
COMPOSE=(docker compose -f "$BACKEND/docker-compose.pruebas.yml")

while getopts "n:o:kh" opt; do
  case "$opt" in
    n) N="$OPTARG" ;;
    o) SALIDA_BASE="$OPTARG" ;;
    k) MANTENER=1 ;;
    *) sed -n '2,19p' "$0"; exit 2 ;;
  esac
done

if [ ! -x "$POSTMAN/node_modules/.bin/newman" ]; then
  echo "Instalando Newman (versiones fijas de package.json)..."
  (cd "$POSTMAN" && npm install --no-fund --no-audit)
fi
NEWMAN="$POSTMAN/node_modules/.bin/newman"

COMMIT="$(git -C "$BACKEND" rev-parse --short HEAD)"
SALIDA="$SALIDA_BASE/$(date +%Y%m%d-%H%M%S)_${COMMIT}"
mkdir -p "$SALIDA"

echo "Levantando el servidor de pruebas (docker-compose.pruebas.yml)..."
"${COMPOSE[@]}" up -d --build --wait
if [ "$MANTENER" -eq 0 ]; then
  trap '"${COMPOSE[@]}" down -v >/dev/null 2>&1 || true' EXIT
fi

(cd "$POSTMAN" && python generar_coleccion.py)

correr() {  # $1 = carpeta de la corrida, $2 = nombre, resto = argumentos de newman
  local dir="$1" nombre="$2"; shift 2
  # Newman sale con código ≠ 0 si alguna aserción falla: se registra y se sigue (las fallas son evidencia)
  "$NEWMAN" run "$POSTMAN/MetriK.postman_collection.json" -e "$POSTMAN/local.postman_environment.json" "$@" \
    --reporters cli,junit,json,htmlextra \
    --reporter-junit-export "$dir/junit-$nombre.xml" \
    --reporter-json-export "$dir/$nombre.json" \
    --reporter-htmlextra-export "$dir/$nombre.html" \
    --reporter-htmlextra-title "MetriK — $nombre — $(basename "$dir")" \
    --color off 2>&1 | tee "$dir/$nombre.log" >/dev/null || true
  echo "  $nombre: $(grep -E '│\s+assertions' "$dir/$nombre.log" | tr -s ' │' ' ')"
}

for k in $(seq 1 "$N"); do
  RUN="$SALIDA/run-$k"
  mkdir -p "$RUN"
  echo "Corrida $k de $N"
  {
    echo "fecha: $(date -Iseconds)"
    echo "commit: $(git -C "$BACKEND" rev-parse HEAD)"
    echo "node: $(node --version)"
    echo "newman: $("$NEWMAN" --version)"
    echo "docker: $(docker --version)"
    echo "servidor: docker-compose.pruebas.yml (API de la imagen del Dockerfile + postgres:16)"
  } > "$RUN/entorno.txt"
  correr "$RUN" integracion-e2e --folder "00 Preparación" --folder "01 Integración" --folder "03 Extremo a extremo"
  correr "$RUN" caja-negra -d "$POSTMAN/casos_caja_negra.json" --folder "00 Preparación" --folder "02 Caja negra"
done

PYTHONIOENCODING=utf-8 python "$BACKEND/scripts/resumir_corridas.py" "$SALIDA"
echo "Reportes en: $SALIDA"
