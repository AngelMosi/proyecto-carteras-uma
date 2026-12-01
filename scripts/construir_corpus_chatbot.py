"""Genera la parte del corpus del asistente que sale de datos del repositorio.

El resto del corpus (guías, preguntas frecuentes, reestructura 2026...) son archivos .md escritos a mano en
data/chatbot/corpus/, cada dato con su fuente. Este script solo escribe `cifras_uma_y_sueldos.md` a partir de
data/external/uma_salario_minimo_2016_2026.csv y data/processed/microsim_indices_2016_2026.csv, para que las cifras
que cita el asistente sean exactamente las del repositorio.

Uso (desde la raíz del repositorio):  python scripts/construir_corpus_chatbot.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / 'data' / 'chatbot' / 'corpus'


def main():
    uma = pd.read_csv(RAIZ / 'data' / 'external' / 'uma_salario_minimo_2016_2026.csv')
    idx = pd.read_csv(RAIZ / 'data' / 'processed' / 'microsim_indices_2016_2026.csv', index_col=0)
    g = uma['crecimiento_uma_pct'].dropna() / 100
    medio = float(np.prod(1 + g) ** (1 / len(g)) - 1)
    sueldo = idx['Sueldo sector público']
    sueldo_g = float(sueldo.iloc[-1] ** (1 / (len(sueldo) - 1)) - 1)
    filas = ['# Cifras: UMA y sueldos 2016-2026', '',
             'Fuentes: INEGI (valor de la UMA, DOF) y CONASAMI (salario mínimo), archivo data/external/uma_salario_minimo_2016_2026.csv del '
             'repositorio; índice de sueldo del sector público de la microsimulación del proyecto (data/processed/microsim_indices_2016_2026.csv).',
             '', '## ¿Cuánto ha valido la UMA cada año?']
    for _, r in uma.iterrows():
        cre = '' if pd.isna(r['crecimiento_uma_pct']) else f"; aumento respecto al año anterior: {r['crecimiento_uma_pct']:.2f} %"
        filas.append(f"- {int(r['anio'])}: {r['uma_diaria']:.2f} pesos diarios, {r['uma_mensual']:,.2f} al mes{cre}")
    filas += ['', '## ¿Cuánto sube la UMA en promedio y en sus extremos?',
              f"Entre 2017 y 2026 el aumento anual de la UMA fue de {g.min() * 100:.2f} % como mínimo, {medio * 100:.2f} % en promedio "
              f"compuesto y {g.max() * 100:.2f} % como máximo. Estos tres valores son los escenarios de la página «Mi crédito».",
              '', '## ¿Cuánto han subido los sueldos del sector público frente a la UMA?',
              f"Entre 2016 y 2026 el índice de sueldo del sector público creció {sueldo_g * 100:.2f} % al año en promedio compuesto "
              f"(acumulado {sueldo.iloc[-1]:.2f} veces) y el de la unidad del crédito (UMA) {idx.iloc[:, 0].iloc[-1] ** (1 / (len(idx) - 1)) * 100 - 100:.2f} % "
              f"(acumulado {idx.iloc[:, 0].iloc[-1]:.2f} veces). El salario mínimo subió mucho más (acumulado {idx['Salario mínimo'].iloc[-1]:.2f} veces). "
              'Un promedio no cubre todos los casos: en años en que la UMA sube más que tu sueldo, tu mensualidad en UMA pesa más sobre tu ingreso.']
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / 'cifras_uma_y_sueldos.md').write_text('\n'.join(filas) + '\n', encoding='utf-8')
    print('listo:', SALIDA / 'cifras_uma_y_sueldos.md')


if __name__ == '__main__':
    main()
