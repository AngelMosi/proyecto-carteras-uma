// Uso (desde scripts/videos_presentacion/): node grabar_dashboard.js claro   y   node grabar_dashboard.js oscuro
// No necesita servidor: abre dashboard/index.html. Después se recorta y convierte a MP4 con ffmpeg (ver grabar_asistente.js).
// Graba el recorrido del dashboard en un tema.
// Mismo guion que el video original de la diapositiva 10 (16 escenas de unos 4 s).
const { chromium } = require('playwright');
const fs = require('fs');
const TEMA = process.argv[2] || 'oscuro';
const W = 1440, H = 810, BARRA = 60;
const espera = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: `dcrudo_${TEMA}`, size: { width: W, height: H } } });
  const t_ctx = Date.now();
  const p = await ctx.newPage();
  await p.addInitScript(t => { try { localStorage.setItem('baticuenta-tema', t); } catch (e) {} }, TEMA);
  await p.goto('file://' + require('path').resolve(__dirname, '../../dashboard/index.html')); await p.waitForTimeout(1000);

  await p.evaluate(([tema, W, H, BARRA]) => {
    // El tablero ocupa el espacio arriba del rótulo
    const el = document.getElementById('shell');
    removeEventListener('resize', fit);
    el.style.width = W + 'px'; el.style.height = (H - BARRA) + 'px'; el.style.top = ((H - BARRA) / 2) + 'px'; el.style.transform = 'translate(-50%,-50%)';
    const claro = tema === 'claro';
    const bar = document.createElement('div'); bar.id = 'rotulo';
    bar.style.cssText = `position:fixed;left:0;right:0;bottom:0;height:${BARRA}px;z-index:99999;display:flex;align-items:center;gap:18px;padding:0 26px;font:500 20px "Segoe UI",Arial,sans-serif;`
      + (claro ? 'background:#FFFFFF;color:#13212F;border-top:4px solid #F2B705;box-shadow:0 -4px 14px rgba(19,33,47,.12)' : 'background:#1B2B3A;color:#F4F7FA;border-top:4px solid #efc457');
    bar.innerHTML = `<b id="r-et" style="letter-spacing:3px;font-weight:800;color:${claro ? '#8A5D00' : '#efc457'}"></b><span id="r-tx"></span>`;
    document.body.appendChild(bar);
    const c = document.createElement('div'); c.id = 'cursor';
    c.style.cssText = 'position:fixed;left:720px;top:380px;width:26px;height:26px;z-index:100000;pointer-events:none;transition:left .6s ease,top .6s ease';
    c.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M3 2l7 19 2.6-7.6L20 11z" fill="#fff" stroke="#111" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.appendChild(c);
  }, [TEMA, W, H, BARRA]);

  const rotulo = (et, tx) => p.evaluate(([a, b_]) => { document.getElementById('r-et').textContent = a; document.getElementById('r-tx').textContent = b_; }, [et, tx]);
  const apuntar = async loc => {
    const bb = await loc.boundingBox();
    await p.evaluate(([x, y]) => { const c = document.getElementById('cursor'); c.style.left = x + 'px'; c.style.top = y + 'px'; }, [bb.x + bb.width / 2, bb.y + bb.height / 2]);
    await espera(700);
  };
  const clic = async loc => { await apuntar(loc); await loc.click(); await espera(300); };
  const nav = i => clic(p.locator('#nav > *').nth(i));
  const tab = t => clic(p.locator('#page .tabs button', { hasText: t }).first());
  const barra = t => clic(p.locator('#page .barrow', { hasText: t }).first());

  const t0 = Date.now();
  await rotulo('LA BATICUENTA', 'De la evidencia a la decisión · FOVISSSTE'); await espera(3500);
  await rotulo('RESUMEN', 'Seleccionamos un perfil: los indicadores se actualizan.'); await barra('Pensionado'); await espera(2600);
  await rotulo('CONTEXTO', 'Un clic en 2022 vincula las gráficas y los indicadores.'); await nav(1); await espera(600);
  await clic(p.locator('#page circle.yearpoint').nth(5)); await espera(2600);
  await rotulo('DIAGNÓSTICO', 'TFOVIS 14U: evidencia histórica de la dificultad de amortización.'); await nav(2); await espera(3000);
  await rotulo('DIAGNÓSTICO', 'CNSF: otra fuente para analizar atrasos y siniestros.'); await tab('CNSF'); await espera(2800);
  await rotulo('CARTERA', 'Identificamos los segmentos que requieren atención.'); await nav(3); await espera(2800);
  await rotulo('CARTERA', 'Profundizamos en los trabajadores activos.'); await clic(p.locator('#page .chartpick', { hasText: 'Activo' }).first()); await espera(2600);
  await rotulo('CARTERA', 'Cambiamos el desglose a territorio.'); await apuntar(p.locator('#segment')); await p.selectOption('#segment', 'territorio'); await espera(2800);
  await rotulo('ALERTA TEMPRANA', 'Comparamos cuatro modelos y una regla de referencia.'); await nav(4); await espera(3200);
  await rotulo('REESTRUCTURACIÓN', 'Evaluamos la conversión preventiva y sus consecuencias.'); await nav(5); await espera(3000);
  await rotulo('REESTRUCTURACIÓN', 'Identificamos qué grupos quedan fuera de los apoyos.'); await tab('Cobertura'); await espera(2800);
  await rotulo('REESTRUCTURACIÓN', 'Comparamos alternativas bajo distintos niveles de inflación.'); await tab('Escenarios'); await espera(2800);
  await rotulo('REESTRUCTURACIÓN', 'Ajustamos un límite de costo ilustrativo, no un presupuesto aprobado.'); await tab('Explorador'); await espera(600);
  const rango = p.locator('#page input[type=range]').first();
  if (await rango.count()) {
    await apuntar(rango);
    const [mn, mx, v0] = await rango.evaluate(r => [Number(r.min), Number(r.max), Number(r.value)]);
    for (let k = 1; k <= 6; k++) {
      await rango.evaluate((r, v) => { r.value = v; r.dispatchEvent(new Event('input', { bubbles: true })); r.dispatchEvent(new Event('change', { bubbles: true })); }, v0 + (mx - v0) * k / 10);
      await espera(250);
    }
  }
  await espera(2000);
  await rotulo('DECISIÓN', 'Volvemos al panorama general para decidir cómo intervenir.'); await nav(0); await espera(600); await barra('Pensionado'); await espera(2200);
  await rotulo('DECISIÓN', 'Exportamos los datos agregados de la vista, sin datos personales.'); await apuntar(p.locator('button', { hasText: 'Exportar CSV' })); await espera(2600);
  await rotulo('LA BATICUENTA', 'Priorizar, anticipar y evaluar · estimaciones del modelo.'); await clic(p.locator('button', { hasText: 'Restablecer' })); await espera(3200);
  const t1 = Date.now();

  await ctx.close(); await b.close();
  const crudo = fs.readdirSync(`dcrudo_${TEMA}`).filter(f => f.endsWith('.webm')).map(f => `dcrudo_${TEMA}/${f}`)[0];
  fs.writeFileSync(`dtiempos_${TEMA}.json`, JSON.stringify({ crudo, inicio: (t0 - t_ctx) / 1000, duracion: (t1 - t0) / 1000 }));
  console.log(TEMA, crudo, ((t0 - t_ctx) / 1000).toFixed(2), ((t1 - t0) / 1000).toFixed(1));
})();
