"""Genera notebooks/08_informe_crisis_modelo.ipynb (fuente versionada del notebook).

Incidente crítico de Analítica de Negocios: el modelo de alerta temprana del notebook 06 opera con datos
deficientes (faltantes, atípicos y seis meses de atraso). Se simula la falla sobre el modelo guardado, se mide la
degradación, se prueban correcciones y se cuantifica la decisión ética (continuar, suspender o una vía intermedia).
"""
import nbformat as nbf
from pathlib import Path

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
celdas = [
md("""# 08. Informe de crisis: el modelo de alerta temprana con datos deficientes

**Proyecto:** Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs
**Entregable:** Incidente crítico de Analítica de Negocios – Informe de Crisis Integral

### El incidente
El modelo de alerta temprana lleva tres meses operando y empieza a dar resultados inconsistentes. Una auditoría encuentra que:

1. **30 % de los registros tiene faltantes** en variables críticas (ingreso mensual y antigüedad);
2. hay **valores atípicos extremos** (ingresos reportados de $0 y montos de crédito negativos);
3. los datos **llevan seis meses sin actualizarse**.

Un medio publica que el sistema "etiqueta injustamente a familias de bajos recursos" y los directivos piden un informe urgente: qué causó la falla, qué decisiones se tomaron, cuál es el impacto y cuál es el plan.

### Qué hace este notebook
Simula esas tres fallas **sobre el modelo real del proyecto** (XGBoost del notebook 06, guardado en `models/modelo_alerta_temprana.joblib`) y sobre su conjunto de prueba, que nunca se usó para entrenar:

| Sección | Pregunta | Entregable del incidente |
|---|---|---|
| 2–3 | ¿Cuánto se degrada el modelo y con qué falla? | Diagnóstico técnico: calidad, matriz de confusión, AUC-ROC, sensibilidad |
| 4 | ¿A quién afecta? | Análisis de impacto por grupo |
| 5 | ¿Cómo se habría detectado antes? | Monitoreo |
| 6 | ¿Qué corrección funciona? | Imputación, atípicos, actualización |
| 7 | ¿Continuar o suspender? | Justificación de la decisión ética |
| 8 | ¿Es viable corregirlo? | Plan de viabilidad: costos, riesgos, recomendación |
| 9 | Resumen para directivos | Informe ejecutivo |

**Cómo se simula el atraso.** No se "inventa" un desfase: se vuelve a correr la microsimulación del notebook 05 (mismas reglas y misma semilla) y se toma la foto de cada crédito **seis meses antes**, como la tendría un sistema que no se actualizó. La corrida reproduce exactamente la cartera del notebook 05 (se verifica abajo)."""),
md("## 1. Modelo, datos y línea base"),
code("""import sys, json, time, warnings
sys.path.append('..')
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import joblib
from sklearn.base import clone
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix, fbeta_score

from src import microsim as M
from src.utils import RAIZ, PROCESSED, aplicar_estilo, guardar, AZUL, NARANJA, AQUA, AMARILLO, MAGENTA, TINTA2, MUTED

aplicar_estilo()
pd.set_option('display.float_format', '{:,.3f}'.format)
SEMILLA = 801                       # la misma del notebook 06: misma partición de prueba
SEMILLAS_FALLA = [1, 2, 3, 4, 5]    # las fallas al azar se repiten cinco veces para medir su variación
pct = FuncFormatter(lambda v, _: f'{v:.0f}%')

cartera = pd.read_csv(RAIZ / 'data' / 'synthetic' / 'cartera_microsim.csv.gz')
df = cartera[cartera['en_riesgo_t0'] == 1].reset_index(drop=True)
art = joblib.load(RAIZ / 'models' / 'modelo_alerta_temprana.joblib')
pipe, UMBRAL, VARS = art['pipeline'], art['umbral'], art['variables']
X, y = df[VARS], df[M.OBJETIVO]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEMILLA)

# Cada crédito de la prueba representa a E créditos reales (factor de expansión del notebook 05) entre 0.25 (la prueba es la cuarta parte)
E = M._otorgados(M.valores()['tipos_incluidos'])['creditos'].sum() / len(cartera)
A_NACIONAL = E / 0.25

def metricas(p, d, yy=y_te):
    tn, fp, fn, tp = confusion_matrix(yy, d).ravel()
    return {'auc_roc': roc_auc_score(yy, p), 'auc_pr': average_precision_score(yy, p), 'recall': tp / (tp + fn),
            'precision': tp / (tp + fp) if tp + fp else np.nan, 'senalados_pct': 100 * d.mean(), 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}

def evaluar(Z, modelo=pipe, umbral=UMBRAL):
    p = modelo.predict_proba(Z)[:, 1]
    return metricas(p, p >= umbral), p

base, p_base = evaluar(X_te)
print(f"Modelo: {art['modelo']} | umbral {UMBRAL:.3f} | prueba: {len(X_te):,} créditos, {int(y_te.sum())} llegan a 6 mensualidades vencidas")
print(f"Línea base (datos limpios): AUC-ROC {base['auc_roc']:.3f} | AUC-PR {base['auc_pr']:.3f} | recall {100 * base['recall']:.1f}% | "
      f"precisión {100 * base['precision']:.1f}% | no detectados {base['fn']} | falsas alertas {base['fp']}")
print(f"Cada crédito de la prueba representa a unos {A_NACIONAL:,.0f} créditos en riesgo del país")"""),
md("""## 2. Simulación de las tres fallas

**Faltantes (30 %).** Se borran el ingreso de octubre de 2025 y la antigüedad del crédito en 30 % de los registros; con el ingreso se pierde también la razón obligación / ingreso. Se prueban dos formas: **al azar** y **concentrados** en quienes tienen ingresos bajos (hasta 2.6 UMA) o no están en activo, con el triple de probabilidad. La segunda es la más realista: los expedientes incompletos suelen ser los de quien tiene menos trato con la institución.

**Atípicos sin validar.** 3 % de los registros con ingreso de $0 (entre quienes sí cobran sueldo o pensión) y 2 % con el monto del crédito con signo negativo. Se simula un sistema sin reglas de validación: la razón obligación / ingreso se calcula dividiendo entre 1 cuando el ingreso es 0, y la razón saldo / monto queda negativa.

**Seis meses de atraso.** Las variables se toman de la foto de abril de 2025 (y su historial de un año antes), mientras el modelo se usa como si fueran de octubre de 2025."""),
code("""def con_faltantes(Z, rng, frac=0.30, sesgo=True):
    Z = Z.copy(); n = len(Z)
    w = np.where((Z['rango_salarial'] == '2.6 o menos') | (Z['situacion_t0'] != 'Activo'), 3.0, 1.0) if sesgo else np.ones(n)
    for cols in (['ingreso_t0', 'obligacion_sobre_ingreso_t0'], ['antiguedad_anios_t0']):
        idx = rng.choice(n, int(frac * n), replace=False, p=w / w.sum())
        for c in cols:
            Z.iloc[idx, Z.columns.get_loc(c)] = np.nan
    return Z

def con_atipicos(Z, rng, frac_cero=0.03, frac_neg=0.02):
    Z = Z.copy(); n = len(Z)
    cobran = np.flatnonzero((Z['situacion_t0'] != 'Fuera del servicio').to_numpy())
    i0 = rng.choice(cobran, int(frac_cero * n), replace=False)
    Z.iloc[i0, Z.columns.get_loc('ingreso_t0')] = 0.0
    Z.iloc[i0, Z.columns.get_loc('obligacion_sobre_ingreso_t0')] = Z['obligacion_t0'].to_numpy()[i0] / 1.0   # sistema sin validación
    ineg = rng.choice(n, int(frac_neg * n), replace=False)
    for c in ('monto_original', 'saldo_sobre_monto_t0'):
        Z.iloc[ineg, Z.columns.get_loc(c)] = -Z.iloc[ineg, Z.columns.get_loc(c)]
    return Z

# Atraso: se repite la microsimulación guardando fotos de cada mes que hace falta
t0 = time.time()
RETRASOS = [0, 3, 6, 9, 12]
pob, S = M.poblacion(), M.serie()
c = M.Cartera(pob)
meses = tuple(sorted({M.K_T0 - r for r in RETRASOS} | {M.K_T0 - 12 - r for r in RETRASOS} | {M.K_CORTE}))
fotos, _ = c.correr(0, M.K_CORTE, S, np.random.default_rng(M.valores()['semilla'] + 1), fotos=meses)
tablas = {r: M.tabla(pob, {M.K_T0 - 12: fotos[M.K_T0 - 12 - r], M.K_T0: fotos[M.K_T0 - r], M.K_CORTE: fotos[M.K_CORTE]}, S).set_index('id_credito')
          for r in RETRASOS}
igual = np.allclose(tablas[0].loc[cartera['id_credito'], 'saldo_t0'].to_numpy(), cartera['saldo_t0'].to_numpy())
print(f'Microsimulación repetida en {time.time() - t0:.0f} s | reproduce la cartera del notebook 05: {igual}')
assert igual

ids_tr, ids_te = df.loc[X_tr.index, 'id_credito'], df.loc[X_te.index, 'id_credito']
def con_retraso(r, ids=ids_te, idx=X_te.index):
    Z = tablas[r].loc[ids, VARS].copy(); Z.index = idx
    return Z

nuevos = (df.loc[X_te.index, 'k_origen'] > M.K_T0 - 6).sum()
print(f'Créditos de la prueba que todavía no existían hace 6 meses (el sistema atrasado no los conoce): {nuevos}')

def escenarios(seed):
    rng = np.random.default_rng(seed)
    return {'Datos limpios (línea base)': X_te,
            'Faltantes 30 % al azar': con_faltantes(X_te, rng, sesgo=False),
            'Faltantes 30 % concentrados en ingresos bajos y no activos': con_faltantes(X_te, rng),
            'Atípicos sin validar': con_atipicos(X_te, rng),
            'Datos con 6 meses de atraso': con_retraso(6),
            'Las tres fallas juntas': con_atipicos(con_faltantes(con_retraso(6), rng), rng)}"""),
md("## 3. Diagnóstico técnico\n\n### 3.1 Calidad de los datos en operación"),
code("""Zc = escenarios(SEMILLAS_FALLA[0])['Las tres fallas juntas']
calidad = pd.DataFrame({
    'faltantes_pct': 100 * Zc[['ingreso_t0', 'antiguedad_anios_t0', 'obligacion_sobre_ingreso_t0']].isna().mean(),
}).round(1)
extra = pd.Series({'Ingreso de $0 con sueldo o pensión': int(((Zc['ingreso_t0'] == 0) & (Zc['situacion_t0'] != 'Fuera del servicio')).sum()),
                   'Monto del crédito negativo': int((Zc['monto_original'] < 0).sum()),
                   'Razón obligación / ingreso imposible (> 5)': int((Zc['obligacion_sobre_ingreso_t0'] > 5).sum()),
                   'Meses de atraso de los datos': 6,
                   'Créditos que el sistema todavía no tenía': int(nuevos)}, name='registros')
print('Faltantes por variable (%):'); print(calidad.to_string()); print(); print(extra.to_string())"""),
md("### 3.2 Desempeño del modelo en cada escenario (promedio de 5 repeticiones)"),
code("""filas = []
for s in SEMILLAS_FALLA:
    for nombre, Z in escenarios(s).items():
        m, _ = evaluar(Z)
        filas.append({'escenario': nombre, 'semilla': s, **m})
res = pd.DataFrame(filas)
orden = list(escenarios(1))
tabla_esc = res.groupby('escenario', sort=False).agg(
    auc_roc=('auc_roc', 'mean'), auc_pr=('auc_pr', 'mean'), recall_pct=('recall', lambda v: 100 * v.mean()),
    recall_de=('recall', lambda v: 100 * v.std()), precision_pct=('precision', lambda v: 100 * v.mean()),
    no_detectados=('fn', 'mean'), falsas_alertas=('fp', 'mean'), senalados_pct=('senalados_pct', 'mean')).loc[orden]
tabla_esc['no_detectados_pais'] = tabla_esc['no_detectados'] * A_NACIONAL
tabla_esc['falsas_alertas_pais'] = tabla_esc['falsas_alertas'] * A_NACIONAL
tabla_esc.to_csv(PROCESSED / 'crisis_escenarios.csv')
tabla_esc.round(3)"""),
code("""fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
for ax, nombre, Z in [(axes[0], 'Datos limpios (línea base)', X_te), (axes[1], 'Las tres fallas juntas', Zc)]:
    m, _ = evaluar(Z)
    mat = np.array([[m['tn'], m['fp']], [m['fn'], m['tp']]])
    ax.imshow(mat, cmap='Blues', vmin=0, vmax=mat[1].sum() * 1.4)
    for (i, j), v in np.ndenumerate(mat):
        ax.text(j, i, f'{v:,}', ha='center', va='center', fontsize=13, color=TINTA2 if v < mat.max() * 0.6 else 'white')
    ax.set_xticks([0, 1], ['Sin alerta', 'Con alerta']); ax.set_yticks([0, 1], ['No llega a 6', 'Llega a 6'])
    ax.set_title(f"{nombre}\\nrecall {100 * m['recall']:.0f}% · precisión {100 * m['precision']:.0f}%", fontsize=11); ax.grid(False)
fig.suptitle('Matriz de confusión en la prueba (umbral del notebook 06)', fontweight='bold', x=0.02, ha='left')
plt.tight_layout(); guardar(fig, '08_matrices_confusion.png'); plt.show()"""),
md("""### 3.3 Sensibilidad: ¿qué tanto pesa cada falla?

Se varía una falla a la vez: la proporción de faltantes (concentrados) y los meses de atraso de los datos."""),
code("""sens = []
for frac in [0, 0.1, 0.3, 0.5, 0.7]:
    for s in SEMILLAS_FALLA:
        m, _ = evaluar(con_faltantes(X_te, np.random.default_rng(s), frac=frac))
        sens.append({'falla': 'faltantes', 'nivel': 100 * frac, 'semilla': s, 'recall_pct': 100 * m['recall'], 'auc_pr': m['auc_pr']})
for r in RETRASOS:
    m, _ = evaluar(con_retraso(r))
    sens.append({'falla': 'atraso', 'nivel': r, 'semilla': 0, 'recall_pct': 100 * m['recall'], 'auc_pr': m['auc_pr']})
sens = pd.DataFrame(sens).groupby(['falla', 'nivel'], as_index=False)[['recall_pct', 'auc_pr']].mean()
sens.to_csv(PROCESSED / 'crisis_sensibilidad.csv', index=False)

fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
for ax, falla, xl in [(axes[0], 'faltantes', '% de registros con faltantes'), (axes[1], 'atraso', 'meses de atraso de los datos')]:
    d = sens[sens['falla'] == falla]
    ax.plot(d['nivel'], d['recall_pct'], marker='o', color=NARANJA)
    for xv, yv in zip(d['nivel'], d['recall_pct']):
        ax.annotate(f'{yv:.0f}%', (xv, yv), xytext=(0, 7), textcoords='offset points', ha='center', fontsize=9, color=TINTA2)
    ax.set_xlabel(xl); ax.yaxis.set_major_formatter(pct); ax.set_ylim(0, 100)
axes[0].set_ylabel('recall (casos detectados)')
axes[0].set_title('Faltantes en ingreso y antigüedad'); axes[1].set_title('Datos sin actualizar')
plt.tight_layout(); guardar(fig, '08_sensibilidad.png'); plt.show()
sens.round(3)"""),
md("""**Lectura del diagnóstico** (las cifras están en las tablas de arriba):

1. **Los faltantes y los atípicos casi no mueven al modelo.** El modelo se apoya sobre todo en el historial de pago (mensualidades vencidas, pago / obligación), que no está dañado, y ya imputaba faltantes con la mediana. Los atípicos sin validar cambian pocas decisiones porque el ingreso pesa poco (5 % en SHAP, notebook 06).
2. **El atraso de los datos es la causa de la falla.** Con seis meses de atraso el modelo deja de ver lo que pasó en ese tiempo: bajas del servicio, pensiones nuevas, mensualidades que se empezaron a acumular. El recall cae con cada mes de atraso. El AUC-ROC baja poco, por eso un tablero que solo mire el AUC no daría la alarma: lo que se pierde es la capacidad de encontrar los casos raros (AUC-PR y recall).
3. **La falla es de omisión, no de etiquetado.** Con datos atrasados el modelo señala a menos personas: suben los casos no detectados (familias que se van a deteriorar sin recibir oferta de apoyo) más que las falsas alertas."""),
md("## 4. ¿A quién afecta la falla?"),
code("""te = df.loc[X_te.index].copy()
te['alerta_base'] = p_base >= UMBRAL
m_c, p_c = evaluar(Zc)
te['alerta_falla'] = p_c >= UMBRAL
te['ingreso'] = np.where(te['rango_salarial'] == '2.6 o menos', 'Hasta 2.6 UMA', 'Más de 2.6 UMA')
te['edad'] = np.where(te['edad_t0'] >= 60, '60 años o más', 'Menos de 60')

def por_grupo(col):
    def f(g):
        pos, neg = g[g[M.OBJETIVO] == 1], g[g[M.OBJETIVO] == 0]
        return pd.Series({'creditos': len(g), 'casos': len(pos),
                          'recall_base_pct': 100 * pos['alerta_base'].mean() if len(pos) else np.nan,
                          'recall_falla_pct': 100 * pos['alerta_falla'].mean() if len(pos) else np.nan,
                          'falsas_alertas_base_pct': 100 * neg['alerta_base'].mean(),
                          'falsas_alertas_falla_pct': 100 * neg['alerta_falla'].mean()})
    t = te.groupby(col).apply(f, include_groups=False)
    t.index = [f'{col}: {i}' for i in t.index]
    return t

grupos = pd.concat([por_grupo(c) for c in ['situacion_t0', 'ingreso', 'edad', 'sexo']])
grupos.to_csv(PROCESSED / 'crisis_grupos.csv')
grupos.round(1)"""),
md("""**Lectura.** La falla no pega igual a todos:

- **Quien salió del servicio o se pensionó en los últimos seis meses es invisible** para un sistema atrasado: sus datos todavía dicen "activo con descuento por nómina". Son justo los casos que el modelo detectaba mejor con datos al día, porque al perder el descuento el adeudo crece rápido.
- **Las familias de ingresos bajos (hasta 2.6 UMA) quedan peor en las dos direcciones:** se detectan menos casos reales y aparecen falsas alertas que con datos limpios no existían, porque sus registros concentran los faltantes y los atípicos. Con pocos casos en la prueba, las cifras de este grupo son inestables, pero la dirección coincide con la queja pública del incidente.
- El sexo no interviene en las reglas de la simulación; sus diferencias son el nivel de ruido de referencia."""),
md("""## 5. Monitoreo: ¿cómo se habría detectado antes?

Tres indicadores bastan y se calculan sin conocer el resultado real (que llega un año después):

- **Frescura de los datos:** días desde la última actualización de cada fuente. Umbral sugerido: 45 días.
- **Faltantes por variable crítica:** porcentaje de registros sin ingreso o antigüedad. Umbral: 5 %.
- **Estabilidad de la población (PSI)** del puntaje del modelo frente a la distribución con la que se validó. Regla habitual: menor a 0.10 estable, de 0.10 a 0.25 vigilar, mayor a 0.25 revisar.
- **Proporción de alertas:** si cae o sube mucho sin una razón conocida, algo cambió en los datos."""),
code("""def psi(p_ref, p_nuevo, bins=10):
    cortes = np.unique(np.quantile(p_ref, np.linspace(0, 1, bins + 1)))
    a = np.histogram(p_ref, cortes)[0] / len(p_ref); b = np.histogram(np.clip(p_nuevo, cortes[0], cortes[-1]), cortes)[0] / len(p_nuevo)
    a, b = np.clip(a, 1e-4, None), np.clip(b, 1e-4, None)
    return float(np.sum((b - a) * np.log(b / a)))

monitoreo = []
for nombre, Z in escenarios(SEMILLAS_FALLA[0]).items():
    m, p = evaluar(Z)
    monitoreo.append({'escenario': nombre, 'dias_sin_actualizar': 180 if 'atraso' in nombre or 'tres' in nombre else 0,
                      'faltantes_ingreso_pct': 100 * Z['ingreso_t0'].isna().mean(), 'psi_puntaje': psi(p_base, p),
                      'alertas_pct': m['senalados_pct']})
monitoreo = pd.DataFrame(monitoreo).set_index('escenario')
monitoreo['semaforo_sin_frescura'] = np.select([(monitoreo['psi_puntaje'] > 0.25) | (monitoreo['faltantes_ingreso_pct'] > 5),
                                               monitoreo['psi_puntaje'] > 0.10], ['Revisar', 'Vigilar'], 'Estable')
monitoreo['semaforo_con_frescura'] = np.where(monitoreo['dias_sin_actualizar'] > 45, 'Revisar', monitoreo['semaforo_sin_frescura'])
monitoreo.to_csv(PROCESSED / 'crisis_monitoreo.csv')
monitoreo.round(3)"""),
md("""**Lectura.** Los faltantes se detectan de inmediato con el conteo por variable. **El atraso no se ve ni en los faltantes ni en el PSI** (los datos están completos y la distribución del puntaje casi no cambia, solo están viejos): un semáforo sin frescura lo marca como "Estable". Con la **frescura de los datos** el semáforo sí lo detecta: es el indicador más importante de esta crisis. La caída en la proporción de alertas también da una pista temprana."""),
md("""## 6. Corrección

Se comparan estrategias sobre el escenario con las tres fallas (promedio de 5 repeticiones):

1. **Validación e imputación.** Reglas que rechazan lo imposible: ingreso de $0 en quien cobra sueldo o pensión, montos negativos (se corrige el signo, que es un error de captura), razones fuera de rango. La antigüedad faltante se reconstruye del año de origen (dato que sí está). El ingreso faltante se imputa con el ingreso al origen por la mediana de crecimiento de su grupo (situación laboral y año de origen) en el entrenamiento.
2. **Reentrenar con el atraso:** un modelo entrenado con datos de seis meses antes, con su propio umbral F2 en validación cruzada.
3. **"Envejecer" los datos:** proyectar seis meses el adeudo con la diferencia entre pago y obligación (la regla mecánica del notebook 06).
4. **Transición:** alerta si la señala el modelo reentrenado **o** la regla mecánica, con revisión humana de cada alerta.
5. **Datos actualizados:** el sistema vuelve a cargar la información de octubre de 2025; siguen los faltantes y atípicos, pero con validación e imputación."""),
code("""tr = df.loc[X_tr.index]
OFF_ANTIG = float((tr['antiguedad_anios_t0'] - (2025.75 - tr['anio_origen'])).median())
CREC_ING = (tr['ingreso_t0'] / tr['ingreso_origen']).groupby([tr['situacion_t0'], tr['anio_origen']]).median()

def validar_e_imputar(Z):
    Z = Z.copy()
    fuera = Z['situacion_t0'] == 'Fuera del servicio'
    mal_ing = ((Z['ingreso_t0'] <= 0) & ~fuera) | Z['ingreso_t0'].isna()
    neg = Z['monto_original'] < 0
    Z.loc[neg, 'monto_original'] = -Z.loc[neg, 'monto_original']
    Z['saldo_sobre_monto_t0'] = Z['saldo_t0'] / Z['monto_original']
    r = np.array([CREC_ING.get((s, a), np.nan) for s, a in zip(Z['situacion_t0'], Z['anio_origen'])])
    Z.loc[mal_ing, 'ingreso_t0'] = (Z['ingreso_origen'] * r)[mal_ing]
    Z['obligacion_sobre_ingreso_t0'] = np.where(Z['ingreso_t0'] > 0, Z['obligacion_t0'] / Z['ingreso_t0'], np.nan)
    sin_ant = Z['antiguedad_anios_t0'].isna()
    Z.loc[sin_ant, 'antiguedad_anios_t0'] = (2025.75 - Z['anio_origen'] + OFF_ANTIG)[sin_ant]
    return Z

def regla(Z):
    return Z['meses_vencidos_t0'] + 12 * np.clip(1 - Z['pago_sobre_obligacion_t0'].fillna(0), 0, None)

def envejecer(Z, meses=6):
    Z = Z.copy(); falta = np.clip(1 - Z['pago_sobre_obligacion_t0'].fillna(0), 0, None)
    Z['meses_vencidos_t0'] += meses * falta; Z['cambio_meses_vencidos_12m'] += meses * falta
    return Z

# Modelo reentrenado con datos de seis meses antes; umbral F2 en validación cruzada (como el notebook 06)
X6_tr = con_retraso(6, ids_tr, X_tr.index)
pipe6 = clone(pipe).fit(X6_tr, y_tr)
oof = cross_val_predict(clone(pipe), X6_tr, y_tr, cv=StratifiedKFold(5, shuffle=True, random_state=SEMILLA), method='predict_proba')[:, 1]
cand = np.quantile(oof, np.linspace(0.80, 0.995, 200))
UMBRAL6 = float(cand[int(np.argmax([fbeta_score(y_tr, oof >= u, beta=2) for u in cand]))])

filas = []
for s in SEMILLAS_FALLA:
    rng = np.random.default_rng(s)
    Zs = con_atipicos(con_faltantes(con_retraso(6), rng), rng)
    Zv = validar_e_imputar(Zs)
    p6 = pipe6.predict_proba(Zv)[:, 1]
    pe = pipe.predict_proba(envejecer(Zv))[:, 1]
    rng2 = np.random.default_rng(s)
    Za = validar_e_imputar(con_atipicos(con_faltantes(X_te, rng2), rng2))
    pa = pipe.predict_proba(Za)[:, 1]
    estrategias = {
        'Sin corrección': evaluar(Zs)[0],
        '1. Validación e imputación': evaluar(Zv)[0],
        '2. Reentrenar con el atraso': metricas(p6, p6 >= UMBRAL6),
        '3. Envejecer los datos (descartada)': metricas(pe, pe >= UMBRAL),
        '4. Transición: modelo reentrenado o regla mecánica': metricas(p6, (p6 >= UMBRAL6) | (regla(Zv).to_numpy() >= 6)),
        '5. Datos actualizados + validación e imputación': metricas(pa, pa >= UMBRAL),
    }
    filas += [{'estrategia': k, 'semilla': s, **v} for k, v in estrategias.items()]
corr = pd.DataFrame(filas).groupby('estrategia', sort=False).agg(
    recall_pct=('recall', lambda v: 100 * v.mean()), precision_pct=('precision', lambda v: 100 * v.mean()),
    auc_pr=('auc_pr', 'mean'), no_detectados=('fn', 'mean'), falsas_alertas=('fp', 'mean'), alertas_pct=('senalados_pct', 'mean'))
corr['no_detectados_pais'] = corr['no_detectados'] * A_NACIONAL
corr['falsas_alertas_pais'] = corr['falsas_alertas'] * A_NACIONAL
corr.to_csv(PROCESSED / 'crisis_correcciones.csv')
print(f'Umbral del modelo reentrenado: {UMBRAL6:.3f}')
corr.round(3)"""),
md("""**Lectura.**

- **La validación y la imputación son necesarias pero no resuelven la crisis:** corrigen lo que está mal capturado, pero no pueden inventar lo que pasó en seis meses.
- **Reentrenar con el atraso** recupera algo, porque el modelo aprende a predecir con datos viejos; sigue lejos de la línea base.
- **"Envejecer" los datos se descarta:** sube el recall a costa de multiplicar las falsas alertas. Eso es justo "etiquetar injustamente" a familias que no se van a deteriorar.
- **La transición** (modelo reentrenado o regla, con revisión humana) es la que más casos detecta mientras llegan los datos nuevos, a cambio de más alertas por revisar. Es aceptable **solo si la alerta se usa para ofrecer apoyo y una persona la revisa**.
- **Actualizar los datos es la única corrección completa:** con información al día, validación e imputación, el modelo vuelve prácticamente a la línea base."""),
md("""## 7. Decisión ética: ¿continuar o suspender?

El incidente plantea dos opciones:
- **Opción A:** seguir emitiendo recomendaciones con los datos actuales.
- **Opción B:** suspender todas las recomendaciones hasta corregir los datos.

La alerta temprana sirve para **ofrecer** apoyo antes del deterioro (notebook 06). Los dos errores no pesan igual: una **falsa alerta** cuesta una revisión y una llamada; un **caso no detectado** es una familia que se deteriora sin que nadie le ofrezca nada. Suspender no protege a nadie: todos los casos se vuelven no detectados."""),
code("""casos = int(y_te.sum())
a = corr.loc['Sin corrección']; c2 = corr.loc['2. Reentrenar con el atraso']
t = corr.loc['4. Transición: modelo reentrenado o regla mecánica']; d = corr.loc['5. Datos actualizados + validación e imputación']
revisar = lambda fila: fila['alertas_pct'] / 100 * len(X_te) * A_NACIONAL
decision = pd.DataFrame({
    'A. Continuar sin cambios': {'casos_detectados_pct': a['recall_pct'], 'no_detectados_pais': a['no_detectados_pais'],
                                 'falsas_alertas_pais': a['falsas_alertas_pais'], 'alertas_a_revisar_pais': 0.0},
    'B. Suspender todo': {'casos_detectados_pct': 0.0, 'no_detectados_pais': casos * A_NACIONAL,
                          'falsas_alertas_pais': 0.0, 'alertas_a_revisar_pais': 0.0},
    'C. Continuar con salvaguardas (modelo ajustado al atraso)': {'casos_detectados_pct': c2['recall_pct'], 'no_detectados_pais': c2['no_detectados_pais'],
                                                                  'falsas_alertas_pais': c2['falsas_alertas_pais'], 'alertas_a_revisar_pais': revisar(c2)},
    'C+. Lo mismo más la regla mecánica (si alcanza la revisión)': {'casos_detectados_pct': t['recall_pct'], 'no_detectados_pais': t['no_detectados_pais'],
                                                                    'falsas_alertas_pais': t['falsas_alertas_pais'], 'alertas_a_revisar_pais': revisar(t)},
    'Meta: datos actualizados': {'casos_detectados_pct': d['recall_pct'], 'no_detectados_pais': d['no_detectados_pais'],
                                 'falsas_alertas_pais': d['falsas_alertas_pais'], 'alertas_a_revisar_pais': 0.0},
}).T
decision.to_csv(PROCESSED / 'crisis_decision.csv')
decision.round(0)"""),
md("""**Decisión recomendada: opción C, continuar con salvaguardas, mientras se actualizan los datos.** Ni A ni B tal como están planteadas (las cifras son estimaciones nacionales a partir de la prueba):

- **A es injustificable:** deja sin detectar a más de la mitad de los casos y lo hace sin avisar, con más daño en pensionados, bajas recientes e ingresos bajos.
- **B maximiza el daño:** ninguna familia en riesgo recibe oferta de apoyo durante la corrección, y la institución pierde la herramienta justo cuando más se necesita.
- **C** mantiene la detección con un **modelo reentrenado para datos atrasados**: detecta más casos que A con un número de falsas alertas parecido al de la línea base. **C+** le suma la regla mecánica: detecta todavía más, pero multiplica las falsas alertas (unas diez por cada familia adicional detectada), así que solo conviene si el equipo de revisión alcanza. En ambos casos con cuatro salvaguardas:
  1. **Revisión humana de toda alerta** antes de contactar a la persona.
  2. **La alerta nunca se usa para negar** una reestructura ni para cambiar condiciones: solo para ofrecer.
  3. **Los registros que no pasan la validación** (faltantes o atípicos) no reciben decisión automática: van a una cola de revisión con prioridad para ingresos bajos y pensionados.
  4. **Fecha límite:** cuando los datos se actualicen, se vuelve al modelo original y se suspende la transición.

**Transparencia.**
- **A las personas acreditadas:** una alerta es una invitación a revisar su crédito, no una calificación. Pueden pedir la corrección de sus datos (derechos ARCO, LFPDPPP).
- **A los medios:** qué falló (datos sin actualizar, no el modelo), qué se hizo y la garantía de que ninguna alerta se usa en contra de nadie.
- **A los directivos:** este informe, con las cifras y el plan."""),
md("""## 8. Plan de viabilidad

### 8.1 Costos de corrección, mantenimiento y seguridad
Estimación en horas-persona. El costo por hora es un **supuesto** del equipo y se puede cambiar en la celda."""),
code("""COSTO_HORA = 350          # pesos por hora de analista (supuesto)
MIN_POR_REVISION = 15     # minutos por alerta revisada (supuesto)
tareas = pd.DataFrame([
    ('Corrección', 'Reglas de validación en la carga de datos', 16),
    ('Corrección', 'Imputación documentada y pruebas', 12),
    ('Corrección', 'Modelo de transición (reentrenar con atraso, umbral, pruebas)', 16),
    ('Corrección', 'Actualización de datos con FOVISSSTE (proceso mensual de carga)', 40),
    ('Mantenimiento', 'Tablero de monitoreo: frescura, faltantes, PSI, alertas', 24),
    ('Mantenimiento', 'Reentrenamiento y validación trimestral (por trimestre)', 12),
    ('Seguridad', 'Control de acceso, bitácora de cambios del modelo y de los datos', 16),
    ('Seguridad', 'Procedimiento de corrección de datos a petición de la persona (ARCO)', 8),
], columns=['rubro', 'tarea', 'horas'])
tareas['costo_pesos'] = tareas['horas'] * COSTO_HORA
# Supuesto: la lista completa se revisa a lo largo de un año; al mes llega una doceava parte de las alertas
alertas_mes = decision.loc['C. Continuar con salvaguardas (modelo ajustado al atraso)', 'alertas_a_revisar_pais'] / 12
revision = pd.DataFrame([('Operación', 'Revisión humana de alertas durante la transición (por mes)', alertas_mes * MIN_POR_REVISION / 60)],
                        columns=['rubro', 'tarea', 'horas'])
revision['costo_pesos'] = revision['horas'] * COSTO_HORA
costos = pd.concat([tareas, revision], ignore_index=True)
costos.to_csv(PROCESSED / 'crisis_costos.csv', index=False)
print(f"Corrección, mantenimiento y seguridad (una vez): {tareas['horas'].sum():,.0f} horas, ${tareas['costo_pesos'].sum():,.0f}")
print(f"Revisión humana de la opción C: unas {alertas_mes:,.0f} alertas nuevas al mes, {revision['horas'].iloc[0]:,.0f} horas al mes, ${revision['costo_pesos'].iloc[0]:,.0f} al mes")
costos.round(0)"""),
md("""### 8.2 Riesgos residuales y contingencia

| Riesgo | Probabilidad | Impacto | Contingencia |
|---|---|---|---|
| FOVISSSTE no entrega datos actualizados a tiempo | Media | Alto | Mantener la transición con revisión humana; escalar a directivos; acotar el uso de la herramienta |
| La cola de revisión rebasa la capacidad del equipo | Media | Medio | Priorizar por probabilidad y por grupo vulnerable; contactar primero a pensionados y bajas |
| Una alerta se usa para negar un apoyo | Baja | Muy alto | Regla escrita de uso, bitácora de decisiones, auditoría mensual |
| Nueva volatilidad económica (inflación alta) cambia el comportamiento | Media | Medio | Monitoreo de PSI y de la tasa real de deterioro; reentrenar cuando el PSI pase de 0.25 |
| Filtración de datos personales durante la corrección | Baja | Muy alto | Trabajar con datos seudonimizados; acceso por rol (incidente de Ciberseguridad) |

### 8.3 Recomendación final
**Continuar, con un rediseño parcial; no rediseñar desde cero.** El modelo no es el problema: con datos al día funciona como se validó. Lo que falló es el proceso que alimenta los datos. El rediseño consiste en agregar validación, monitoreo de frescura y una regla de uso, no en cambiar de modelo."""),
md("## 9. Informe ejecutivo para directivos"),
code("""b, f = base, tabla_esc.loc['Las tres fallas juntas']
g = grupos
def gr(fila, col):
    return g.loc[fila, col] if fila in g.index else float('nan')
resumen = {
    'que_paso': (f"El modelo de alerta temprana dejó de detectar a más de la mitad de las familias que van a llegar a 6 mensualidades vencidas: "
                 f"su recall bajó de {100 * b['recall']:.0f}% a {f['recall_pct']:.0f}%. La causa principal no son los faltantes ni los atípicos, "
                 f"sino que los datos llevaban seis meses sin actualizarse: el sistema no veía bajas del servicio, pensiones nuevas ni adeudos recientes."),
    'a_quien_afecta': (f"Más a quien cambió de situación: en la prueba, los casos detectados entre pensionados bajaron de "
                       f"{gr('situacion_t0: Pensionado', 'recall_base_pct'):.0f}% a {gr('situacion_t0: Pensionado', 'recall_falla_pct'):.0f}% y entre quienes "
                       f"salieron del servicio, de {gr('situacion_t0: Fuera del servicio', 'recall_base_pct'):.0f}% a {gr('situacion_t0: Fuera del servicio', 'recall_falla_pct'):.0f}%. "
                       f"Las familias de ingresos bajos también reciben falsas alertas que con datos al día no existían."),
    'que_se_hace': ('Opción C: seguir emitiendo alertas solo para ofrecer apoyo, con un modelo ajustado al atraso (y la regla mecánica si alcanza la revisión), revisión humana de '
                    'cada alerta, sin decisiones automáticas sobre registros incompletos, y actualización urgente de los datos. Al tener datos al día se '
                    'regresa al modelo original.'),
    'impacto': (f"Con la opción C se detecta {c2['recall_pct']:.0f}% de los casos (C+: {t['recall_pct']:.0f}%), frente a "
                f"{f['recall_pct']:.0f}% sin hacer nada y 0% si se suspende. Con datos actualizados se vuelve a "
                f"{d['recall_pct']:.0f}% (línea base: {100 * b['recall']:.0f}%)."),
    'costo_y_quien_paga': (f"Unos ${tareas['costo_pesos'].sum():,.0f} de corrección, mantenimiento y seguridad, más ${revision['costo_pesos'].iloc[0]:,.0f} al mes "
                           'de revisión humana mientras dura la transición (supuesto de costo por hora). Lo asume la institución que opera la herramienta: '
                           'es un costo del proceso de datos, no de las personas acreditadas.'),
}
with open(PROCESSED / 'crisis_resumen.json', 'w', encoding='utf-8') as fh:
    json.dump({'linea_base': {k: float(v) for k, v in base.items()}, 'tres_fallas': f.round(4).to_dict(), 'resumen': resumen},
              fh, ensure_ascii=False, indent=1, default=float)
for k, v in resumen.items():
    print(f"{k.replace('_', ' ').upper()}: {v}\\n")"""),
md("""### 9.1 Versión visual (dashboard simplificado)

El PP pide el informe ejecutivo como una versión resumida y visual. La figura responde en una página las cuatro preguntas: qué pasó, qué se está haciendo, qué impacto tendrá en los deudores y cuánto costará."""),
code("""fig = plt.figure(figsize=(16, 9))
gs = fig.add_gridspec(2, 2, hspace=0.55, wspace=0.28, top=0.84, bottom=0.07, left=0.06, right=0.97)
fig.text(0.06, 0.95, 'Informe de crisis · modelo de alerta temprana', fontsize=22, fontweight='bold', color=TINTA2)
fig.text(0.06, 0.905, f"Con datos de hace seis meses el modelo detecta {f['recall_pct']:.0f}% de las familias que se van a deteriorar, en lugar de {100 * b['recall']:.0f}%. "
                      'La causa es el atraso de los datos, no el modelo.', fontsize=13, color=TINTA2)

# 1. ¿Qué pasó?
ax = fig.add_subplot(gs[0, 0])
d = sens[sens['falla'] == 'atraso']
ax.plot(d['nivel'], d['recall_pct'], marker='o', color=NARANJA, lw=2.5, label='Datos sin actualizar')
dfal = sens[sens['falla'] == 'faltantes'].set_index('nivel')['recall_pct']
for xv, yv in zip(d['nivel'], d['recall_pct']):
    ax.annotate(f'{yv:.0f}%', (xv, yv), xytext=(0, 8), textcoords='offset points', ha='center', fontsize=10, color=TINTA2)
ax.set_xticks(RETRASOS, [f'{r} m' for r in RETRASOS]); ax.set_ylim(0, 100); ax.yaxis.set_major_formatter(pct)
ax.set_title('¿Qué pasó? Cada mes sin actualizar, el modelo detecta menos', fontsize=13)
ax.set_xlabel('meses de atraso de los datos'); ax.set_ylabel('familias detectadas')
ax.text(0.02, 0.06, f"En cambio, con 70 % de faltantes en ingreso y antigüedad detecta {dfal.loc[70]:.0f}%\\ny los atípicos casi no mueven el resultado.",
        transform=ax.transAxes, fontsize=10, color=AZUL)

# 2. ¿A quién afecta?
ax = fig.add_subplot(gs[0, 1])
filas_g = [('situacion_t0: Fuera del servicio', 'Salieron del servicio'), ('situacion_t0: Pensionado', 'Pensionados'),
           ('ingreso: Hasta 2.6 UMA', 'Ingresos de hasta 2.6 UMA'), ('situacion_t0: Activo', 'Trabajadores en activo')]
yy = np.arange(len(filas_g))
ax.barh(yy - 0.2, [grupos.loc[k, 'recall_base_pct'] for k, _ in filas_g], height=0.38, color=AQUA, label='Datos al día')
ax.barh(yy + 0.2, [grupos.loc[k, 'recall_falla_pct'] for k, _ in filas_g], height=0.38, color=NARANJA, label='Con las fallas')
for i, (k, _) in enumerate(filas_g):
    ax.text(grupos.loc[k, 'recall_base_pct'] + 1, i - 0.2, f"{grupos.loc[k, 'recall_base_pct']:.0f}%", va='center', fontsize=9, color=TINTA2)
    ax.text(grupos.loc[k, 'recall_falla_pct'] + 1, i + 0.2, f"{grupos.loc[k, 'recall_falla_pct']:.0f}%", va='center', fontsize=9, color=TINTA2)
ax.set_yticks(yy, [n for _, n in filas_g]); ax.invert_yaxis(); ax.set_xlim(0, 112); ax.set_xticks([0, 25, 50, 75, 100]); ax.xaxis.set_major_formatter(pct)
ax.set_title('¿A quién afecta? A quien cambió de situación y a ingresos bajos', fontsize=13); ax.set_xlabel('familias detectadas')
ax.legend(loc='lower right', fontsize=9); ax.grid(axis='y', visible=False)

# 3. ¿Qué se está haciendo? Opciones
ax = fig.add_subplot(gs[1, 0])
opc = ['A. Continuar sin cambios', 'B. Suspender todo', 'C. Continuar con salvaguardas (modelo ajustado al atraso)', 'Meta: datos actualizados']
etq = ['A. Continuar sin cambios', 'B. Suspender todo', 'C. Con salvaguardas (recomendada)', 'Meta: datos al día']
col = [MUTED, MUTED, AMARILLO, AQUA]
vals = [decision.loc[o, 'casos_detectados_pct'] for o in opc]
ax.barh(range(4), vals, color=col)
for i, o in enumerate(opc):
    ax.text(vals[i] + 1, i, f"{vals[i]:.0f}% · {decision.loc[o, 'no_detectados_pais']:,.0f} familias sin alerta", va='center', fontsize=9.5, color=TINTA2)
ax.set_yticks(range(4), etq); ax.invert_yaxis(); ax.set_xlim(0, 125); ax.set_xticks([0, 25, 50, 75, 100]); ax.xaxis.set_major_formatter(pct)
ax.set_title('¿Qué se está haciendo? Seguir, con salvaguardas, mientras se actualizan los datos', fontsize=13)
ax.set_xlabel('familias detectadas (estimación nacional de familias en riesgo sin alerta)'); ax.grid(axis='y', visible=False)

# 4. ¿Cuánto cuesta y quién paga?
ax = fig.add_subplot(gs[1, 1]); ax.axis('off')
ax.set_title('¿Cuánto cuesta y quién paga?', fontsize=13, loc='left')
lineas = [(f"${tareas['costo_pesos'].sum():,.0f}", f"corrección, mantenimiento y seguridad ({tareas['horas'].sum():,.0f} horas, una vez)"),
          (f"${revision['costo_pesos'].iloc[0]:,.0f} al mes", f"revisión humana de unas {alertas_mes:,.0f} alertas mientras dura la transición"),
          ('La institución', 'paga: es un costo del proceso de datos, no de las personas acreditadas')]
for i, (grande, chico) in enumerate(lineas):
    ax.text(0.0, 0.86 - i * 0.2, grande, fontsize=17, fontweight='bold', color=NARANJA if i < 2 else TINTA2, transform=ax.transAxes)
    ax.text(0.0, 0.79 - i * 0.2, chico, fontsize=10.5, color=TINTA2, transform=ax.transAxes)
ax.text(0.0, 0.12, 'Salvaguardas: revisión humana de cada alerta · la alerta nunca se usa para negar un apoyo ·\\n'
                   'registros incompletos sin decisión automática · al actualizar los datos se vuelve al modelo original',
        fontsize=9.5, color=MUTED, transform=ax.transAxes)
ax.text(0.0, -0.02, f'Costos con un supuesto de ${COSTO_HORA} por hora. Datos microsimulados (notebook 05).', fontsize=8.5, color=MUTED, transform=ax.transAxes)
guardar(fig, '08_informe_ejecutivo.png'); plt.show()"""),
md("""**Limitaciones.** Los datos son microsimulados (notebook 05) y la prueba tiene unos 290 casos: las cifras por grupo pequeño (bajas del servicio, ingresos bajos) son inestables y sirven para mostrar la dirección del efecto. Los faltantes y atípicos se generaron con supuestos declarados (proporciones y a quién afectan); con datos reales la proporción y el patrón deben medirse. Los costos son estimaciones en horas-persona con un costo por hora supuesto. No se modela la volatilidad económica que el incidente menciona más allá de lo que ya incluye la historia real de la UMA; el monitoreo de la sección 5 es la defensa ante ella.

**Archivos que genera:** `data/processed/crisis_escenarios.csv`, `crisis_sensibilidad.csv`, `crisis_grupos.csv`, `crisis_monitoreo.csv`, `crisis_correcciones.csv`, `crisis_decision.csv`, `crisis_costos.csv`, `crisis_resumen.json`; figuras `figures/08_matrices_confusion.png`, `08_sensibilidad.png` y `08_informe_ejecutivo.png`."""),
]
nb = nbf.v4.new_notebook(cells=celdas, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                                 "language_info": {"name": "python"}})
nbf.write(nb, Path(__file__).resolve().parents[1] / "notebooks" / "08_informe_crisis_modelo.ipynb")
print("ok")
