"""Genera un HTML autónomo a partir de resultados del proyecto (no entrena modelos)."""
import argparse
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ESTADOS = ['Sano', 'Ilusión de pago', 'Deteriorado']
CLAVES = ['uma_pesos_2019', 'congelamiento_2025', 'pensionados_2025',
          'deteriorados_2026', 'ampliacion_pensionados', 'preventiva_activos']
ESC = ['Inflación baja (3%)', 'Inflación base (4%)', 'Inflación alta (7%)']
ALT = ['A. Seguir en UMA', 'B. Pesos, tasa fija equivalente', 'C. Pesos, tasa actual',
       'D. UMA, plazo +5 años', 'E. Quita 10% + pesos equivalente']
ING = ['Ligado al salario mínimo (+8%)', 'Pensión (sigue a la inflación)', 'Sin aumentos (0%)']
MODELOS = ['Regresión logística', 'Random forest', 'XGBoost', 'Red neuronal (MLP)', 'Regla mecánica']


def read_snapshot():
    d = json.loads((HERE / 'snapshot_D.json').read_text(encoding='utf-8'))
    a = json.loads((HERE / 'snapshot_annualCNSF.json').read_text(encoding='utf-8'))
    return d, a


def construir_datos(root):
    import numpy as np
    import pandas as pd
    raw, processed, synthetic = (root / 'data' / x for x in ('raw', 'processed', 'synthetic'))
    sources = []

    def path(folder, name):
        p = folder / name
        if not p.is_file():
            raise FileNotFoundError(f'Falta {p.relative_to(root)}. Genera los resultados indicados en README.md.')
        sources.append(str(p.relative_to(root)))
        return p

    def csv(folder, name, **kwargs):
        p = path(folder, name)
        try:
            return pd.read_csv(p, **kwargs)
        except UnicodeDecodeError:
            return pd.read_csv(p, encoding='latin1', **kwargs)

    def rows(df, cols, index=False):
        return (df[cols].reset_index() if index else df[cols]).to_numpy().tolist()

    def raw_cnsf(k):
        choices = sorted(raw.glob(f'{k}_Informacion_estadistica_Credito_Vivienda_*_ok.csv'))
        if len(choices) != 1:
            raise ValueError(f'Se esperaba exactamente un CSV CNSF {k} con nombre *_ok.csv en {raw}.')
        # Mismo universo del notebook 02; ampliar el periodo exige revisar el análisis.
        d = csv(raw, choices[0].name)
        d = d[d.anio.between(2015, 2024)].copy()
        if d.empty or (d.numero_creditos < 0).any():
            raise ValueError(f'CNSF {k}: datos vacíos o conteos negativos.')
        return d

    def fecha(s):
        meses = dict(zip('ene feb mar abr may jun jul ago sep oct nov dic'.split(), range(1, 13)))
        s = str(s).strip().lower()
        m = re.fullmatch(r'([a-záéíóú]{3})[- /](\d{2}|\d{4})', s)
        if m and m[1] in meses:
            y = int(m[2]); return pd.Timestamp(year=y+2000 if y < 100 else y, month=meses[m[1]], day=1)
        return pd.to_datetime(s, errors='raise', dayfirst=True)

    D = {}
    # CNSF: cada fila es un grupo; sumar numero_creditos, nunca contar filas como créditos.
    a, b, c = (raw_cnsf(k) for k in ('51', '53', '54'))
    a['unidad'] = a.moneda.replace({'UMA': 'SM / UMA', 'Salarios Minimos': 'SM / UMA'})
    p = a.pivot_table(index='anio', columns='unidad', values='numero_creditos', aggfunc='sum', fill_value=0)
    p = p.reindex(columns=['Pesos', 'SM / UMA', 'UDI'], fill_value=0)
    D['moneda'] = rows(p.div(p.sum(axis=1), axis=0)*100, list(p.columns), True)
    years = list(range(2015, 2025))
    if any(set(x.anio.unique()) != set(years) for x in (a,b,c)):
        raise ValueError('CNSF: se requiere cobertura anual 2015–2024 en las tres bases.')
    c['causa_incumplimiento'] = c.causa_incumplimiento.astype(str).str.strip()
    def causes(g):
        h = g.groupby('causa_incumplimiento').numero_creditos.agg(['sum','size']).sort_values('sum', ascending=False)
        h['pct'] = h['sum'] / h['sum'].sum() * 100
        return rows(h, ['sum','pct','size'], True)
    def plazo(g):
        h = []
        for k, q in g.groupby('moneda'):
            w=q.numero_creditos.to_numpy(); x=q.plazo_credito.to_numpy(); order=np.argsort(x)
            if w.sum() <= 0: continue
            med=x[order][np.searchsorted(w[order].cumsum(), w.sum()/2)]
            mean=np.average(x,weights=w)
            h.append([k,float(w.sum()),float(med),float(mean),float(mean/12)])
        return sorted(h,key=lambda r:r[4],reverse=True)
    D['plazo'] = plazo(a[a.anio==2024]); D['causas'] = causes(c)[:8]
    D['atraso'] = []
    annual = {}
    for y in years:
        g=b[b.anio==y]; n=g.numero_creditos.sum(); pend=g.loc[g.numero_mensualidades_no_pagadas>0,'numero_creditos'].sum(); sev=g.loc[g.numero_mensualidades_no_pagadas>=12,'numero_creditos'].sum()
        D['atraso'].append([y,int(n),int(pend),int(sev),100*pend/n,100*sev/n])
        g=c[c.anio==y]
        annual[str(y)]={'total':int(g.numero_creditos.sum()),'causas':[[r[0],r[2]] for r in causes(g)[:5]],'plazo':[[r[0],r[4]] for r in plazo(a[a.anio==y])]}

    # Economía: índices de junio del NB05; inflación diciembre/diciembre del año previo (NB02).
    indices=csv(processed,'microsim_indices_2016_2026.csv',index_col=0).sort_index()
    indices.index=indices.index.astype(int)
    if list(indices.index)!=list(range(2016,2027)): raise ValueError('Se requieren índices 2016–2026 del notebook 05.')
    i=csv(raw,'INPC.CSV'); i.columns=['fecha','inpc']; i['fecha']=i.fecha.map(fecha)
    dic=i[i.fecha.dt.month==12].set_index(i[i.fecha.dt.month==12].fecha.dt.year).inpc.sort_index()
    infl=dic.pct_change(fill_method=None)*100; var=indices.pct_change(fill_method=None)*100
    D['macro']=[[y,infl.get(y-1,np.nan),var.loc[y,'Unidad del crédito (UMA)'],var.loc[y,'Salario mínimo']] for y in range(2017,2027)]
    params=json.loads(path(synthetic,'microsim_parametros.json').read_text(encoding='utf-8'))
    D['sueldos']=sorted([[int(y),100*float(v)] for y,v in params['aumento_salarial_sector_publico'].items() if 2017<=int(y)<=2026])
    D['meta']={'uma_acum':100*(indices.iloc[-1]['Unidad del crédito (UMA)']/indices.iloc[0]['Unidad del crédito (UMA)']-1),
               'sueldo_acum':100*(indices.iloc[-1]['Sueldo sector público']/indices.iloc[0]['Sueldo sector público']-1)}
    # TFOVIS: CSV anual del NB03 y serie mensual que lo sustenta.
    tfcols=['meses','principal_mdp','revaluacion_mdp','intereses_mdp','saldo_fin_mdp','var_unidad_pct','revaluacion_sobre_principal_pct','intereses_sobre_pago_pct']
    t=csv(processed,'tfovis_14U_resumen_anual.csv',index_col=0).sort_index()
    D['tfovis']=rows(t,tfcols,True)
    m=csv(processed,'tfovis_14U_historico_2014_2025.csv'); m['fecha']=m.iloc[:,0].map(fecha); m=m.sort_values('fecha')
    first,last=m.iloc[0],m.iloc[-1]; u=m['Reporte de Cobranza (MXP)']/m['Reporte de Cobranza (VSM)']
    init=float(first['Saldo Inicial de Principal']*u.iloc[0]/1e6); end=float(last['Saldo Final de Principal']*u.iloc[-1]/1e6)
    principal=float(t.principal_mdp.sum()); reval=float(t.revaluacion_mdp.sum()); real=100*(m['Intereses Devengados en el Período']*12/m['Saldo Inicial de Principal'])
    normal=(m['Pago de Intereses']>=0)&(m['Otros Orígenes no Identificados']==0)&(m['Intereses Devengados en el Período']>0)
    D['meta'].update(tf_inicio=init,tf_fin=end,tf_principal=principal,tf_reval=reval,tf_ajustes=end-(init-principal+reval),tf_ratio=100*reval/principal,tf_reduccion=100*(1-end/init),tf_unidades=100*(1-last['Saldo Final de Principal']/first['Saldo Inicial de Principal']),tf_desde=first.fecha.strftime('%m/%Y'),tf_hasta=last.fecha.strftime('%m/%Y'),tasa_real=float(real[normal].median()))
    if not math.isclose(end,float(t.saldo_fin_mdp.iloc[-1]),rel_tol=1e-4): raise ValueError('TFOVIS mensual y anual no coinciden. Ejecuta notebook 03 nuevamente.')
    # NB04: comparaciones financieras agregadas.
    sim=csv(processed,'simulador_resumen.csv').set_index(['alternativa','escenario'])
    D['sim']=[[alt]+[float(sim.loc[(alt,e),k]) for k in ('pago_final','total_pagado','costo_institucion_pct') for e in ESC] for alt in ALT]
    cargas=csv(processed,'simulador_carga_de_pago.csv').set_index(['ingreso','alternativa'])
    D['carga']=[[ing]+[float(cargas.loc[(ing,alt),k]) for k in ('carga_inicial_pct','carga_final_pct') for alt in ALT[:3]] for ing in ING]
    # Reproducir carga final del escenario 7%: pago final / pago inicial UMA, ingreso anual.
    ref=float(sim.loc[(ALT[0],ESC[0]),'pago_inicial'])
    D['carga7']=[[ing]+[30*float(sim.loc[(alt,ESC[2]),'pago_final'])/ref/(1+g)**((int(sim.loc[(alt,ESC[2]),'meses'])-1)//12) for alt in ALT[:3]] for ing,g in zip(ING,[.08,.07,0])]
    # Tasa nominal implícita en pago fijo B (anualidad), por bisección.
    row=sim.loc[(ALT[1],ESC[1])]; pay=float(row.pago_inicial); n=int(row.meses); lo,hi=0.,1.
    for _ in range(80):
        rate=(lo+hi)/2; rm=rate/12; est=end*rm/(1-(1+rm)**(-n))
        if est>pay: hi=rate
        else: lo=rate
    D['meta']['tasa_equiv']=100*(lo+hi)/2
    # NB05: publicar agregados, no filas individuales ni IDs.
    g=csv(processed,'microsim_grupos.csv',index_col=0).loc[ESTADOS]
    D['grupos']=rows(g,['creditos_simulados','creditos_estimados','pct'],True)
    E=g.creditos_estimados.sum()/g.creditos_simulados.sum()
    labor=csv(processed,'microsim_grupos_por_situacion.csv',index_col=0).loc[['Activo','Fuera del servicio','Pensionado']]
    D['labor']=rows(labor,ESTADOS+['creditos_estimados'],True)
    base=csv(synthetic,'cartera_microsim.csv.gz',usecols=['vigente_corte','estado_corte','es_cdmx','anio_origen'])
    v=base[base.vigente_corte==1].copy()
    if not v.estado_corte.value_counts().reindex(ESTADOS,fill_value=0).eq(g.creditos_simulados).all(): raise ValueError('La cartera y microsim_grupos.csv no coinciden. Ejecuta notebook 05.')
    v['territorio']=np.where(v.es_cdmx==1,'Ciudad de México','Resto del país')
    tab=pd.crosstab(v.territorio,v.estado_corte).reindex(index=['Ciudad de México','Resto del país'],columns=ESTADOS,fill_value=0)
    h=100*tab.div(tab.sum(axis=1),axis=0); h['creditos_estimados']=tab.sum(axis=1)*E
    D['territorio']=rows(h,ESTADOS+['creditos_estimados'],True)
    tab=pd.crosstab(v.anio_origen,v.estado_corte).reindex(index=range(2007,2026),columns=ESTADOS,fill_value=0)
    if (tab.sum(axis=1)==0).any(): raise ValueError('Hay cohortes 2007–2025 sin créditos vigentes: revisar rango del dashboard.')
    D['cohorte']=[[k]+(100*tab[k]/tab.sum(axis=1)).tolist() for k in ESTADOS]
    D['meta']['cohorte_n']=(tab.sum(axis=1)*E).tolist()
    D['sens']=rows(csv(processed,'microsim_sensibilidad.csv',index_col=0),['vigentes_miles','ilusion_pct','deteriorado_pct','deteriorado_activos_pct','deteriorado_pensionados_pct','mora_anual_pct'],True)
    # NB06: resultados de prueba, no ejecutar ni cargar modelo.joblib.
    met=csv(processed,'modelos_metricas.csv',index_col=0).loc[MODELOS]
    D['metricas']=rows(met,['auc_roc','auc_cv','auc_pr','ks','brier','recall','precision','f2','senalados_pct','segundos'],True)
    summary=json.loads(path(processed,'modelo_resumen.json').read_text(encoding='utf-8'))
    D['meta'].update(modelo=summary['modelo_elegido'],n_prueba=int(summary['n_prueba']))
    D['deciles']=rows(csv(processed,'modelo_calibracion_deciles.csv',index_col=0).sort_index(),['creditos','prob_predicha_pct','observado_pct','casos','pct_de_los_casos'],True)
    D['shap']=rows(csv(processed,'modelo_shap_importancia.csv',index_col=0).sort_values('pct',ascending=False),['shap_medio_abs','pct'],True)
    D['aporte']=rows(csv(processed,'modelo_aporte_variables.csv',index_col=0),['variables','auc_pr_cv','auc_pr_cv_de','auc_roc_prueba','auc_pr_prueba'],True)
    D['sesgos']=rows(csv(processed,'modelo_sesgos_por_grupo.csv',index_col=0),['creditos','llega_real_pct','senalados_pct','recall_pct','falsos_positivos_pct','precision_pct'],True)
    # NB07: conservar orden del código programas.py, no sumar elegibilidades.
    costos=csv(processed,'programas_costos.csv').set_index(['clave','escenario'])
    b=costos.xs(ESC[1],level='escenario').loc[CLAVES].set_index('programa'); names=list(b.index)
    D['costos']=rows(b,['creditos','saldo_mdp','quita_inicial_mdp','costo_mdp','costo_pct_saldo','costo_por_credito'],True)
    D['efecto']=rows(b,['pago_medio_antes','pago_medio_despues','carga_mediana_antes_pct','carga_mediana_despues_pct','deteriorados_en_5_anios_base_pct','deteriorados_en_5_anios_programa_pct','con_saldo_al_vencer_base_pct','con_saldo_al_vencer_programa_pct'],True)
    D['inflacion']=[[name]+[float(costos.loc[(key,e),'costo_pct_saldo']) for e in ESC] for key,name in zip(CLAVES,names)]
    D['cobertura']=rows(csv(processed,'programas_cobertura.csv',index_col=0).loc[names],['creditos_elegibles','% de vigentes','% de deteriorados','% en ilusión de pago'],True)
    D['cdmx']=rows(csv(processed,'programas_cdmx.csv',index_col=0).loc[names[:4]],['creditos_cdmx','% de vigentes de CDMX','costo_mdp','costo_pct_saldo'],True)
    hue=csv(processed,'programas_huecos.csv').sort_values('sin_programa_estimados',ascending=False)
    D['huecos']=rows(hue,['estado','situacion','antiguedad','creditos_estimados','sin_programa_estimados','% sin programa'])
    D['meta'].update(sin_programa=float(hue.sin_programa_estimados.sum()),sin_programa_pct=float(100*hue.sin_programa_estimados.sum()/hue.creditos_estimados.sum()),sin_activos=float(hue.loc[(hue.estado=='Ilusión de pago')&(hue.situacion=='Activo')&(hue.antiguedad!='10 años o más'),'sin_programa_estimados'].sum()),cdmx_sin=None,n_sintetico=len(base),fuentes=sources)
    # El CSV de huecos no contiene territorio: no inferir cobertura CDMX cruzando marginales.
    extra=processed/'programas_huecos_cdmx.csv'
    if extra.is_file():
        D['meta']['cdmx_sin']=float(csv(processed,extra.name).loc[0,'sin_programa_estimados'])
    return D, annual


def clean(x):
    if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [clean(v) for v in x]
    if hasattr(x,'item'): return clean(x.item())
    if isinstance(x,float) and not math.isfinite(x): return None
    return x


def as_js(x):
    # Evitar cierre de script o inyección mediante texto de una fuente CSV.
    return json.dumps(clean(x),ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')


def generar(root, output, snapshot=False):
    D, annual = read_snapshot() if snapshot else construir_datos(root)
    D['meta']['modo']='Instantánea aprobada · D' if snapshot else 'Resultados de archivos locales'
    D['meta']['generado']=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    plantilla=(HERE/'plantilla.html').read_text(encoding='utf-8')
    for key,data in [('__DATOS__',D),('__CNSF_ANUAL__',annual)]:
        if plantilla.count(key)!=1: raise ValueError(f'Marcador inválido: {key}')
        plantilla=plantilla.replace(key,as_js(data))
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_suffix('.tmp'); tmp.write_text(plantilla,encoding='utf-8'); tmp.replace(output)
    print(f'HTML generado: {output} ({D["meta"]["modo"]})')


def huella(root):
    """Detecta cambios locales en datos y plantilla; no ejecuta notebooks."""
    archivos=[HERE/'plantilla.html',HERE/'generar_dashboard.py']
    for sub in ('raw','processed','synthetic'):
        archivos.extend(p for p in (root/'data'/sub).rglob('*') if p.is_file() and p.suffix.lower() in {'.csv','.gz','.json'})
    out=[]
    for f in sorted(set(archivos)):
        try:
            st=f.stat();out.append((str(f),st.st_mtime_ns,st.st_size))
        except FileNotFoundError: pass
    return tuple(out)

def vigilar(root,output):
    print('Vigilando archivos locales cada 2 segundos. Ctrl+C para detener. Recarga el navegador al generar.')
    last=None
    try:
        while True:
            now=huella(root)
            if now!=last:
                # Espera breve para evitar leer archivos que todavía se están escribiendo.
                time.sleep(2)
                if huella(root)!=now: continue
                try: generar(root,output)
                except Exception as e: print(f'Actualización no realizada; se conserva el HTML anterior: {e}',flush=True)
                last=now
            time.sleep(2)
    except KeyboardInterrupt: print('Vigilancia finalizada.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT,help='Raíz del repositorio (contiene data/)')
    p.add_argument('--output',type=Path,default=HERE/'index.html')
    p.add_argument('--snapshot',action='store_true',help='Reproduce versión D sin leer archivos del proyecto; no actualiza datos.')
    p.add_argument('--watch',action='store_true',help='Regenera al detectar cambios locales mientras el proceso esté abierto.')
    args=p.parse_args()
    if args.watch and args.snapshot: p.error('--watch y --snapshot son incompatibles.')
    if args.watch: return vigilar(args.root.resolve(),args.output.resolve())
    try: generar(args.root.resolve(),args.output.resolve(),args.snapshot)
    except Exception as e: p.exit(1,f'No se generó el HTML: {e}\n')

if __name__=='__main__': main()
