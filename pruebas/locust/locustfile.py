"""Prueba de carga y concurrencia de la API de MetriK con Locust.

Cada usuario virtual es un topógrafo que usa la app: se registra, inicia sesión, crea su proyecto y luego,
mientras dura la prueba, repite lo que hace la app con pesos parecidos al uso real (más lecturas que escrituras).

Corre con scripts/correr_carga.sh (10, 50, 100 y 200 usuarios simultáneos, varias repeticiones), o a mano:
    locust -f locustfile.py --headless -u 50 -r 10 -t 3m --host http://localhost:8000

Los recorridos simulados usan semilla fija y son los mismos de la colección de Postman.
Toda respuesta distinta de la esperada cuenta como falla en el reporte de Locust (no se ocultan).
"""

import itertools
import math
import random
import uuid

from locust import HttpUser, between, task

API = "/api/v1"
_ORIGEN = (-8.1300, -79.0400)
_R = 6_371_000.0


def _rect(ancho, largo, paso):
    poly = [(0, 0), (ancho, 0), (ancho, largo), (0, largo)]
    for i in range(4):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 4]
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / paso))
        for k in range(n):
            yield x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n


def _interior(seed=1):
    rng = random.Random(seed)
    pts = [
        [round(x + rng.gauss(0, 0.03), 4), round(y + rng.gauss(0, 0.03), 4)] for x, y in _rect(5.0, 4.0, 0.05)
    ]
    return [*pts, pts[0]]


def _gps(seed=2):
    rng = random.Random(seed)
    lat0, lon0 = _ORIGEN
    out = []
    for t, (x, y) in enumerate(_rect(40.0, 25.0, 2.0)):
        x, y = x + rng.gauss(0, 1.0), y + rng.gauss(0, 1.0)
        out.append(
            {
                "lat": round(lat0 + math.degrees(y / _R), 8),
                "lon": round(lon0 + math.degrees(x / (_R * math.cos(math.radians(lat0)))), 8),
                "accuracy_m": 3.0,
                "timestamp_s": t * 1.5,
            }
        )
    return out


INTERIOR = _interior()
GPS = _gps()
L = [[0, 0], [6, 0], [6, 3], [3, 3], [3, 5], [0, 5]]
_contador = itertools.count()


class Topografo(HttpUser):
    wait_time = between(1, 3)  # el usuario piensa entre acción y acción

    def on_start(self):
        email = f"carga.{uuid.uuid4().hex[:12]}.{next(_contador)}@pruebas.metrik.pe"
        clave = "clave-carga-12345"
        self.client.post(f"{API}/auth/register", json={"email": email, "full_name": "Carga", "password": clave},
                         name="auth/register")  # fmt: skip
        r = self.client.post(
            f"{API}/auth/login", data={"username": email, "password": clave}, name="auth/login"
        )
        self.client.headers["Authorization"] = f"Bearer {r.json().get('access_token', '') if r.ok else ''}"
        r = self.client.post(f"{API}/projects", json={"name": "Proyecto de carga"}, name="projects [POST]")
        self.project = r.json().get("id") if r.ok else None
        self.surveys: list[int] = []
        if self.project:
            self.guardar_recorrido()

    @task(4)
    def listar_proyectos(self):
        self.client.get(f"{API}/projects", name="projects [GET]")

    @task(3)
    def ver_recorrido(self):
        if self.surveys:
            self.client.get(f"{API}/surveys/{random.choice(self.surveys)}", name="surveys/{id} [GET]")

    @task(2)
    def guardar_recorrido(self):
        if not self.project:
            return
        with self.client.post(
            f"{API}/projects/{self.project}/surveys",
            json={"name": "Sala", "mode": "interior", "points": INTERIOR},
            name="projects/{id}/surveys [POST interior]",
            catch_response=True,
        ) as r:
            if r.status_code != 201:
                r.failure(f"HTTP {r.status_code}")
            elif not 18.5 <= r.json().get("area_m2", 0) <= 21.5:
                r.failure(f"área fuera de rango: {r.json().get('area_m2')}")
            else:
                self.surveys.append(r.json()["id"])

    @task(1)
    def guardar_terreno_gps(self):
        if self.project:
            self.client.post(f"{API}/projects/{self.project}/surveys",
                             json={"name": "Lote", "mode": "exterior", "gps_points": GPS},
                             name="projects/{id}/surveys [POST exterior]")  # fmt: skip

    @task(2)
    def analizar_poligono(self):
        self.client.post(f"{API}/geometry/analyze", json={"vertices": L}, name="geometry/analyze")

    @task(1)
    def suavizar(self):
        self.client.post(f"{API}/geometry/smooth", json={"points": INTERIOR}, name="geometry/smooth")

    @task(1)
    def area_gps(self):
        self.client.post(f"{API}/gps/area", json={"points": GPS}, name="gps/area")

    @task(1)
    def exportar_dxf(self):
        if self.surveys:
            self.client.get(f"{API}/surveys/{random.choice(self.surveys)}/export/dxf?etapa=comparar",
                            name="surveys/{id}/export/dxf")  # fmt: skip

    @task(1)
    def informe_pdf(self):
        if self.surveys:
            self.client.get(
                f"{API}/surveys/{random.choice(self.surveys)}/report.pdf", name="surveys/{id}/report.pdf"
            )
