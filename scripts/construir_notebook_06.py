"""Genera notebooks/06_modelos_incumplimiento.ipynb (fuente versionada del notebook)."""
import nbformat as nbf
from pathlib import Path

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
celdas = [
md("""# 06. Modelos de alerta temprana: ¿quién llegará a 6 mensualidades vencidas?

**Proyecto:** Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs
**Producto:** 2 – Modelo analítico y escenarios (selección, evaluación e interpretación)

### La pregunta
Con lo que la institución sabe en **octubre de 2025**, ¿qué créditos llegarán a **6 mensualidades vencidas o más** antes de **octubre de 2026**? Seis mensualidades es el umbral con el que los programas oficiales definen un crédito deteriorado. Identificarlos un año antes permite actuar antes de que el problema exista, que es justo lo que los programas actuales no hacen (notebook 07).

- **Población:** créditos vigentes en octubre de 2025 con menos de 6 mensualidades vencidas.
- **Datos:** cartera microsimulada con las reglas oficiales del crédito (notebook 05).
- **Modelos:** regresión logística, random forest, XGBoost y red neuronal (MLP), como pidió el profesor de Cómputo Cognitivo.
- **Referencia sin modelo:** una regla mecánica que proyecta el adeudo con la diferencia actual entre pago y obligación. Un modelo solo vale la pena si la supera.

**Versión anterior.** La versión 1 (`notebooks/archivo/06_modelos_incumplimiento_v1.ipynb`) entrenaba sobre la cartera de la versión 1, cuyo incumplimiento se sorteaba con coeficientes elegidos a mano."""),
md("## 1. Datos y variables"),
code("""import sys, json, time, warnings
sys.path.append('..')
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import joblib

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict, GridSearchCV, cross_val_score
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder, FunctionTransformer
from sklearn.impute import SimpleImputer
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import (roc_auc_score, average_precision_score, brier_score_loss, roc_curve,
                             confusion_matrix, precision_score, recall_score, fbeta_score)
from xgboost import XGBClassifier
import shap

from src import microsim as M
from src.utils import RAIZ, PROCESSED, aplicar_estilo, guardar, AZUL, NARANJA, AQUA, AMARILLO, MAGENTA, TINTA2, MUTED, EJE

aplicar_estilo()
pd.set_option('display.float_format', '{:,.4f}'.format)
SEMILLA = 801
pct = FuncFormatter(lambda v, _: f'{v:.0f}%')

cartera = pd.read_csv(RAIZ / 'data' / 'synthetic' / 'cartera_microsim.csv.gz')
df = cartera[cartera['en_riesgo_t0'] == 1].reset_index(drop=True)
VARS = M.VARIABLES_NUMERICAS + M.VARIABLES_BINARIAS + M.VARIABLES_CATEGORICAS
X, y = df[VARS], df[M.OBJETIVO]
print(f'{len(df):,} créditos en riesgo en octubre de 2025 | {X.shape[1]} variables | llegan a 6 mensualidades vencidas: {100 * y.mean():.2f}% ({y.sum():,})')"""),
md("""| Grupo | Variables | Por qué entran |
|---|---|---|
| Crédito | año de origen, antigüedad, tasa, monto, tipo, monto topado | Condiciones contratadas |
| Situación de pago (oct. 2025) | saldo, obligación, pago del mes, saldo/monto, pagado/monto, mensualidades vencidas, cambio en el último año, meses sin descuento por nómina | Lo que la institución ve en su sistema |
| Capacidad de pago | ingreso al origen y actual, veces la unidad, obligación/ingreso, pago/obligación | Descuento por nómina o pensión |
| Brecha SM-UMA | brecha al origen, brecha acumulada, factor de actualización | Indicador que pide el problema prototípico |
| Acreditado | edad al origen y actual, sexo, situación laboral, rango salarial, Ciudad de México | Perfil |

**Quedan fuera** las características que la institución no observa (edad de retiro futura, pensión que tendrá, crecimiento futuro del sueldo) y todo lo posterior a octubre de 2025.

**Variable de control.** El sexo no interviene en ninguna regla de la simulación. Si un modelo le da importancia, es ruido o correlación con otra variable."""),
md("""## 2. Partición y referencia sin modelo

- 75 % entrenamiento y 25 % prueba, estratificado. La prueba no se toca hasta la evaluación final.
- **Regla mecánica:** mensualidades vencidas hoy + 12 × (1 − pago / obligación). Estima cuántas mensualidades vencidas tendrá en un año si nada cambia. Se usa como puntaje para la curva ROC; como regla de decisión, señala a quien llegue a 6."""),
code("""X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEMILLA)

def regla_mecanica(d):
    falta = np.clip(1 - d['pago_sobre_obligacion_t0'].fillna(0), 0, None)
    return d['meses_vencidos_t0'] + 12 * falta

regla_te = regla_mecanica(X_te)
print(f'Entrenamiento: {len(X_tr):,} ({100 * y_tr.mean():.2f}%) | Prueba: {len(X_te):,} ({100 * y_te.mean():.2f}%)')
print(f'Regla mecánica en prueba: AUC-ROC {roc_auc_score(y_te, regla_te):.4f} | AUC-PR {average_precision_score(y_te, regla_te):.4f}')"""),
code("""monetarias = ['monto_original', 'ingreso_origen', 'ingreso_t0', 'saldo_t0', 'obligacion_t0', 'pago_mes_t0']
otras_num = [v for v in M.VARIABLES_NUMERICAS if v not in monetarias]

def preprocesador(numericas=None, binarias=None, categoricas=None):
    numericas = otras_num if numericas is None else numericas
    mon = [v for v in (monetarias if numericas is otras_num else numericas) if v in monetarias]
    num = [v for v in numericas if v not in monetarias]
    return ColumnTransformer([
        ('log', Pipeline([('imp', SimpleImputer(strategy='median')), ('log', FunctionTransformer(np.log1p, feature_names_out='one-to-one')),
                          ('esc', StandardScaler())]), mon),
        ('num', Pipeline([('imp', SimpleImputer(strategy='median')), ('esc', StandardScaler())]), num),
        ('bin', 'passthrough', M.VARIABLES_BINARIAS if binarias is None else binarias),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False, min_frequency=50),
         M.VARIABLES_CATEGORICAS if categoricas is None else categoricas),
    ], verbose_feature_names_out=False)

MODELOS = {
    'Regresión logística': LogisticRegression(max_iter=3000, class_weight='balanced'),
    'Random forest': RandomForestClassifier(n_estimators=300, min_samples_leaf=20, max_features='sqrt', class_weight='balanced_subsample',
                                            random_state=SEMILLA, n_jobs=2),
    'XGBoost': XGBClassifier(learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, min_child_weight=10, reg_lambda=2.0,
                             tree_method='hist', eval_metric='logloss', random_state=SEMILLA, n_jobs=2),
    'Red neuronal (MLP)': MLPClassifier(learning_rate_init=1e-3, max_iter=300, early_stopping=True, validation_fraction=0.15,
                                        n_iter_no_change=15, random_state=SEMILLA),
}
REJILLAS = {
    'Regresión logística': {'modelo__C': [0.05, 0.5, 5.0]},
    'Random forest': {'modelo__max_depth': [8, 16]},
    'XGBoost': {'modelo__max_depth': [3, 5], 'modelo__n_estimators': [200, 500]},
    'Red neuronal (MLP)': {'modelo__hidden_layer_sizes': [(32,), (64, 32)], 'modelo__alpha': [1e-3, 1e-1]},
}
COLOR = {'Regresión logística': AZUL, 'Random forest': AMARILLO, 'XGBoost': NARANJA, 'Red neuronal (MLP)': AQUA}"""),
md("""## 3. Entrenamiento con validación cruzada

Validación cruzada estratificada de 5 pliegues sobre el entrenamiento para elegir hiperparámetros con una búsqueda pequeña, medir la estabilidad del AUC y elegir el umbral sin mirar la prueba.

**Umbral:** se maximiza F2, que pesa el recall el doble que la precisión. Dejar sin detectar a una familia que va a deteriorarse es más grave que revisar de más a una que no."""),
code("""cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
pipes, oof, umbral, tiempos, auc_cv, mejores = {}, {}, {}, {}, {}, {}
for nombre, modelo in MODELOS.items():
    t0 = time.time()
    busqueda = GridSearchCV(Pipeline([('prep', preprocesador()), ('modelo', modelo)]), REJILLAS[nombre],
                            scoring='roc_auc', cv=cv, n_jobs=1, refit=True)
    busqueda.fit(X_tr, y_tr)
    pipe = busqueda.best_estimator_
    mejores[nombre] = {k.replace('modelo__', ''): v for k, v in busqueda.best_params_.items()}
    oof[nombre] = cross_val_predict(pipe, X_tr, y_tr, cv=cv, method='predict_proba')[:, 1]
    auc_cv[nombre] = [roc_auc_score(y_tr.iloc[te], oof[nombre][te]) for _, te in cv.split(X_tr, y_tr)]
    candidatos = np.unique(np.quantile(oof[nombre], np.linspace(0.50, 0.999, 150)))
    f2 = [fbeta_score(y_tr, oof[nombre] >= c, beta=2) for c in candidatos]
    umbral[nombre] = float(candidatos[int(np.argmax(f2))])
    pipes[nombre] = pipe
    tiempos[nombre] = time.time() - t0
    print(f'{nombre:20s} AUC val. cruzada: {np.mean(auc_cv[nombre]):.4f} ± {np.std(auc_cv[nombre]):.4f} | umbral F2: {umbral[nombre]:.4f} | {tiempos[nombre]:.0f} s | {mejores[nombre]}')"""),
md("## 4. Evaluación en el conjunto de prueba"),
code("""def ks(y_true, p):
    fpr, tpr, _ = roc_curve(y_true, p)
    return float(np.max(tpr - fpr))

proba = {n: p.predict_proba(X_te)[:, 1] for n, p in pipes.items()}
decision = {n: proba[n] >= umbral[n] for n in pipes}
proba['Regla mecánica'] = regla_te.to_numpy()
decision['Regla mecánica'] = regla_te.to_numpy() >= 6
filas, matrices = [], {}
for nombre, p in proba.items():
    pred = decision[nombre]
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    matrices[nombre] = (tn, fp, fn, tp)
    filas.append({'modelo': nombre, 'auc_roc': roc_auc_score(y_te, p), 'auc_cv': np.mean(auc_cv[nombre]) if nombre in auc_cv else np.nan,
                  'auc_pr': average_precision_score(y_te, p), 'ks': ks(y_te, p),
                  'brier': brier_score_loss(y_te, p) if nombre in pipes else np.nan,
                  'recall': recall_score(y_te, pred), 'precision': precision_score(y_te, pred),
                  'f2': fbeta_score(y_te, pred, beta=2), 'senalados_pct': 100 * pred.mean(), 'segundos': tiempos.get(nombre, 0.0)})
metricas = pd.DataFrame(filas).set_index('modelo')
metricas.to_csv(PROCESSED / 'modelos_metricas.csv')
metricas.round(4)"""),
code("""fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
for nombre, p in proba.items():
    fpr, tpr, _ = roc_curve(y_te, p)
    estilo = dict(color=MUTED, linestyle=':') if nombre == 'Regla mecánica' else dict(color=COLOR[nombre])
    axes[0].plot(100 * fpr, 100 * tpr, label=f'{nombre} ({metricas.loc[nombre, "auc_roc"]:.3f})', **estilo)
    axes[1].plot(100 * fpr, 100 * tpr, **estilo)
axes[0].plot([0, 100], [0, 100], color=EJE, linestyle='--', linewidth=1)
axes[0].set_title('Curvas ROC en prueba (AUC)'); axes[0].legend(loc='lower right', fontsize=9)
axes[1].set_xlim(0, 20); axes[1].set_title('Detalle: hasta 20 % de falsos positivos')
axes[1].set_xticks([0, 5, 10, 15, 20])
for ax in axes:
    ax.set_xlabel('Falsos positivos (% de los que no llegan)'); ax.set_ylabel('Recall (% de los que llegan, detectados)')
    ax.xaxis.set_major_formatter(pct); ax.yaxis.set_major_formatter(pct); ax.grid(axis='x', visible=True)
axes[1].set_ylim(0, 100)
guardar(fig, '06_curvas_roc.png'); plt.show()"""),
code("""mc = pd.DataFrame({n: {'Llega y se detecta (VP)': tp, 'Llega y no se detecta (FN)': fn,
                       'No llega y se señala (FP)': fp, 'No llega y no se señala (VN)': tn}
                   for n, (tn, fp, fn, tp) in matrices.items()})
mc.loc['Créditos señalados por cada caso detectado'] = (mc.loc['Llega y se detecta (VP)'] + mc.loc['No llega y se señala (FP)']) / mc.loc['Llega y se detecta (VP)']
mc.round(1)"""),
md("""## 5. Selección del modelo

Criterios, en orden: (1) capacidad de ordenar el riesgo, medida con AUC-PR porque los casos son pocos (3 %); (2) mejora sobre la regla mecánica; (3) calidad de la probabilidad (Brier); (4) estabilidad entre pliegues; (5) interpretabilidad y costo de cómputo.

**Regla de desempate:** si dos modelos quedan a menos de 0.01 de AUC-PR (menos que la variación entre pliegues), se elige el de menor Brier."""),
code("""modelos_ml = metricas.drop(index='Regla mecánica')
empatados = modelos_ml[modelos_ml['auc_pr'] >= modelos_ml['auc_pr'].max() - 0.01]
MEJOR = empatados.sort_values('brier').index[0]
print('Empatados en AUC-PR (diferencia < 0.01):', list(empatados.index))
print('Modelo elegido (menor Brier entre los empatados):', MEJOR)
print('Mejora sobre la regla mecánica:', {c: round(float(metricas.loc[MEJOR, c] - metricas.loc['Regla mecánica', c]), 4) for c in ['auc_roc', 'auc_pr', 'recall', 'precision']})
print('Diferencia de AUC-ROC entre el mejor y el peor modelo:', round(float(modelos_ml['auc_roc'].max() - modelos_ml['auc_roc'].min()), 4))

cal = pd.DataFrame({'p': proba[MEJOR], 'y': y_te.to_numpy()})
cal['decil'] = pd.qcut(cal['p'].rank(method='first'), 10, labels=False) + 1
calibracion = cal.groupby('decil').agg(creditos=('y', 'size'), prob_predicha_pct=('p', lambda s: 100 * s.mean()),
                                       observado_pct=('y', lambda s: 100 * s.mean()), casos=('y', 'sum'))
calibracion['pct_de_los_casos'] = 100 * calibracion['casos'] / calibracion['casos'].sum()
calibracion.to_csv(PROCESSED / 'modelo_calibracion_deciles.csv')
calibracion.round(2)"""),
code("""fig, ax = plt.subplots()
x = np.arange(len(calibracion)); ancho = 0.38
ax.bar(x - ancho / 2 - 0.01, calibracion['prob_predicha_pct'], ancho, color=AZUL, label='Probabilidad predicha')
ax.bar(x + ancho / 2 + 0.01, calibracion['observado_pct'], ancho, color=NARANJA, label='Observado')
ax.set_xticks(x); ax.set_xticklabels(calibracion.index)
ax.set_title(f'Calibración por decil de riesgo, {MEJOR} (prueba)')
ax.set_xlabel('Decil de riesgo (10 = mayor riesgo)'); ax.set_ylabel('% que llega a 6 mensualidades vencidas')
ax.yaxis.set_major_formatter(pct); ax.legend(loc='upper left')
guardar(fig, '06_calibracion_deciles.png'); plt.show()
print(f"El decil de mayor riesgo concentra {calibracion['pct_de_los_casos'].iloc[-1]:.1f}% de los casos; los dos más altos, {calibracion['pct_de_los_casos'].iloc[-2:].sum():.1f}%")"""),
md("""## 6. Interpretación

### 6.1 SHAP sobre XGBoost"""),
code("""xgb_pipe = pipes['XGBoost']
prep, xgb = xgb_pipe.named_steps['prep'], xgb_pipe.named_steps['modelo']
muestra = X_te.sample(min(6000, len(X_te)), random_state=SEMILLA)
Z = pd.DataFrame(prep.transform(muestra), columns=prep.get_feature_names_out(), index=muestra.index)
sv = shap.TreeExplainer(xgb).shap_values(Z)

def variable_original(col):
    for v in M.VARIABLES_CATEGORICAS:
        if col.startswith(v + '_'):
            return v
    return col

imp = pd.Series(np.abs(sv).mean(axis=0), index=Z.columns).groupby(variable_original).sum().sort_values(ascending=False)
shap_tabla = pd.DataFrame({'shap_medio_abs': imp, 'pct': 100 * imp / imp.sum()})
shap_tabla.to_csv(PROCESSED / 'modelo_shap_importancia.csv')
print('Importancia del sexo (variable de control, sin efecto en la simulación):', round(float(shap_tabla.loc['sexo', 'pct']), 2), '%')
shap_tabla.round(4).head(15)"""),
code("""top = shap_tabla.head(12)[::-1]
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.barh(top.index, top['pct'], color=AZUL, height=0.6)
for i, val in enumerate(top['pct']):
    ax.text(val + 0.4, i, f'{val:.1f}%', va='center', color=TINTA2, fontsize=9)
ax.set_title('Importancia de las variables en XGBoost (SHAP, % del total)')
ax.set_xlabel('% de la importancia total'); ax.xaxis.set_major_formatter(pct)
ax.grid(axis='y', visible=False); ax.grid(axis='x', visible=True); ax.set_xlim(0, top['pct'].max() * 1.15)
guardar(fig, '06_shap_importancia.png'); plt.show()"""),
code("""def efecto(col):
    s = pd.DataFrame({'valor': muestra[col].to_numpy(), 'shap': sv[:, list(Z.columns).index(col)] if col in Z.columns else
                      sv[:, [i for i, c in enumerate(Z.columns) if c.startswith(col + '_')]].sum(axis=1)})
    return s.groupby('valor')['shap'].agg(['mean', 'size']).rename(columns={'mean': 'shap_medio', 'size': 'creditos'})

display(efecto('situacion_t0').round(3))
s = pd.DataFrame({'pago_obl': muestra['pago_sobre_obligacion_t0'].to_numpy(),
                  'shap': sv[:, list(Z.columns).index('pago_sobre_obligacion_t0')]})
s['pago frente a obligación'] = pd.cut(s['pago_obl'], [-0.01, 0.5, 0.8, 0.95, 1.05, 10],
                                      labels=['Menos de la mitad', '50 a 80 %', '80 a 95 %', 'Cerca de 100 %', 'Más que la obligación'])
s.groupby('pago frente a obligación', observed=True)['shap'].agg(['mean', 'size']).rename(columns={'mean': 'shap_medio', 'size': 'creditos'}).round(3)"""),
md("### 6.2 Coeficientes de la regresión logística"),
code("""lr = pipes['Regresión logística']
coef = pd.Series(lr.named_steps['modelo'].coef_[0], index=lr.named_steps['prep'].get_feature_names_out())
coef_tabla = pd.DataFrame({'coeficiente': coef, 'razon_de_momios': np.exp(coef)}).reindex(coef.abs().sort_values(ascending=False).index)
coef_tabla.to_csv(PROCESSED / 'modelo_logistica_coeficientes.csv')
coef_tabla.head(12).round(3)"""),
md("""### 6.3 ¿Cuánto aporta el indicador de brecha SM-UMA?

Se reentrena XGBoost (mismos hiperparámetros) con distintos conjuntos de variables y se compara el AUC en validación cruzada."""),
code("""TIEMPO = ['anio_origen', 'antiguedad_anios_t0', 'edad_t0', 'factor_actualizacion_t0']
BRECHA = ['brecha_sm_uma_origen', 'brecha_acumulada_t0']
PAGO = ['pago_sobre_obligacion_t0', 'obligacion_sobre_ingreso_t0', 'meses_vencidos_t0', 'cambio_meses_vencidos_12m',
        'meses_sin_descuento_nomina_t0', 'pago_mes_t0']

def evaluar_conjunto(variables):
    num = [v for v in variables if v in M.VARIABLES_NUMERICAS]
    prep = preprocesador(numericas=num, binarias=[v for v in variables if v in M.VARIABLES_BINARIAS],
                         categoricas=[v for v in variables if v in M.VARIABLES_CATEGORICAS])
    pipe = Pipeline([('prep', prep), ('modelo', clone(pipes['XGBoost'].named_steps['modelo']))])
    cvs = cross_val_score(pipe, X_tr[variables], y_tr, cv=cv, scoring='average_precision')
    p = pipe.fit(X_tr[variables], y_tr).predict_proba(X_te[variables])[:, 1]
    return {'variables': len(variables), 'auc_pr_cv': cvs.mean(), 'auc_pr_cv_de': cvs.std(),
            'auc_roc_prueba': roc_auc_score(y_te, p), 'auc_pr_prueba': average_precision_score(y_te, p)}

sin_pago = [v for v in VARS if v not in PAGO]
base = [v for v in sin_pago if v not in TIEMPO + BRECHA]
CONJUNTOS = {
    'Sin historial de pago ni tiempo': base,
    '+ brecha SM-UMA': base + BRECHA,
    '+ año, antigüedad, edad y actualización': base + TIEMPO,
    'Sin historial de pago (perfil y crédito)': sin_pago,
    'Todas las variables': VARS,
}
aporte = pd.DataFrame({n: evaluar_conjunto(v) for n, v in CONJUNTOS.items()}).T
aporte.to_csv(PROCESSED / 'modelo_aporte_variables.csv')
aporte.round(4)"""),
md("## 7. Revisión de sesgos por grupo"),
code("""te = df.loc[X_te.index].copy()
te['p'] = proba[MEJOR]; te['senalado'] = decision[MEJOR]
te['edad_60_o_mas'] = np.where(te['edad_t0'] >= 60, '60 años o más', 'Menos de 60')
te['territorio'] = np.where(te['es_cdmx'] == 1, 'Ciudad de México', 'Resto del país')
te['ingreso_bajo'] = np.where(te['rango_salarial'] == '2.6 o menos', 'Hasta 2.6 UMA', 'Más de 2.6 UMA')

def equidad(col):
    def f(g):
        pos, neg = g[g[M.OBJETIVO] == 1], g[g[M.OBJETIVO] == 0]
        return pd.Series({'creditos': len(g), 'llega_real_pct': 100 * g[M.OBJETIVO].mean(), 'senalados_pct': 100 * g['senalado'].mean(),
                          'recall_pct': 100 * pos['senalado'].mean() if len(pos) else np.nan,
                          'falsos_positivos_pct': 100 * neg['senalado'].mean(),
                          'precision_pct': 100 * g.loc[g['senalado'], M.OBJETIVO].mean() if g['senalado'].any() else np.nan})
    t = te.groupby(col).apply(f, include_groups=False)
    t.index = [f'{col}: {i}' for i in t.index]
    return t

sesgos = pd.concat([equidad(c) for c in ['sexo', 'situacion_t0', 'edad_60_o_mas', 'ingreso_bajo', 'territorio']])
sesgos.to_csv(PROCESSED / 'modelo_sesgos_por_grupo.csv')
sesgos.round(1)"""),
md("## 8. Guardar el modelo y la lista de alerta"),
code("""(RAIZ / 'models').mkdir(exist_ok=True)
joblib.dump({'pipeline': pipes[MEJOR], 'umbral': umbral[MEJOR], 'modelo': MEJOR, 'variables': VARS,
             'objetivo': M.OBJETIVO, 'fecha_variables': 'octubre de 2025', 'horizonte': '12 meses'},
            RAIZ / 'models' / 'modelo_alerta_temprana.joblib')

df['prob_6_meses_vencidos'] = pipes[MEJOR].predict_proba(X)[:, 1]
df['senalado'] = (df['prob_6_meses_vencidos'] >= umbral[MEJOR]).astype(int)
df['decil_riesgo'] = pd.qcut(df['prob_6_meses_vencidos'].rank(method='first'), 10, labels=False) + 1
df['conjunto'] = np.where(df.index.isin(X_te.index), 'prueba', 'entrenamiento')
cols = ['id_credito', 'conjunto', 'entidad', 'es_cdmx', 'anio_origen', 'tipo', 'sexo', 'rango_salarial', 'situacion_t0', 'edad_t0',
        'monto_original', 'saldo_t0', 'obligacion_t0', 'pago_mes_t0', 'meses_vencidos_t0', 'estado_t0', 'estado_corte',
        M.OBJETIVO, 'prob_6_meses_vencidos', 'decil_riesgo', 'senalado']
df[cols].to_csv(PROCESSED / 'cartera_alerta_temprana.csv', index=False)

E = M._otorgados(M.valores()['tipos_incluidos'])['creditos'].sum() / len(cartera)   # créditos que representa cada simulado
with open(PROCESSED / 'modelo_resumen.json', 'w', encoding='utf-8') as f:
    json.dump({'modelo_elegido': MEJOR, 'umbral': umbral[MEJOR], 'criterio_umbral': 'maximiza F2 en validación cruzada',
               'objetivo': 'llegar a 6 o más mensualidades vencidas en los 12 meses siguientes (oct. 2025 a oct. 2026)',
               'metricas_prueba': metricas.loc[MEJOR].round(4).to_dict(),
               'regla_mecanica_prueba': metricas.loc['Regla mecánica'].round(4).to_dict(),
               'hiperparametros': {k: {a: str(b) for a, b in v.items()} for k, v in mejores.items()},
               'n_entrenamiento': len(X_tr), 'n_prueba': len(X_te), 'semilla': SEMILLA}, f, ensure_ascii=False, indent=2)

alerta = df[df['senalado'] == 1]
print(f"Señalados: {len(alerta):,} créditos simulados (~{len(alerta) * E:,.0f} estimados), {100 * alerta[M.OBJETIVO].mean():.1f}% llegan efectivamente")
pd.crosstab(alerta['situacion_t0'], alerta['estado_t0'], margins=True)"""),
md("""## 9. Conclusiones

Las lecturas numéricas están en la celda siguiente, generada a partir de los resultados."""),
code("""m = metricas
r = m.loc['Regla mecánica']; b = m.loc[MEJOR]
print(f"1. Regla mecánica (sin modelo): AUC-ROC {r['auc_roc']:.3f}, AUC-PR {r['auc_pr']:.3f}. La mora en FOVISSSTE es en buena parte predecible con la diferencia entre pago y obligación.")
print(f"2. Mejor modelo ({MEJOR}): AUC-ROC {b['auc_roc']:.3f}, AUC-PR {b['auc_pr']:.3f}, recall {100 * b['recall']:.0f}%, precisión {100 * b['precision']:.0f}% con el umbral F2.")
print(f"   Frente a la regla: {b['auc_pr'] - r['auc_pr']:+.3f} de AUC-PR y {100 * (b['recall'] - r['recall']):+.0f} puntos de recall.")
print('3. AUC-ROC por modelo:', modelos_ml['auc_roc'].round(3).to_dict())
print(f"4. Importancia SHAP del sexo (control): {shap_tabla.loc['sexo', 'pct']:.2f}% | variables principales: {', '.join(shap_tabla.index[:4])}")
print(f"5. Aporte del historial de pago (AUC-PR en validación cruzada): sin él {aporte.loc['Sin historial de pago (perfil y crédito)', 'auc_pr_cv']:.3f}, con todo {aporte.loc['Todas las variables', 'auc_pr_cv']:.3f}")""",),
md("""**Cómo leerlo**

1. **Una regla simple ya ordena bien el riesgo.** En FOVISSSTE el deterioro no es una sorpresa: quien paga menos que su obligación acumula adeudo cada mes. La regla mecánica alcanza un AUC-ROC cercano a 0.9 y, en el punto de decisión, detecta a casi 8 de cada 10 casos con una precisión parecida (cerca de 80 %). La institución puede saber con un año de anticipación, con datos que ya tiene, quién va a llegar a seis mensualidades vencidas.
2. **XGBoost, random forest y la red neuronal ordenan mucho mejor que la regla** (AUC-PR de 0.77 a 0.80 frente a 0.59): distinguen mejor los casos dudosos, como pensiones recientes o bajas del servicio, y dan una probabilidad calibrada para priorizar. En el umbral de decisión señalan casi a los mismos créditos que la regla. **La regresión logística queda al nivel de la regla** (AUC-PR de 0.61 frente a 0.59, una diferencia dentro del ruido de una prueba con unos 290 casos) y señala más créditos por cada caso detectado (1.8 frente a 1.3): la relación entre pago, obligación y adeudo no es lineal.
3. **La red neuronal empata con XGBoost** (0.79 y 0.80 de AUC-PR; con unos 290 casos en la prueba, diferencias menores que 0.03 no se distinguen) y no aporta ventaja; se elige XGBoost por mejor calibración, más estabilidad entre pliegues e interpretación directa con SHAP.
4. **El historial de pago es lo que más pesa.** Sin él, con solo perfil y condiciones del crédito, el AUC-PR en validación cruzada cae de 0.85 a 0.49: la información útil está en el sistema de cobranza, no en el expediente de origen.
5. **La brecha SM-UMA no aporta como predictor en FOVISSSTE.** Los sueldos de los trabajadores del Estado no siguen al salario mínimo. Su único canal es el piso: los sueldos más bajos (hasta 2.6 UMA) fueron empujados por el salario mínimo y por eso se deterioran menos (2.6 % frente a 3.7 %). El indicador sirve para el diagnóstico (Producto 1), no para predecir.
6. **Sesgos.** El modelo señala más a pensionados y a personas de 60 años o más porque ese grupo sí se deteriora más; tiene también más del doble de falsos positivos (1.4 % frente a 0.6 % de los activos). En cambio, detecta peor a los activos que se van a deteriorar (6 de cada 10), porque su caída depende de aumentos salariales que aún no ocurren. La lista debe usarse para **ofrecer** apoyo antes del deterioro, nunca para negar una reestructura o etiquetar a una persona (NIST AI RMF; problema prototípico, dilemas 2 y 3). El sexo, que no interviene en la simulación, recibe una importancia pequeña (cerca de 0.7 %): es el nivel de ruido de referencia.
7. **La lista de alerta llega antes que los programas.** La mayoría de los señalados todavía está en ilusión de pago en octubre de 2025, es decir, fuera de los programas de 2026 (notebook 07).

**Limitaciones.** Los datos son microsimulados: los modelos aprenden las consecuencias de las reglas oficiales y de los supuestos declarados en el notebook 05. Las métricas demuestran que el método funciona; su desempeño con datos reales de FOVISSSTE debe medirse cuando existan. Las cifras de esta lectura corresponden a la corrida del 22 de noviembre de 2026; con otras versiones de librerías pueden moverse unas centésimas, y la celda de arriba imprime siempre las vigentes."""),
]
nb = nbf.v4.new_notebook(cells=celdas, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                                 "language_info": {"name": "python"}})
nbf.write(nb, Path(__file__).resolve().parents[1] / "notebooks" / "06_modelos_incumplimiento.ipynb")
print("ok")
