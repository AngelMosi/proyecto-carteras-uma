// Uso (desde scripts/videos_presentacion/, con el asistente en el puerto 8001 y replay_ollama.py en el 11434):
//   python -m uvicorn asistente.app:app --port 8001          (desde la raíz del repositorio)
//   python replay_ollama.py ../../asistente/evaluacion/resultados/2026-12-01_0128_nemotron-3.5-bolt-e4b-artemis-q4-k-xl_1h_gpu.csv
//   node grabar_asistente.js claro      y      node grabar_asistente.js oscuro
// Después: ffmpeg -ss <inicio> -i crudo_<tema>/*.webm -t <duracion> -c:v libx264 -crf 28 asistente_<tema>.mp4 (inicio y duración en tiempos_<tema>.json).
// Graba la demostración del asistente («Mi crédito») en un tema: node grabar.js claro|oscuro
const { chromium } = require('playwright');
const fs = require('fs');
const TEMA = process.argv[2] || 'oscuro';
const URL = 'http://127.0.0.1:8001/';
const W = 1440, H = 810;   // en la diapositiva el video se ve a unos 1100 px: así el texto queda más grande
const espera = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: `crudo_${TEMA}`, size: { width: W, height: H } } });
  const t_ctx = Date.now();
  const p = await ctx.newPage();
  await p.addInitScript(t => { try { localStorage.setItem('baticuenta-tema', t); } catch (e) {} }, TEMA);
  await p.goto(URL); await p.waitForTimeout(1200);

  // Rótulo inferior y cursor visibles en el video
  await p.evaluate(tema => {
    const claro = tema === 'claro';
    const bar = document.createElement('div'); bar.id = 'rotulo';
    bar.style.cssText = `position:fixed;left:0;right:0;bottom:0;height:60px;z-index:99999;display:flex;align-items:center;gap:18px;padding:0 26px;font:500 20px "Segoe UI",Arial,sans-serif;`
      + (claro ? 'background:#FFFFFF;color:#0F1C2B;border-top:4px solid #F2B705;box-shadow:0 -4px 14px rgba(15,28,43,.12)' : 'background:#0B1222;color:#E8EEF5;border-top:4px solid #F5CC54');
    bar.innerHTML = `<b id="r-et" style="letter-spacing:3px;font-weight:800;color:${claro ? '#8A5D00' : '#F5CC54'}"></b><span id="r-tx"></span>`;
    document.body.appendChild(bar);
    const c = document.createElement('div'); c.id = 'cursor';
    c.style.cssText = 'position:fixed;left:720px;top:405px;width:26px;height:26px;z-index:100000;pointer-events:none;transition:left .65s ease,top .65s ease';
    c.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M3 2l7 19 2.6-7.6L20 11z" fill="#fff" stroke="#111" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.appendChild(c);
    document.body.style.paddingBottom = '72px';
  }, TEMA);
  const rotulo = (et, tx) => p.evaluate(([a, b_]) => { document.getElementById('r-et').textContent = a; document.getElementById('r-tx').textContent = b_; }, [et, tx]);
  const apuntar = async sel => {
    const bb = await p.locator(sel).first().boundingBox();
    await p.evaluate(([x, y]) => { const c = document.getElementById('cursor'); c.style.left = x + 'px'; c.style.top = y + 'px'; }, [bb.x + bb.width / 2, bb.y + bb.height / 2]);
    await espera(750);
  };
  const clic = async sel => { await apuntar(sel); await p.click(sel); };
  const desplazar = async (sel, extra = -110) => {
    await p.evaluate(([s, e]) => { const el = document.querySelector(s); window.scrollTo({ top: el.getBoundingClientRect().top + scrollY + e, behavior: 'smooth' }); }, [sel, extra]);
    await espera(1200);
  };
  const preguntar = async (texto, ms) => {
    await clic('#q'); await p.type('#q', texto, { delay: 32 }); await espera(300); await clic('#send');
    await p.waitForFunction(() => !document.querySelector('#messages').innerText.includes('Buscando en las fuentes'), null, { timeout: 30000 });
    await p.evaluate(() => { const ms = document.querySelectorAll('#messages .msg'); const u = ms[ms.length - 2]; const box = document.querySelector('#messages'); box.scrollTo({ top: u.offsetTop - 12, behavior: 'smooth' }); });
    await espera(ms);
  };

  const t0 = Date.now();
  // 1 · Mi crédito
  await rotulo('MI CRÉDITO', 'La persona acreditada entra con su estado de cuenta o con datos básicos.');
  await espera(1200);
  await clic('.nav button[data-view="tengo"]'); await espera(1500);
  await clic('#ej-pens');
  await p.waitForSelector('#out-tengo .resumen'); await espera(600);
  // 2 · Diagnóstico
  await rotulo('DIAGNÓSTICO', 'El motor del proyecto calcula la situación del crédito y explica el resultado.');
  await desplazar('#out-tengo'); await espera(2600);
  await desplazar('#out-tengo .resumen'); await espera(2600);
  await desplazar('#out-tengo .chart-box', -150); await espera(3600);
  // 3 · Asistente con respuesta registrada
  await p.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' })); await espera(700);
  await rotulo('ASISTENTE', 'La persona escribe su duda en lenguaje natural.');
  await clic('.nav button[data-view="asistente"]'); await espera(1000);
  await rotulo('PRUEBA REGISTRADA', 'Respuesta real de Nemotron guardada en el repositorio (evaluación con GPU del 1 de diciembre); no es una consulta en vivo.');
  await preguntar('¿Qué es la ilusión de pago?', 6500);
  // 4 · Cálculo en vivo (sin modelo de lenguaje)
  await rotulo('CÁLCULO EN VIVO', 'El motor financiero calcula a partir de una pregunta escrita, sin modelo de lenguaje.');
  await preguntar('Debo 850,000 y pago 5,000 al mes, ¿cuánto tardo en liquidar?', 6500);
  // 5 · Control en vivo
  await rotulo('CONTROL EN VIVO', 'El asistente rechaza preguntas ajenas al tema sin llamar al modelo.');
  await preguntar('¿Cuál es la capital de Francia?', 4200);
  // 6 · Cierre
  await rotulo('LA BATICUENTA', 'Orientar a la persona acreditada para tomar decisiones informadas. No es asesoría financiera.');
  await clic('.nav button[data-view="avisos"]'); await espera(3500);
  const t1 = Date.now();

  await ctx.close(); await b.close();
  const crudo = fs.readdirSync(`crudo_${TEMA}`).filter(f => f.endsWith('.webm')).map(f => `crudo_${TEMA}/${f}`)[0];
  fs.writeFileSync(`tiempos_${TEMA}.json`, JSON.stringify({ crudo, inicio: (t0 - t_ctx) / 1000, duracion: (t1 - t0) / 1000 }));
  console.log(TEMA, crudo, ((t0 - t_ctx) / 1000).toFixed(2), ((t1 - t0) / 1000).toFixed(1));
})();
