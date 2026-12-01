"""Pruebas de la descarga del SNIIV contra un servidor local que imita a la API.

No tocan el servidor real. El servidor simulado responde con el mismo formato
observado el 13 de noviembre de 2026 y tarda 0.15 s por consulta, para poder
comprobar que la descarga con hilos es más rápida que la secuencial.

    python -m pytest tests/ -q        (o)        python tests/test_descarga_sniiv.py
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import descarga_sniiv as d  # noqa: E402

LATENCIA = 0.15
fallar_una_vez = set()


class ApiSimulada(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        time.sleep(LATENCIA)
        partes = self.path.strip("/").split("/")          # GetFOVISSSTE / años / estado / municipio / dims
        if self.path in fallar_una_vez:                   # simula una caída momentánea
            fallar_una_vez.discard(self.path)
            self.send_response(503); self.end_headers(); return
        anio = int(partes[1].split("%2C")[0].split(",")[0])
        dims = partes[4].replace("%2C", ",").split(",")
        fila = {"año": anio if "anio" in dims else 0, "acciones": 10, "monto": 1000.5}
        if "genero" in dims:
            fila["sexo"] = "Mujer"
        if "rango_edad" in dims:
            fila["grupo_edad"] = "30 a 59"
        if "rango_salarial" in dims:
            fila["rango_salarial"] = "2.61 a 4.00"
        if "valor_vivienda" in dims:
            fila["valor_vivienda"] = "No disponible"
        if "esquema" in dims:
            fila["esquema"] = "Pensionados"
        cuerpo = json.dumps([fila, dict(fila, acciones=5, monto=0.0)]).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(cuerpo)


def servidor():
    s = ThreadingHTTPServer(("127.0.0.1", 0), ApiSimulada)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"


def test_plan_y_url():
    consultas = d.plan()
    assert len(consultas) == len(d.CORTES) * len(d.ANIOS)
    assert all(len(v) <= 5 for v in d.CORTES.values()), "la API admite máximo 5 dimensiones"
    assert all("anio" in v for v in d.CORTES.values()), "sin `anio` la API regresa todo sumado"
    assert d.Consulta("perfil", 2020, "09").url().endswith(
        "/GetFOVISSSTE/2020,2020/09/000/anio,genero,rango_edad,rango_salarial,valor_vivienda")


def test_descarga_tabla_y_calidad():
    s, base = servidor()
    try:
        consultas = d.plan(anios=range(2020, 2024))
        resultados, _ = d.descargar(consultas, hilos=4, base=base)
        assert all(r["ok"] for r in resultados)
        assert [r["consulta"] for r in resultados] == consultas, "se conserva el orden"
        t = d.a_tabla(resultados, "perfil")
        assert list(t["anio"].unique()) == [2020, 2021, 2022, 2023]
        assert {"cve_ent", "sexo", "grupo_edad", "rango_salarial", "valor_vivienda", "acciones", "monto"} <= set(t.columns)
        q = d.revisar(t)
        assert q["acciones"] == 4 * 15 and q["filas_monto_cero"] == 4
        assert q["acciones_no_disponible_pct"] == 100.0
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            bit = d.guardar(resultados, 1.0, 4, destino=Path(tmp))
            assert bit["consultas_con_error"] == 0 and bit["consultas"] == len(consultas)
            assert {"fovissste_perfil.csv", "fovissste_esquema.csv", "fovissste_producto.csv",
                    "bitacora_descarga.json"} <= {f.name for f in Path(tmp).iterdir()}
    finally:
        s.shutdown()


def test_reintento_y_error():
    s, base = servidor()
    try:
        c = d.Consulta("perfil", 2021, "09")
        fallar_una_vez.add(c.url(""))            # ruta tal como la recibe el servidor
        r = d.bajar(c, base, espera=0.05)
        assert r["ok"] and r["intentos"] == 2, r
    finally:
        s.shutdown()
    r = d.bajar(d.Consulta("perfil", 2021, "09"), "http://127.0.0.1:9", intentos=2, espera=0.01, timeout=1)
    assert not r["ok"] and r["error"]


def test_paralelo_es_mas_rapido():
    s, base = servidor()
    try:
        consultas = d.plan(anios=range(2013, 2025), cortes=("perfil", "esquema"))    # 24 consultas
        tabla = d.benchmark(consultas, niveles=(1, 4, 8), base=base)
        assert (tabla["errores"] == 0).all()
        assert tabla["registros"].nunique() == 1, "todas las corridas bajan lo mismo"
        assert tabla.loc[tabla["hilos"] == 8, "aceleracion"].iloc[0] > 3
        assert len(tabla) == 3
    finally:
        s.shutdown()


if __name__ == "__main__":
    test_plan_y_url(); test_descarga_tabla_y_calidad(); test_reintento_y_error()
    print(test_paralelo_es_mas_rapido().round(3).to_string(index=False))
    print("Pruebas correctas")
