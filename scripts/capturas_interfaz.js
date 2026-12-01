// Capturas del dashboard (Producto 4) y de la página «Mi crédito» del asistente, para el documento.
//
// Requisitos: Node.js con Playwright y Chromium (npm i playwright && npx playwright install chromium).
// Uso, desde la raíz del repositorio y con el asistente corriendo en otra terminal:
//     python -m uvicorn asistente.app:app --port 8001
//     node scripts/capturas_interfaz.js            (o: node scripts/capturas_interfaz.js http://127.0.0.1:8001)
// Las imágenes quedan en figures/capturas/ a doble resolución (para que se vean nítidas impresas).
// Las capturas del chat no necesitan el modelo de lenguaje: la pregunta de ejemplo la resuelve el cálculo del proyecto.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const RAIZ = path.resolve(__dirname, '..');
const SALIDA = path.join(RAIZ, 'figures', 'capturas');
const URL_ASISTENTE = process.argv[2] || 'http://127.0.0.1:8001';
fs.mkdirSync(SALIDA, { recursive: true });
const ruta = n => path.join(SALIDA, n);

(async () => {
  const b = await chromium.launch();
  const errores = [];

  // ---- Dashboard: las seis pantallas, al tamaño de una proyección (1366 × 768)
  const d = await b.newPage({ viewport: { width: 1366, height: 768 }, deviceScaleFactor: 2 });
  d.on('pageerror', e => errores.push('dashboard: ' + e.message));
  await d.goto('file://' + path.join(RAIZ, 'dashboard', 'index.html'));
  await d.waitForTimeout(800);
  const nombres = ['resumen_ejecutivo', 'contexto_economico', 'diagnostico_hipotecario', 'estado_de_la_cartera', 'alerta_temprana', 'reestructuracion_e_impacto'];
  const n = await d.locator('#nav > *').count();
  for (let i = 0; i < n; i++) {
    await d.locator('#nav > *').nth(i).click();
    await d.waitForTimeout(900);                     // deja terminar las animaciones
    await d.screenshot({ path: ruta(`dashboard_${i + 1}_${nombres[i] || 'pantalla'}.png`) });
  }

  // ---- «Mi crédito» (página del asistente)
  const p = await b.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 });
  p.on('pageerror', e => errores.push('asistente: ' + e.message));
  await p.goto(URL_ASISTENTE + '/');
  await p.waitForTimeout(800);
  await p.screenshot({ path: ruta('micredito_1_inicio.jpg') });

  await p.evaluate(() => ir('solicitar'));
  await p.click('#ej-sol');
  await p.waitForSelector('#out-sol .resumen');
  await p.waitForTimeout(600);
  await p.locator('#out-sol').screenshot({ path: ruta('micredito_2_voy_a_pedir_resultado.jpg') });

  await p.evaluate(() => { ir('tengo'); window.scrollTo(0, 0); });
  await p.waitForTimeout(300);
  await p.screenshot({ path: ruta('micredito_3_ya_tengo_formulario.jpg') });
  await p.click('#ej-pens');
  await p.waitForSelector('#out-tengo .resumen');
  await p.waitForTimeout(800);
  await p.locator('#out-tengo').screenshot({ path: ruta('micredito_4_ya_tengo_resultado_pensionado.jpg') });

  await p.evaluate(() => ir('asistente'));
  await p.fill('#q', 'Tengo un crédito desde 2012, me prestaron 500,000, mi sueldo era 10,000 cuando lo pedí y hoy gano 21,000, sigo trabajando. ¿Qué ha pasado con mi crédito?');
  await p.click('#send');
  await p.waitForFunction(() => document.querySelectorAll('#messages .msg.bot').length >= 2 && !document.querySelector('#messages').innerText.includes('Buscando en las fuentes'), null, { timeout: 30000 });
  await p.waitForTimeout(400);
  await p.evaluate(() => { document.querySelector('#messages').scrollTop = 0; window.scrollTo(0, 0); });
  await p.screenshot({ path: ruta('micredito_5_asistente.jpg') });

  await b.close();
  if (errores.length) { console.error('Errores en la página:', errores); process.exit(1); }
  console.log('Capturas en', SALIDA);
})();
