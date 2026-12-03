"""Servidor de reproducción para grabar la demostración sin Nemotron.

Escucha donde escucharía Ollama (127.0.0.1:11434) y, para cada pregunta, devuelve la respuesta REAL que Nemotron dio
en la evaluación con GPU del 1 de diciembre de 2026 (asistente/evaluacion/resultados/..._1h_gpu.csv). Si la pregunta no
está registrada, responde 404: no inventa nada. En el video se rotula como «prueba registrada».
"""
import csv
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CSV = sys.argv[1]
ESPERA = float(sys.argv[2]) if len(sys.argv) > 2 else 2.5
with open(CSV, encoding='utf-8') as f:
    RESP = {r['pregunta'].strip(): r['respuesta'] for r in csv.DictReader(f) if r.get('respuesta')}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        largo = int(self.headers.get('Content-Length', 0))
        cuerpo = json.loads(self.rfile.read(largo) or b'{}')
        ultimo = cuerpo.get('messages', [{}])[-1].get('content', '')
        m = re.search(r'PREGUNTA:\s*(.*)\s*$', ultimo, re.S)
        pregunta = (m.group(1) if m else ultimo).strip()
        texto = RESP.get(pregunta)
        if texto is None:
            self.send_response(404); self.end_headers(); return
        time.sleep(ESPERA)
        datos = json.dumps({'choices': [{'message': {'role': 'assistant', 'content': texto}}]}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(datos))); self.end_headers(); self.wfile.write(datos)


ThreadingHTTPServer(('127.0.0.1', 11434), H).serve_forever()
