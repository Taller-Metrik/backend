#!/usr/bin/env bash
# Corre las pruebas del backend N veces en Docker (Python 3.12, igual que el CI) y guarda los reportes
# ORIGINALES de cada corrida, para que cada número del informe tenga su respaldo y se pueda repetir.
#
# Uso (desde backend/, en Git Bash o Linux, con Docker abierto):
#   scripts/correr_pruebas.sh                       # 5 corridas de todas las pruebas con SQLite
#   scripts/correr_pruebas.sh -n 5 -g integracion -d postgres
#   scripts/correr_pruebas.sh -n 3 -g funcionales -d postgres -o /c/ruta/salida
#
#   -n  número de corridas (5)
#   -g  todas | unitarias | integracion | funcionales (todas)
#   -d  sqlite | postgres  (postgres levanta un PostgreSQL 16 desechable y lo borra al final)
#   -o  carpeta base de salida (../../evidencias/corridas, fuera del repo)
#
# Cada corrida queda en <salida>/<fecha>_<commit>_<grupo>_<base>/run-<k>/:
#   junit.xml (JUnit de pytest) · pytest.log (consola completa) · coverage.xml + htmlcov/ (pytest-cov) · entorno.txt
# Al final scripts/resumir_corridas.py escribe resumen.md y resumen.csv desde esos XML (sin copiar nada a mano).
# Determinismo: PYTHONHASHSEED=0, simuladores de prueba y Monte Carlo con semilla fija, base nueva en cada corrida.
set -euo pipefail

N=5
GRUPO=todas
DB=sqlite
BACKEND="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SALIDA_BASE="$(cd "$BACKEND/.." && pwd)/evidencias/corridas"

while getopts "n:g:d:o:h" opt; do
  case "$opt" in
    n) N="$OPTARG" ;;
    g) GRUPO="$OPTARG" ;;
    d) DB="$OPTARG" ;;
    o) SALIDA_BASE="$OPTARG" ;;
    *) sed -n '2,20p' "$0"; exit 2 ;;
  esac
done

case "$GRUPO" in
  todas) RUTA=tests ;;
  unitarias) RUTA=tests/unit ;;
  integracion) RUTA=tests/integration ;;
  funcionales) RUTA=tests/functional ;;
  *) echo "Grupo desconocido: $GRUPO (todas|unitarias|integracion|funcionales)" >&2; exit 2 ;;
esac
case "$DB" in sqlite | postgres) ;; *) echo "Base desconocida: $DB (sqlite|postgres)" >&2; exit 2 ;; esac
[[ "$N" =~ ^[1-9][0-9]*$ ]] || { echo "-n debe ser un entero positivo" >&2; exit 2; }

docker info >/dev/null 2>&1 || { echo "Docker no está corriendo: abre Docker Desktop" >&2; exit 1; }

COMMIT="$(git -C "$BACKEND" rev-parse --short HEAD)"
[[ -z "$(git -C "$BACKEND" status --porcelain)" ]] || COMMIT="${COMMIT}-con-cambios"
OUT="$SALIDA_BASE/$(date +%Y-%m-%d_%H%M%S)_${COMMIT}_${GRUPO}_${DB}"
mkdir -p "$OUT"

# Rutas para Docker en Windows (Git Bash) y en Linux
host_path() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else echo "$1"; fi; }
export MSYS_NO_PATHCONV=1
IMAGEN=python:3.12-slim
docker image inspect metrik-backend-test >/dev/null 2>&1 && IMAGEN=metrik-backend-test

RED=()
DB_ENV=()
PG=metrik-pruebas-pg
if [[ "$DB" == postgres ]]; then
  docker network inspect metrik-pruebas >/dev/null 2>&1 || docker network create metrik-pruebas >/dev/null
  docker rm -f "$PG" >/dev/null 2>&1 || true
  # Credenciales desechables de un PostgreSQL efímero, solo para las pruebas (no son secretos)
  docker run -d --name "$PG" --network metrik-pruebas -e POSTGRES_USER=metrik -e POSTGRES_PASSWORD=metrik \
    postgres:16 >/dev/null
  trap 'docker rm -f "$PG" >/dev/null 2>&1 || true' EXIT
  until docker exec "$PG" pg_isready -U metrik >/dev/null 2>&1; do sleep 1; done
  RED=(--network metrik-pruebas)
  DB_ENV=(-e "TEST_DATABASE_URL=postgresql+asyncpg://metrik:metrik@$PG:5432/metrik_test")
fi

{
  echo "fecha_inicio: $(date -Iseconds)"
  echo "commit: $COMMIT ($(git -C "$BACKEND" rev-parse --abbrev-ref HEAD))"
  echo "grupo: $GRUPO ($RUTA)"
  echo "base: $DB"
  echo "corridas: $N"
  echo "imagen: $IMAGEN $(docker image inspect --format '{{.Id}}' "$IMAGEN" 2>/dev/null || true)"
  echo "comando: pytest $RUTA -p no:cacheprovider --junitxml --cov --cov-report=xml --cov-report=html"
} >"$OUT/entorno.txt"

FALLIDAS=0
for k in $(seq 1 "$N"); do
  RUN="$OUT/run-$k"
  mkdir -p "$RUN"
  if [[ "$DB" == postgres ]]; then
    docker exec "$PG" psql -q -U metrik -d postgres -c "DROP DATABASE IF EXISTS metrik_test" \
      -c "CREATE DATABASE metrik_test" >/dev/null
  fi
  echo "== Corrida $k de $N ($GRUPO, $DB) =="
  set +e
  docker run --rm "${RED[@]}" "${DB_ENV[@]}" \
    -v "$(host_path "$BACKEND"):/app" -v "$(host_path "$RUN"):/out" -v metrik-pip-cache:/root/.cache/pip -w /app \
    -e SECRET_KEY=clave-solo-para-pruebas-de-al-menos-32-caracteres \
    -e PYTHONHASHSEED=0 -e PYTHONDONTWRITEBYTECODE=1 -e COVERAGE_FILE=/tmp/.coverage \
    "$IMAGEN" bash -c "
      set -o pipefail
      pip install -q -r requirements-dev.txt >/dev/null 2>&1
      { echo \"inicio: \$(date -Iseconds)\"; python --version; pip freeze; } > /out/entorno.txt
      pytest $RUTA -p no:cacheprovider -o junit_family=xunit2 --junitxml=/out/junit.xml \
        --cov --cov-report=xml:/out/coverage.xml --cov-report=html:/out/htmlcov --cov-report=term 2>&1 \
        | tee /out/pytest.log
      code=\$?
      echo \"fin: \$(date -Iseconds) (código de salida \$code)\" >> /out/entorno.txt
      exit \$code"
  code=$?
  set -e
  [[ $code -eq 0 ]] || FALLIDAS=$((FALLIDAS + 1))
  echo "   → código de salida $code"
done

echo "fecha_fin: $(date -Iseconds)" >>"$OUT/entorno.txt"
set +e
docker run --rm -v "$(host_path "$BACKEND"):/app" -v "$(host_path "$OUT"):/out" -w /app \
  -e PYTHONDONTWRITEBYTECODE=1 "$IMAGEN" python scripts/resumir_corridas.py /out
RESUMEN=$?
set -e
echo
echo "Reportes en: $OUT"
echo "Corridas con fallas: $FALLIDAS de $N"
exit $((FALLIDAS > 0 || RESUMEN != 0))
