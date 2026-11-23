"""Genera notebooks/05_microsimulacion_fovissste.ipynb (fuente versionada del notebook)."""
import nbformat as nbf
from pathlib import Path

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
celdas = [
md("""# 05. Microsimulación de la cartera FOVISSSTE, calibrada con fuentes oficiales

**Proyecto:** Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs
**Producto:** 1 y 2 – Diagnóstico y modelo analítico (construcción de los datos por crédito)

### Por qué una microsimulación
No hay datos públicos por acreditado. En lugar de inventar quién cae en mora, se reconstruye la cartera crédito por crédito y se le aplican **las reglas oficiales del crédito** mes a mes, de 2007 a octubre de 2026:

| Regla | Valor | Fuente |
|---|---|---|
| Descuento por nómina | 30 % del sueldo básico; al pensionarse, 30 % de la pensión | Folleto de créditos FOVISSSTE; Acuerdo 10.02.E.2025 |
| Actualización del saldo y la obligación | Con la unidad: salario mínimo hasta 2016, UMA desde 2017 | Art. 185 Ley del ISSSTE; confirmado con TFOVIS 14U |
| Tasa | 4 a 6 % según nivel salarial | Folleto; Acuerdo 17.1389.2025 |
| Plazo | 30 años | Folleto |
| Crédito deteriorado | Adeudo vencido de 6 mensualidades o más, por diferencia entre obligación y descuento | Acuerdos 10.02.E.2025 y 16.1394.2026 |

La mora **resulta** de esas reglas: de cómo crece el sueldo frente a la unidad, de la jubilación, de dejar el servicio o de que la dependencia deje de enterar descuentos.

### Cómo llamarlo
Es una **microsimulación calibrada con fuentes oficiales**. Puede presentarse como prototipo de gemelo digital de la cartera, aclarando que no está conectada a datos reales de FOVISSSTE; esa conexión es trabajo futuro.

**Versión anterior.** La versión 1 (`notebooks/archivo/05_dataset_sintetico_v1.ipynb`) sorteaba el incumplimiento con una fórmula de coeficientes elegidos a mano y usaba el perfil de hipotecas aseguradas de la CNSF. Se sustituye por esta."""),
md("## 1. Parámetros y su sustento"),
code("""import sys, json, time
sys.path.append('..')

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from src import microsim as M
from src.utils import RAIZ, PROCESSED, aplicar_estilo, guardar, etiqueta_final, AZUL, NARANJA, AQUA, AMARILLO, TINTA2, MUTED, EJE

aplicar_estilo()
pct = FuncFormatter(lambda v, _: f'{v:.0f}%')
SINTETICO = RAIZ / 'data' / 'synthetic'

tabla_p = M.tabla_parametros()
display(tabla_p['tipo'].value_counts().to_frame('parámetros'))
tabla_p[['parametro', 'tipo', 'valor', 'fuente']]"""),
code("""# Documento de sustento generado desde el mismo código (docs/sustento_parametros.md)
TIPOS = {'oficial': 'Regla oficial publicada', 'dato': 'Medido en una base del proyecto',
         'calibrado': 'Ajustado para reproducir TFOVIS 14U y cifras oficiales', 'supuesto': 'Supuesto declarado (se prueba su sensibilidad)'}
lineas = ['# Sustento de los parámetros de la microsimulación', '',
          'Generado por `notebooks/05_microsimulacion_fovissste.ipynb` a partir de `src/microsim.py`. No editar a mano.', '']
for tipo, titulo in TIPOS.items():
    lineas += [f'## {titulo}', '', '| Parámetro | Valor | Fuente | Nota |', '|---|---|---|---|']
    for _, r in tabla_p[tabla_p['tipo'] == tipo].iterrows():
        lineas.append(f"| `{r['parametro']}` | {r['valor'].replace('|', '/')} | {r['fuente'] or '—'} | {r['nota'] or '—'} |")
    lineas.append('')
(RAIZ / 'docs' / 'sustento_parametros.md').write_text('\\n'.join(lineas), encoding='utf-8')
print('Escrito docs/sustento_parametros.md')"""),
md("""## 2. La unidad del crédito frente al salario mínimo y al sueldo del sector público

La obligación de pago sube con la unidad; el descuento, con el sueldo básico. Desde 2019 el sueldo se mueve con los aumentos negociados entre Hacienda y la FSTSE (dato), no con la UMA ni con el salario mínimo."""),
code("""S = M.serie()
anios = range(2016, 2027)
k_jun = [M.k_de(a, 6) for a in anios]
unidad = S.unidad[k_jun] / S.unidad[k_jun[0]]
sm = S.sm[k_jun] / S.sm[k_jun[0]]
aum = M.valores()['aumento_salarial_sector_publico']
g = M.valores()['crecimiento_real_sueldo']
sueldo = [1.0]
for a in list(anios)[1:]:
    sueldo.append(sueldo[-1] * ((1 + aum[a]) if a in aum else (S.unidad[M.k_de(a, 6)] / S.unidad[M.k_de(a - 1, 6)]) * np.exp(g)))
ind = pd.DataFrame({'Unidad del crédito (UMA)': unidad, 'Sueldo sector público': sueldo, 'Salario mínimo': sm}, index=list(anios))
ind.to_csv(PROCESSED / 'microsim_indices_2016_2026.csv')

fig, ax = plt.subplots()
for col, color in zip(ind.columns, [NARANJA, AZUL, MUTED]):
    ax.plot(ind.index, 100 * ind[col], color=color, linestyle='--' if col == 'Salario mínimo' else '-')
    etiqueta_final(ax, ind.index[-1], 100 * ind[col].iloc[-1], f'{col}: {100 * ind[col].iloc[-1]:.0f}')
ax.set_title('Índices 2016 = 100: lo que sube la deuda, el sueldo y el salario mínimo')
ax.set_ylabel('Índice (2016 = 100)'); ax.set_xlim(2016, 2026.2)
guardar(fig, '05_indices_unidad_sueldo_sm.png'); plt.show()
print((100 * ind.pct_change()).round(1).loc[2019:])"""),
md("""**Lectura.** De 2016 a 2026 la UMA subió 61 % y el sueldo del sector público, en promedio, 86 % (los aumentos de 2024 a 2026 superaron con holgura a la UMA). Pero en 2019 y sobre todo en 2022 la UMA subió más que el aumento salarial: en esos años el descuento quedó atrás de la obligación, y quien tuvo aumentos menores al promedio se quedó atrás de forma permanente. El salario mínimo, que se multiplicó por cuatro, casi no toca a los acreditados de FOVISSSTE: solo funciona como piso de los sueldos más bajos."""),
md("""## 3. Calibración contra TFOVIS 14U

Tres parámetros no tienen fuente directa y se ajustan:
- **Crecimiento real del sueldo** (antes de 2019 y en las proyecciones) y **probabilidad anual de dejar el servicio**: se eligen para reproducir dos series del fideicomiso TFOVIS 14U de 2014 a 2024, la amortización regular del principal y el aumento de los intereses vencidos.
- **Dispersión del crecimiento del sueldo entre personas**: se elige para reproducir los 76 mil créditos de activos deteriorados que FOVISSSTE identificó en junio de 2026.

La cohorte comparable son los créditos simulados originados de 2007 a 2013, vigentes y al corriente en febrero de 2014."""),
code("""obj = M.objetivo_tfovis()
filas = []
t0 = time.time()
for mu in [0.012, 0.016, 0.020, 0.024]:
    for baja in [0.004, 0.006, 0.008]:
        c = {'crecimiento_real_sueldo': mu, 'baja_anual': baja}
        e = np.mean([M.error_calibracion(M.cohorte_tfovis(dict(c, semilla=s), n=20_000), obj) for s in (801, 11)])
        filas.append({'crecimiento_real_sueldo': mu, 'baja_anual': baja, 'error_tfovis': e})
rejilla = pd.DataFrame(filas)
print(f'{len(rejilla)} combinaciones en {time.time() - t0:.0f} s')
tabla_rejilla = rejilla.assign(crecimiento_real_sueldo=lambda d: (100 * d['crecimiento_real_sueldo']).map('{:.1f} %'.format),
                               baja_anual=lambda d: (100 * d['baja_anual']).map('{:.1f} %'.format))
tabla_rejilla.pivot(index='crecimiento_real_sueldo', columns='baja_anual', values='error_tfovis').round(3)"""),
code("""filas = []
for sigma in [0.01, 0.02, 0.03, 0.04, 0.05]:
    d, pob_s, _, _ = M.correr_historia({'dispersion_crecimiento_sueldo': sigma}, n=30_000)
    E = pob_s.attrs['expansion']; v = d[d['vigente_corte'] == 1]
    act_det = ((v['situacion_corte'] == 'Activo') & (v['k_origen'] <= M.K_CORTE - 60) & (v['meses_vencidos_corte'] >= 6)).sum() * E
    filas.append({'dispersion': sigma, 'activos_deteriorados_5_anios_o_mas': act_det,
                  'error_tfovis': M.error_calibracion(M.cohorte_tfovis({'dispersion_crecimiento_sueldo': sigma}, n=20_000), obj)})
disp = pd.DataFrame(filas).set_index('dispersion')
disp.round({'activos_deteriorados_5_anios_o_mas': -2, 'error_tfovis': 3})"""),
md("""**Elección.** Crecimiento real de 2 %, baja de 0.6 % anual y dispersión de 4 %. Las combinaciones con crecimiento de 1.6 a 2 % y baja de 0.4 a 0.6 % tienen errores casi iguales (diferencias menores que la variación entre semillas). La dispersión de 4 % es la que reproduce los 76 mil activos deteriorados; la cifra oficial excluye a quienes ya recibieron apoyo, así que la real es al menos esa, y una dispersión menor se queda corta. Son los valores de `src/microsim.py`.

El crecimiento real de 2 % anual antes de 2019 parece alto. Es probable que absorba una diferencia de composición: el fideicomiso tiene créditos más antiguos que la cohorte simulada, que amortizan más rápido. La sección 7 mide cuánto cambian los resultados con un valor de 0 %."""),
code("""sim = M.cohorte_tfovis(n=30_000)
comp = pd.concat({'TFOVIS 14U': obj, 'Simulación': sim}, axis=1)
comp.to_csv(PROCESSED / 'microsim_calibracion_tfovis.csv')
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
for ax, col, titulo in zip(axes, ['amort_regular_pct', 'int_vencidos_pct'],
                           ['Amortización regular (% del principal al año)', 'Intereses vencidos (% del principal)']):
    ax.plot(obj.index, obj[col], color=NARANJA, marker='o', label='TFOVIS 14U (real)')
    ax.plot(sim.index, sim[col], color=AZUL, marker='o', label='Microsimulación')
    ax.set_title(titulo, fontsize=11); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.1f}%'))
axes[0].legend(loc='upper left')
guardar(fig, '05_calibracion_tfovis.png'); plt.show()
print('Error de calibración:', round(M.error_calibracion(sim, obj), 3), 'puntos porcentuales')
comp.round(2)"""),
md("""**Lectura.** La simulación sigue la tendencia de las dos series: la amortización regular sube con los años y los intereses vencidos se acumulan, sobre todo desde 2020. Al inicio amortiza menos que el fideicomiso, por la diferencia de antigüedad de los créditos. Los intereses vencidos se comparan como aumento desde 2014, porque el fideicomiso ya arrancó con 0.5 %."""),
md("""## 4. Cartera completa y validación con cifras oficiales

**Cómo se arma la cartera y dónde queda la Ciudad de México.** La muestra es nacional: 60 mil créditos sorteados de la tabla de créditos en UMA otorgados de 2007 a 2025 por año, entidad y tipo, con peso igual al número de créditos de cada celda. Cada crédito simulado representa a unos 17.6 créditos reales, con el mismo factor para todo el país, y los totales de esta sección salen de sumar todas las entidades. La Ciudad de México no se ajusta a ninguna cifra: es el subconjunto de créditos cuya entidad es la ciudad (`es_cdmx`), y por eso pesa cerca de 6 % de la cartera vigente.

**Qué se calibró y qué se validó.** Se calibraron tres parámetros (crecimiento real del sueldo, baja del servicio y dispersión del sueldo) con TFOVIS 14U y con los 76 mil activos deteriorados. Esta última cifra se usó para ajustar, así que **no cuenta como validación**. Ninguna otra cifra de la tabla se usó para calibrar: el total de créditos vigentes es la comprobación independiente.

**Límites para la Ciudad de México.** El perfil del acreditado (sexo, edad y rango salarial) viene del SNIIV por año de origen, sumado sobre todas las entidades; lo que distingue a la ciudad son sus conteos reales de créditos por año y tipo. Los parámetros calibrados son nacionales y no hay una cifra oficial de la ciudad contra la cual validar, por lo que sus resultados son estimaciones del modelo, no datos observados. Con unos 51 mil créditos estimados (cerca de 3 mil simulados), la proporción de deteriorados de la ciudad cambia entre semillas y entornos de ejecución (en nuestras corridas, de 41 a 44 %): conviene citarla redondeada."""),
code("""t0 = time.time()
df, pob, fotos, cartera = M.correr_historia()
E = pob.attrs['expansion']
print(f'Simulación de {len(df):,} créditos, 2007-2026: {time.time() - t0:.1f} s | cada crédito representa {E:.1f} | perfil: {pob["fuente_perfil"].iloc[0]}')
v = df[df['vigente_corte'] == 1]
validacion = pd.DataFrame([
    {'indicador': 'Créditos vigentes', 'simulado': len(v) * E, 'oficial': '800 a 850 mil', 'fuente_oficial': 'ISSSTE y FOVISSSTE, 2025-2026',
     'uso': 'validación'},
    {'indicador': 'Créditos con problemas (deteriorados o saldo mayor al monto original)', 'simulado': (v['estado_corte'] != 'Sano').sum() * E,
     'oficial': 'cerca de 400 mil', 'fuente_oficial': 'Director del ISSSTE, abril y septiembre de 2026', 'uso': 'validación'},
    {'indicador': 'Activos deteriorados con crédito de 5 años o más', 'simulado':
     ((v['situacion_corte'] == 'Activo') & (v['k_origen'] <= M.K_CORTE - 60) & (v['meses_vencidos_corte'] >= 6)).sum() * E,
     'oficial': '76 mil (sin apoyo previo)', 'fuente_oficial': 'FOVISSSTE, 16 de junio de 2026', 'uso': 'calibración'},
    {'indicador': 'Créditos en riesgo que llegan a 6 meses vencidos en un año (%)',
     'simulado': 100 * df.loc[df['en_riesgo_t0'] == 1, M.OBJETIVO].mean(), 'oficial': '3.05 % con 3 o más mensualidades (hipotecas aseguradas, 2024)',
     'fuente_oficial': 'CNSF, archivo 53', 'uso': 'referencia (otra cartera)'},
])
validacion.to_csv(PROCESSED / 'microsim_validacion.csv', index=False)
validacion.round(1)"""),
md("""**Lectura.**
- **Vigentes:** la simulación da entre 800 y 808 mil créditos vigentes según la semilla y el entorno, dentro del rango oficial, sin haberse ajustado para ello.
- **Con problemas:** la simulación da bastante más de 400 mil. Es esperable por dos razones: la simulación no aplica los programas de 2025 y 2026 (que ya atendieron a más de 320 mil acreditados), y aquí cuenta como problema cualquier crédito cuyo saldo en pesos supere al monto original, criterio más amplio que el que usa FOVISSSTE en sus declaraciones.
- **Activos deteriorados:** la simulación da entre 79 y 83 mil contra 76 mil oficiales, pero esa cifra se usó para calibrar la dispersión del sueldo; no es una validación.
- **Mora anual:** entre 3.7 y 4.0 % de los créditos sin atraso llegan a 6 mensualidades vencidas en un año. La referencia del sector asegurador (3.05 %) cuenta 3 o más mensualidades y es otra cartera, así que sirve solo como orden de magnitud."""),
md("""## 5. Los tres grupos en octubre de 2026

- **Sano:** saldo en pesos menor o igual al monto original y menos de 6 mensualidades vencidas.
- **Ilusión de pago:** paga, pero debe más pesos de los que le prestaron (criterio de elegibilidad de los acuerdos de 2019, 2025 y 2026).
- **Deteriorado:** 6 mensualidades vencidas o más."""),
code("""orden = ['Sano', 'Ilusión de pago', 'Deteriorado']
grupos = v['estado_corte'].value_counts().reindex(orden).to_frame('creditos_simulados')
grupos['creditos_estimados'] = grupos['creditos_simulados'] * E
grupos['pct'] = 100 * grupos['creditos_simulados'] / len(v)
display(grupos.round(1))
por_sit = pd.crosstab(v['situacion_corte'], v['estado_corte'], normalize='index').reindex(columns=orden) * 100
por_sit['creditos_estimados'] = v['situacion_corte'].value_counts() * E
display(por_sit.round(1))
cdmx = pd.crosstab(np.where(v['es_cdmx'] == 1, 'Ciudad de México', 'Resto del país'), v['estado_corte'], normalize='index').reindex(columns=orden) * 100
cdmx['creditos_estimados'] = pd.Series(np.where(v['es_cdmx'] == 1, 'Ciudad de México', 'Resto del país')).value_counts() * E
display(cdmx.round(1))
grupos.to_csv(PROCESSED / 'microsim_grupos.csv')
por_sit.to_csv(PROCESSED / 'microsim_grupos_por_situacion.csv')"""),
code("""por_anio = pd.crosstab(v['anio_origen'], v['estado_corte'], normalize='index').reindex(columns=orden) * 100
fig, ax = plt.subplots(figsize=(11, 4.8))
base = np.zeros(len(por_anio))
for col, color in zip(orden, [AQUA, AMARILLO, NARANJA]):
    ax.bar(por_anio.index, por_anio[col], bottom=base, color=color, label=col, width=0.8, edgecolor='white', linewidth=0.5)
    base += por_anio[col].to_numpy()
ax.set_title('Estado en octubre de 2026 según el año de origen del crédito (vigentes)')
ax.set_xticks(range(2007, 2026, 2))
ax.set_ylabel('% de los créditos vigentes'); ax.yaxis.set_major_formatter(pct); ax.set_ylim(0, 100)
ax.legend(loc='upper center', ncol=3, bbox_to_anchor=(0.5, -0.12))
guardar(fig, '05_estado_por_anio_origen.png'); plt.show()
por_anio.round(1).T"""),
md("""**Lectura.**
1. **Entre los activos, el problema principal es la ilusión de pago:** cerca de la mitad paga puntual y debe más pesos que al principio. Uno de cada seis está deteriorado: son quienes tuvieron aumentos por debajo de la UMA, sobre todo en 2019 y 2022.
2. **El deterioro se concentra en pensionados y en quienes dejaron el servicio** (más de la mitad y tres de cada cuatro, respectivamente). Al pensionarse, el descuento pasa a 30 % de una pensión menor que el sueldo, mientras la obligación sigue subiendo con la UMA. Esto respalda con mecánica, no con un supuesto, la hipótesis del problema prototípico.
3. **Los créditos más antiguos están más deteriorados** porque sus acreditados ya se pensionaron. Los recientes están casi todos en ilusión de pago: en los primeros 15 años de un crédito a 30 años, la actualización con la UMA suele superar a lo que se amortiza.
4. **Ciudad de México** tiene más deteriorados que el resto del país (de 41 a 44 % frente a 34 a 37 %, según la semilla): sus créditos son en promedio cerca de dos años más antiguos y tiene más pensionados (de 39 a 43 % frente a 35 %). El perfil de ingreso y edad es nacional por año de origen; el SNIIV trae la entidad (`cve_ent`) y usarla es la mejora pendiente para afinar esta comparación."""),
md("""## 6. Cómo se ve un crédito por dentro

Un crédito de ejemplo: originado en marzo de 2008, acreditado de 47 años con sueldo de 4 veces la unidad, cuyo sueldo crece un poco menos que el promedio y que se pensiona en 2021 con 65 % de su sueldo. Desde octubre de 2026 se proyecta con inflación de 4 %."""),
code("""ejemplo = pob.iloc[[0]].copy()
ejemplo[['anio_origen', 'mes_origen', 'tipo', 'edad_origen', 'veces_unidad_origen']] = [2008, 3, 'Tradicional', 47, 4.0]
ejemplo['k_origen'] = M.k_de(2008, 3)
ejemplo['plazo_meses'] = 360
S_ej = M.serie(hasta_k=M.k_de(2040, 2), inflacion_futura=0.04)
U0 = S_ej.unidad[ejemplo['k_origen'].iloc[0]]
ejemplo['ingreso_origen'] = 4.0 * U0
ejemplo['tasa_anual'] = 0.0475
tm = 0.0475 / 12; fac = (1 - (1 + tm) ** -360) / tm
ejemplo['obligacion_origen'] = 0.30 * ejemplo['ingreso_origen']
ejemplo['monto_original'] = ejemplo['obligacion_origen'] * fac
ejemplo['lat_edad_retiro'] = 60.0; ejemplo['lat_reemplazo'] = 0.65; ejemplo['lat_crecimiento_real'] = 0.0
c1 = M.Cartera(ejemplo.reset_index(drop=True), {'baja_anual': 0.0, 'prepago_anual': 0.0, 'dependencia_morosa_anual': 0.0, 'choque_anual_sueldo': 0.0})
meses = range(ejemplo['k_origen'].iloc[0], M.k_de(2040, 1))
fotos_ej, _ = c1.correr(meses[0], meses[-1], S_ej, np.random.default_rng(1), fotos=set(meses))
tray = pd.DataFrame({'fecha': [M.fecha_de(k) for k in meses],
                     'saldo': [fotos_ej[k]['principal'][0] + fotos_ej[k]['int_vencido'][0] for k in meses],
                     'obligacion': [fotos_ej[k]['obligacion'][0] for k in meses],
                     'pago': [fotos_ej[k]['pago_mes'][0] for k in meses],
                     'adeudo': [fotos_ej[k]['adeudo'][0] for k in meses],
                     'vigente': [fotos_ej[k]['vigente'][0] for k in meses]}).set_index('fecha')
tray = tray[tray['vigente']]
monto = ejemplo['monto_original'].iloc[0]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
axes[0].plot(tray.index, tray['saldo'] / 1e3, color=NARANJA, label='Saldo en pesos')
axes[0].axhline(monto / 1e3, color=MUTED, linestyle='--', linewidth=1)
axes[0].text(tray.index[-1], monto / 1e3 * 0.985, f'Monto original: {monto / 1e3:,.0f} mil', color=TINTA2, fontsize=9, ha='right', va='top')
axes[0].set_title('Saldo del crédito (miles de pesos)', fontsize=11)
axes[1].plot(tray.index, tray['obligacion'], color=NARANJA, label='Obligación')
axes[1].plot(tray.index, tray['pago'], color=AZUL, label='Pago (descuento)')
axes[1].set_title('Obligación y pago mensual (pesos)', fontsize=11); axes[1].legend(loc='upper left')
for ax in axes:
    ax.axvline(pd.Timestamp('2026-10-01'), color=EJE, linewidth=1)
guardar(fig, '05_ejemplo_credito.png'); plt.show()
anual = tray.resample('YE').last()
anual['meses_vencidos'] = anual['adeudo'] / anual['obligacion']
anual.index = anual.index.year
anual.loc[[2008, 2012, 2016, 2020, 2021, 2022, 2026, 2030, 2035, 2037]].drop(columns='vigente').round(1)"""),
md("""**Lectura.** Mientras está activo, este acreditado paga algo más que su obligación (30 % del sueldo más las aportaciones), y aun así a partir de 2010 debe más pesos que el monto que le prestaron: es la ilusión de pago. Al pensionarse en 2021, su pago cae a unos 2 mil pesos frente a una obligación de 3 mil 300, que sigue subiendo con la UMA. Desde ahí el adeudo vencido crece cada mes: para octubre de 2026 suma más de 25 mensualidades y el saldo sigue subiendo, sin que el acreditado haya dejado de pagar un solo mes. Al terminar el plazo, en 2038, queda un saldo mayor que el monto original."""),
md("""## 7. Sensibilidad a los supuestos

Se vuelve a simular la cartera cambiando un supuesto a la vez. Una conclusión que se mantiene en todas las filas es robusta; una que cambia mucho depende del supuesto y debe presentarse con esa salvedad."""),
code("""casos = {
    'Calibración elegida': {},
    'Sin crecimiento real del sueldo antes de 2019': {'crecimiento_real_sueldo': 0.0},
    'Menos dispersión del sueldo (2 %)': {'dispersion_crecimiento_sueldo': 0.02},
    'Pensiones más bajas (50 a 80 % del sueldo)': {'reemplazo_pension': (0.50, 0.80)},
    'Pensiones más altas (80 a 100 % del sueldo)': {'reemplazo_pension': (0.80, 1.00)},
    'Retiro más tardío (65 años en promedio)': {'edad_retiro': (65, 3, 58, 70)},
    'Sin dependencias morosas': {'dependencia_morosa_anual': 0.0},
    'Más baja del servicio (1.5 % anual)': {'baja_anual': 0.015},
    'Nadie paga por su cuenta al dejar el servicio': {'pago_directo_tras_baja': 0.0},
    'Sin piso de salario mínimo': {'piso_salario_minimo': False},
}
filas = []
for nombre, cambios in casos.items():
    d, pb, _, _ = M.correr_historia(cambios, n=30_000)
    e = pb.attrs['expansion']; vv = d[d['vigente_corte'] == 1]
    filas.append({'caso': nombre, 'vigentes_miles': len(vv) * e / 1e3,
                  'ilusion_pct': 100 * (vv['estado_corte'] == 'Ilusión de pago').mean(),
                  'deteriorado_pct': 100 * (vv['estado_corte'] == 'Deteriorado').mean(),
                  'deteriorado_activos_pct': 100 * (vv.loc[vv['situacion_corte'] == 'Activo', 'estado_corte'] == 'Deteriorado').mean(),
                  'deteriorado_pensionados_pct': 100 * (vv.loc[vv['situacion_corte'] == 'Pensionado', 'estado_corte'] == 'Deteriorado').mean(),
                  'mora_anual_pct': 100 * d.loc[d['en_riesgo_t0'] == 1, M.OBJETIVO].mean()})
sensibilidad = pd.DataFrame(filas).set_index('caso')
sensibilidad.to_csv(PROCESSED / 'microsim_sensibilidad.csv')
sensibilidad.round(1)"""),
md("""**Lectura.** En todos los casos se mantiene el patrón central: el deterioro de los pensionados es entre dos y medio y ocho veces el de los activos, y la ilusión de pago afecta a más de un tercio de la cartera. Lo que más mueve el deterioro de los pensionados es el monto de la pensión (de 46 % a 76 % según el supuesto); el de los activos, la dispersión del sueldo. Por eso conseguir montos reales de pensión (anuario del ISSSTE) y la distribución de aumentos por rama (maestros, salud, administrativos) son los datos con más valor para afinar la simulación."""),
md("## 8. Guardar la cartera"),
code("""SINTETICO.mkdir(parents=True, exist_ok=True)
df.to_csv(SINTETICO / 'cartera_microsim.csv.gz', index=False, compression='gzip')
with open(SINTETICO / 'microsim_parametros.json', 'w', encoding='utf-8') as f:
    json.dump({k: (list(v) if isinstance(v, tuple) else v) for k, v in M.valores().items()}, f, ensure_ascii=False, indent=1, default=str)
print(f'{len(df):,} créditos | {df.shape[1]} columnas | expansión {E:.2f} | perfil: {pob["fuente_perfil"].iloc[0]}')"""),
md("""## 9. Limitaciones

- **Perfil del acreditado.** Sexo, edad y rango salarial al originar vienen del cubo FOVISSSTE del SNIIV (`python -m src.descarga_sniiv`), por año de origen y sumando las 32 entidades: el perfil es nacional, y la Ciudad de México solo se distingue por sus conteos de créditos por año y tipo. Si no existe `data/raw/sniiv/fovissste_perfil.csv`, el código usa distribuciones provisionales declaradas. Usar la entidad (`cve_ent`) es una mejora pendiente.
- **Créditos anteriores a 2007** no están en la población (no hay datos de otorgamiento por año). Son de los más deteriorados y los que más atendieron los programas de liquidación.
- **Sin programas.** La cartera simula lo que habría pasado sin los programas de 2025 y 2026; es la base para medir su efecto (notebook 07), no una foto de la cartera actual.
- **Supuestos con fuerte efecto:** pensión al retiro, edad de retiro y dispersión del sueldo. Ver la sección 7.
- **Aumentos salariales** de la rama administrativa; los maestros y la rama médica negocian aparte.
- **Tasa por nivel salarial:** se aplica a todos los años la tabla de 2025; la tasa media simulada (5.0 %) queda algo debajo de la de TFOVIS (5.4 %).
- **Monto del crédito:** no incluye el saldo de la subcuenta de vivienda ni el pago inicial.
- **Lo que los modelos aprendan** (notebook 06) son las consecuencias de estas reglas y supuestos, no el comportamiento observado de acreditados reales. A diferencia de la versión 1, la mora sale de reglas oficiales y no de coeficientes elegidos a mano."""),
]
nb = nbf.v4.new_notebook(cells=celdas, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                                 "language_info": {"name": "python"}})
nbf.write(nb, Path(__file__).resolve().parents[1] / "notebooks" / "05_microsimulacion_fovissste.ipynb")
print("ok")
