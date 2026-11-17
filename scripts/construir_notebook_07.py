"""Genera notebooks/07_programas_oficiales.ipynb (fuente versionada del notebook)."""
import nbformat as nbf
from pathlib import Path

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
celdas = [
md("""# 07. Programas oficiales de FOVISSSTE: cobertura, costo y huecos

**Proyecto:** Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs
**Producto:** 3 – Propuesta de intervención (base de evidencia)

El problema prototípico pide evaluar si los programas vigentes deben **ampliarse, modificarse o complementarse**. Este notebook aplica a la cartera microsimulada (notebook 05) las reglas de cuatro programas oficiales y mide:

1. **Cobertura:** a quién alcanza cada programa y a quién deja fuera.
2. **Costo:** cuánto deja de cobrar la institución, en valor presente, frente a no hacer nada.
3. **Efecto:** cuánto cambia el pago del acreditado y cuántos créditos siguen deteriorados cinco años después.

Cada programa se evalúa por separado sobre la cartera de octubre de 2026 **sin programas previos**, con los mismos acreditados y los mismos eventos aleatorios que la proyección sin programa. Por eso los costos de distintos programas no se suman.

**Advertencias.** Las reglas vienen de los acuerdos publicados y de las notas oficiales (ver `docs/investigacion_fovissste.md`). Dos condiciones de 2026 no están publicadas en las notas: la definición de los grupos de pago inicial (17, 24 y 113 mil pesos) y el cálculo de la quita. El pago inicial no se modela y la quita se calcula como en el programa de 2019. Hay que confirmarlas con el texto del acuerdo en el DOF."""),
code("""import sys, json, time
sys.path.append('..')
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from src import microsim as M, programas as P
from src.utils import RAIZ, PROCESSED, aplicar_estilo, guardar, AZUL, NARANJA, AQUA, AMARILLO, MAGENTA, TINTA2, MUTED

aplicar_estilo()
pct = FuncFormatter(lambda v, _: f'{v:.0f}%')
df, pob, fotos, cartera = M.correr_historia()
E = pob.attrs['expansion']
print(f'Cartera a octubre de 2026: {(df["vigente_corte"] == 1).sum() * E:,.0f} créditos vigentes estimados')"""),
md("## 1. Los programas"),
code("""VIGENCIA = {'uma_pesos_2019': 'Concluido (diciembre de 2024)',
            'congelamiento_2025': 'Hasta concluir su aplicación',
            'pensionados_2025': 'Un año desde su publicación en 2025',
            'deteriorados_2026': 'Desde el 16 de noviembre de 2026, por un año',
            'ampliacion_pensionados': 'Propuesta ilustrativa', 'preventiva_activos': 'Propuesta ilustrativa'}
TODOS = {**P.PROGRAMAS, **P.ALTERNATIVAS}
pd.DataFrame([{'programa': p.nombre, 'vigencia': VIGENCIA[k], 'fuente': p.fuente, 'quién califica': p.elegibilidad,
               'condiciones': p.condiciones} for k, p in TODOS.items()]).set_index('programa')"""),
md("## 2. Cobertura: ¿a quién alcanza cada programa?"),
code("""el = P.elegibles(cartera)
v = df['vigente_corte'].to_numpy() == 1
estado, situacion = df['estado_corte'].to_numpy(), df['situacion_corte'].to_numpy()
filas = []
for k, m in el.items():
    filas.append({'programa': TODOS[k].nombre, 'creditos_elegibles': m.sum() * E,
                  '% de vigentes': 100 * m.sum() / v.sum(),
                  '% de deteriorados': 100 * (m & (estado == 'Deteriorado')).sum() / (estado == 'Deteriorado').sum(),
                  '% en ilusión de pago': 100 * (m & (estado == 'Ilusión de pago')).sum() / (estado == 'Ilusión de pago').sum()})
cobertura = pd.DataFrame(filas).set_index('programa')
cobertura.to_csv(PROCESSED / 'programas_cobertura.csv')
cobertura.round(1)"""),
md("""### ¿Quién queda fuera de los programas recientes?

Se consideran los tres programas de 2025 y 2026 (congelamiento, pensionados y deteriorados 2026). Un crédito con problemas queda **sin programa** si no califica para ninguno."""),
code("""recientes = el['congelamiento_2025'] | el['pensionados_2025'] | el['deteriorados_2026']
con_problema = v & (estado != 'Sano')
t = pd.DataFrame({'estado': estado, 'situacion': situacion, 'antig': (M.K_CORTE - df['k_origen']) / 12,
                  'cubierto': recientes, 'v': con_problema})[con_problema]
t['antiguedad'] = pd.cut(t['antig'], [0, 5, 10, 40], right=False, labels=['menos de 5 años', '5 a 9 años', '10 años o más'])
huecos = (t.groupby(['estado', 'situacion', 'antiguedad'], observed=True)
            .agg(creditos=('cubierto', 'size'), sin_programa=('cubierto', lambda s: (~s).sum())))
huecos['creditos_estimados'] = huecos['creditos'] * E
huecos['sin_programa_estimados'] = huecos['sin_programa'] * E
huecos['% sin programa'] = 100 * huecos['sin_programa'] / huecos['creditos']
huecos = huecos.drop(columns=['creditos', 'sin_programa'])
huecos.to_csv(PROCESSED / 'programas_huecos.csv')
print(f"Créditos con problemas sin ningún programa reciente: {(~t['cubierto']).sum() * E:,.0f} de {len(t) * E:,.0f} ({100 * (~t['cubierto']).mean():.0f} %)")
huecos.sort_values('sin_programa_estimados', ascending=False).round(0).head(12)"""),
code("""resumen_huecos = t.assign(grupo=t['estado'] + ' · ' + t['situacion']).groupby('grupo').agg(
    cubiertos=('cubierto', 'sum'), sin_programa=('cubierto', lambda s: (~s).sum())) * E
resumen_huecos = resumen_huecos.sort_values('sin_programa')
fig, ax = plt.subplots(figsize=(10, 4.6))
y = np.arange(len(resumen_huecos))
ax.barh(y, resumen_huecos['cubiertos'] / 1e3, color=AZUL, height=0.6, label='Califica para algún programa reciente')
ax.barh(y, resumen_huecos['sin_programa'] / 1e3, left=resumen_huecos['cubiertos'] / 1e3, color=NARANJA, height=0.6, label='Sin programa')
ax.set_yticks(y); ax.set_yticklabels(resumen_huecos.index)
ax.set_title('Créditos con problemas y cobertura de los programas de 2025 y 2026')
ax.set_xlabel('Miles de créditos'); ax.grid(axis='y', visible=False); ax.grid(axis='x', visible=True)
ax.legend(loc='lower right')
guardar(fig, '07_cobertura_programas.png'); plt.show()"""),
md("""**Lectura.** Casi todo el hueco está en un solo grupo: los **activos en ilusión de pago con créditos de menos de 10 años** (unos 200 mil). Pagan puntual, deben más de lo que les prestaron y no califican ni al congelamiento (pide 10 años) ni a la reestructura de 2026 (pide 6 mensualidades vencidas). Muy por debajo siguen los **acreditados que dejaron el servicio** con créditos de menos de 10 años y los **activos deteriorados con créditos de menos de 5 años** (unos cuantos miles cada uno). Los pensionados quedan cubiertos por la línea de 2025, cuya vigencia era de un año: si no se renueva, el hueco se abre para ellos."""),
md("""## 3. Costo y efecto de cada programa

**Costo** = valor presente de lo que se cobraría sin programa menos valor presente de lo que se cobra con programa, en los mismos créditos. Se descuenta a 5.34 % real (tasa implícita de TFOVIS 14U) más la inflación del escenario. Se proyectan 30 años."""),
code("""t0 = time.time()
filas = []
for esc, pi in P.ESCENARIOS.items():
    for k, m in el.items():
        r, _ = P.evaluar(cartera, k, m, pi, E)
        filas.append({'programa': TODOS[k].nombre, 'clave': k, 'escenario': esc, **r})
costos = pd.DataFrame(filas)
costos.to_csv(PROCESSED / 'programas_costos.csv', index=False)
print(f'{len(costos)} evaluaciones en {time.time() - t0:.0f} s')
base = costos[costos['escenario'] == 'Inflación base (4%)'].set_index('programa')
base[['creditos', 'saldo_mdp', 'quita_inicial_mdp', 'costo_mdp', 'costo_pct_saldo', 'costo_por_credito']].round(1)"""),
code("""tabla_esc = costos.pivot(index='programa', columns='escenario', values='costo_pct_saldo')[list(P.ESCENARIOS)]
display(tabla_esc.round(1))
fig, ax = plt.subplots(figsize=(11, 4.8))
y = np.arange(len(tabla_esc)); h = 0.26
for i, (esc, color) in enumerate(zip(P.ESCENARIOS, [AQUA, AZUL, NARANJA])):
    ax.barh(y + (i - 1) * h, tabla_esc[esc], height=h, color=color, label=esc)
ax.set_yticks(y); ax.set_yticklabels(tabla_esc.index)
ax.set_title('Costo para la institución (% del saldo de los créditos que califican)')
ax.xaxis.set_major_formatter(pct); ax.grid(axis='y', visible=False); ax.grid(axis='x', visible=True)
ax.legend(loc='lower right')
guardar(fig, '07_costo_programas.png'); plt.show()"""),
md("""**Lectura.**
- **La reestructura de 2019 a 2024** es el programa oficial más caro (alrededor de una quinta parte del saldo): fija el pago en 30 % del sueldo y condona de entrada lo que ese pago no alcanza a cubrir.
- **La reestructura de 2026 cuesta poco** porque no baja el pago: lo fija en la obligación vigente o el pago actual, el mayor (sección 4).
- **El programa de pensionados de 2025 casi no cuesta**: el pensionado ya pagaba 30 % de su pensión. El programa no cambia lo que se cobra; cambia que el crédito deja de figurar como moroso y que el saldo final se condona de forma ordenada.
- **Con inflación alta, los programas que fijan pagos en pesos cuestan más**, porque la institución deja de recibir la actualización de la UMA."""),
md("## 4. Efecto en el acreditado"),
code("""cols = ['pago_medio_antes', 'pago_medio_despues', 'carga_mediana_antes_pct', 'carga_mediana_despues_pct',
        'deteriorados_en_5_anios_base_pct', 'deteriorados_en_5_anios_programa_pct',
        'con_saldo_al_vencer_base_pct', 'con_saldo_al_vencer_programa_pct']
base[cols].round(1)"""),
code("""# Detalle del programa 2026: ¿cuánto sube la carga del pago sobre el sueldo básico?
_, det26 = P.evaluar(cartera, 'deteriorados_2026', el['deteriorados_2026'], 0.04, E)
carga = det26['carga_despues'] * 100      # lo que paga el acreditado, sin aportaciones de la dependencia
dist = pd.Series({'Hasta 30 % del sueldo básico': (carga <= 30).mean(), 'Más de 30 % y hasta 40 %': ((carga > 30) & (carga <= 40)).mean(),
                  'Más de 40 % y hasta 50 %': ((carga > 40) & (carga <= 50)).mean(), 'Más de 50 %': (carga > 50).mean()}) * 100
print(f"Pago mensual medio: {det26['pago_antes'].mean():,.0f} antes y {det26['pago_despues'].mean():,.0f} después "
      f"({100 * (det26['pago_despues'].mean() / det26['pago_antes'].mean() - 1):.0f} % más)")
dist.round(1).to_frame('% de los créditos que califican')"""),
md("""**Lectura.**
- **La reestructura de 2026 sube el pago de quien entra.** Por definición, un crédito deteriorado paga menos que su obligación; el programa fija el pago en la obligación (o el pago actual, si es mayor). Según la simulación, el pago medio sube alrededor de un tercio y nueve de cada diez quedan pagando de su bolsillo más de 30 % de su sueldo básico (sin contar las aportaciones de la dependencia), por encima del descuento ordinario por nómina. Cinco años después, una parte vuelve a deteriorarse (por retiro o baja). **Es un hallazgo que conviene contrastar con el texto del acuerdo** (cómo se cobra la diferencia sobre el 30 % y qué pasa con el pago inicial).
- **El congelamiento** detiene el crecimiento del saldo pero no corrige que el pago sea menor que la obligación: la mayoría sigue deteriorada cinco años después.
- **El programa de pensionados** elimina el deterioro (la obligación pasa a ser 30 % de la pensión), aunque cerca de la mitad termina el plazo con saldo y requiere quita final.
- **Las alternativas ilustrativas** muestran el tipo de comparación que puede hacer el equipo: llevar a los pensionados al esquema de 2026 (pesos a 9 %) cuesta mucho más que el programa de 2025, porque congela el pago en pesos mientras la pensión sigue subiendo con la inflación; la conversión preventiva de activos reduce el deterioro futuro, a cambio de que más créditos lleguen al final del plazo con saldo."""),
md("## 5. Ciudad de México"),
code("""cdmx = df['es_cdmx'].to_numpy() == 1
filas = []
for k, m in el.items():
    if k in P.ALTERNATIVAS:
        continue
    mc = m & cdmx
    r, _ = P.evaluar(cartera, k, mc, 0.04, E)
    filas.append({'programa': TODOS[k].nombre, 'creditos_cdmx': r['creditos'], '% de vigentes de CDMX': 100 * mc.sum() / (v & cdmx).sum(),
                  'costo_mdp': r['costo_mdp'], 'costo_pct_saldo': r['costo_pct_saldo']})
prog_cdmx = pd.DataFrame(filas).set_index('programa')
prog_cdmx.to_csv(PROCESSED / 'programas_cdmx.csv')
sin_cdmx = (v & cdmx & (estado != 'Sano') & ~recientes).sum() * E
print(f'Créditos con problemas en CDMX sin programa reciente: {sin_cdmx:,.0f}')
prog_cdmx.round(1)"""),
md("""## 6. Qué aporta esto al Producto 3

1. **Hueco principal: la ilusión de pago sin atraso.** Cientos de miles de activos pagan puntual, deben más pesos de los que recibieron y no califican para nada hasta que acumulan seis mensualidades vencidas o diez años de crédito. Una intervención preventiva los atendería antes de que se deterioren.
2. **Anticipación.** Todos los programas son reactivos: exigen que el problema ya exista. Los modelos del notebook 06 identifican con un año de anticipación qué créditos llegarán a seis mensualidades vencidas; esa lista puede alimentar una intervención antes del deterioro.
3. **Pensionados.** La línea de 2025 los atiende a bajo costo; el hueco es su vigencia. Ampliarla o volverla permanente cuesta poco y evita que los créditos se acumulen como deteriorados.
4. **Carga del pago en 2026.** Si la reestructura fija el pago por encima de 30 % del sueldo básico, una parte de los beneficiarios no podrá sostenerlo. Conviene modelar un tope de pago y verificar la regla en el acuerdo.
5. **Costo frente a inflación.** Fijar pagos en pesos traslada el riesgo de inflación a la institución; el costo puede variar mucho entre escenarios. Cualquier propuesta debe reportarse con los tres.

**Limitaciones.** Los costos tienen ruido de simulación: con cinco semillas distintas el costo de cada programa varía entre 0.1 y 0.3 puntos porcentuales. Dependen además de la tasa de descuento elegida, de los supuestos de la microsimulación (sobre todo pensión y retiro) y de las reglas no publicadas del programa de 2026. No se modelan efectos de comportamiento (por ejemplo, que la gente deje de pagar para calificar), ni el pago inicial por grupo, ni las exclusiones por apoyos previos."""),
]
nb = nbf.v4.new_notebook(cells=celdas, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                                 "language_info": {"name": "python"}})
nbf.write(nb, Path(__file__).resolve().parents[1] / "notebooks" / "07_programas_oficiales.ipynb")
print("ok")
