'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = t => String(t).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const mx = n => '$' + Math.round(n).toLocaleString('es-MX');
const mxk = n => n >= 1e6 ? '$' + (n / 1e6).toFixed(1) + ' M' : n >= 1e3 ? '$' + Math.round(n / 1e3) + ' mil' : '$' + Math.round(n);

let caso = null;               // último caso calculado: { entrada, datos }
let REF = null;

async function api(ruta, cuerpo) {
  const r = await fetch(ruta, {
    method: cuerpo ? 'POST' : 'GET',
    headers: {'Content-Type': 'application/json', 'X-PP801': '1'},
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  });
  let data = null;
  try { data = await r.json(); } catch (e) { /* respuesta sin JSON */ }
  if (!r.ok) {
    const det = data && data.detail;
    const msg = typeof det === 'string' ? det
      : Array.isArray(det) ? 'Revisa los datos: ' + det.map(d => (d.loc || []).slice(-1)[0] + ' ' + d.msg).join('; ')
      : 'Error ' + r.status;
    throw new Error(msg);
  }
  return data;
}

// ---------------------------------------------------------------- navegación
function ir(vista) {
  $$('.view').forEach(v => v.hidden = v.id !== 'view-' + vista);
  $$('.nav button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === vista)));
  window.scrollTo({top: 0});
}
$$('.nav button').forEach(b => b.addEventListener('click', () => ir(b.dataset.view)));
$$('[data-go]').forEach(b => b.addEventListener('click', () => ir(b.dataset.go)));

// ---------------------------------------------------------------- gráficas (SVG)
// Los colores salen de variables CSS (tema-claro.css), así la gráfica cambia con el tema sin recalcularse.
const COLOR = {uma: 'var(--g-uma)', banda: 'var(--g-banda)', pesos: 'var(--g-pesos)', nomina: 'var(--g-nomina)'};
const pct = x => (x * 100).toFixed(1) + ' %';

// Una sola gráfica por sección: la UMA como franja entre su subida mínima y máxima (2017-2026), su promedio como línea,
// el crédito en pesos y, si aplica, el 30 % del ingreso. Así no hay que descifrar cinco líneas de colores.
function banda(r, campo, {extra = null, refs = [], etiquetaExtra = ''} = {}) {
  const W = 720, H = 300, m = {l: 62, r: 14, t: 12, b: 30};
  const pts = (obj) => obj.puntos.map(q => ({x: q.anio, y: q[campo]})).filter(q => q.y !== null);
  const lo = pts(r.uma.bajo), hi = pts(r.uma.alto), md = pts(r.uma.medio), ps = pts(r.pesos);
  const ex = extra ? r.pesos.puntos.filter(q => q.anio > 0).map(q => ({x: q.anio, y: q[extra]})) : [];
  const xmax = Math.max(...md.map(q => q.x));
  const ys = [...lo, ...hi, ...md, ...ps, ...ex].map(q => q.y).concat(refs.map(q => q.y));
  const ymax = Math.max(...ys) * 1.08;
  const X = x => m.l + (x / xmax) * (W - m.l - m.r), Y = y => H - m.b - (y / ymax) * (H - m.t - m.b);
  const linea = (arr) => arr.map((q, i) => (i ? 'L' : 'M') + X(q.x).toFixed(1) + ' ' + Y(q.y).toFixed(1)).join(' ');
  let g = '';
  for (let i = 0; i <= 4; i++) { const v = ymax * i / 4; g += `<line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${m.l - 8}" y="${Y(v) + 4}" text-anchor="end">${mxk(v)}</text>`; }
  const paso = Math.max(1, Math.ceil(xmax / 8));
  for (let x = 0; x <= xmax; x += paso) g += `<text x="${X(x)}" y="${H - 10}" text-anchor="middle">${x}</text>`;
  g += `<text x="${W - m.r}" y="${H - 1}" text-anchor="end">años</text>`;
  const arriba = lo.map((q, i) => ({x: q.x, y: Math.max(q.y, hi[i] ? hi[i].y : q.y)}));
  const abajo = lo.map((q, i) => ({x: q.x, y: Math.min(q.y, hi[i] ? hi[i].y : q.y)}));
  g += `<path d="${linea(arriba)} ${abajo.slice().reverse().map(q => 'L' + X(q.x).toFixed(1) + ' ' + Y(q.y).toFixed(1)).join(' ')} Z" style="fill:${COLOR.banda}" stroke="none"/>`;
  refs.forEach(q => { g += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(q.y)}" y2="${Y(q.y)}" style="stroke:${COLOR.nomina}" stroke-dasharray="5 4"/><text x="${W - m.r - 4}" y="${Y(q.y) - 5}" text-anchor="end">${esc(q.label)}</text>`; });
  if (ex.length) g += `<path d="${linea(ex)}" fill="none" style="stroke:${COLOR.nomina}" stroke-width="1.8" stroke-dasharray="6 4"/>`;
  g += `<path d="${linea(ps)}" fill="none" style="stroke:${COLOR.pesos}" stroke-width="3" stroke-linejoin="round"/>`;
  g += `<path d="${linea(md)}" fill="none" style="stroke:${COLOR.uma}" stroke-width="2.6" stroke-linejoin="round"/>`;
  const ley = [`<span><i style="background:${COLOR.banda};outline:1px solid ${COLOR.uma}"></i>En UMA: entre lo mínimo y lo máximo que ha subido</span>`,
    `<span><i style="background:${COLOR.uma}"></i>En UMA, si sube como en promedio</span>`, `<span><i style="background:${COLOR.pesos}"></i>En pesos</span>`]
    .concat(ex.length ? [`<span><i class="punteada"></i>${esc(etiquetaExtra)}</span>`] : []).join('');
  return `<div class="lg">${ley}</div><div class="chart-box"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gráfica: crédito en UMA contra crédito en pesos">${g}</svg></div>`;
}

function graficaPago(r) {
  const ing = r.ingreso_nombre || 'sueldo';
  const t = `En UMA tu pago empieza en ${mx(r.uma.medio.pago_inicial)} y podría llegar a entre ${mx(r.uma.bajo.pago_final)} y ${mx(r.uma.alto.pago_final)} al mes; en pesos se queda en ${mx(r.pesos.pago_inicial)}.`;
  return `<div class="panel block"><h3>${esc(t)}</h3><p class="hint">Tu pago mensual cada año. La línea punteada es el 30 % de tu ${ing}: si tu pago la rebasa, tu descuento ya no alcanza y la diferencia se vuelve adeudo.</p>${banda(r, 'pago', {extra: 'tope_nomina', etiquetaExtra: '30 % de tu ' + ing})}</div>`;
}

function graficaSaldo(r, ref) {
  const alto = r.uma.alto, hoy = r.monto;
  const t = alto.saldo_maximo > hoy * 1.001
    ? `Si la UMA sube mucho, lo que debes podría subir hasta ${mx(alto.saldo_maximo)} antes de empezar a bajar; en pesos baja desde hoy.`
    : `Lo que debes baja en las dos opciones; en UMA baja más lento si la UMA sube mucho.`;
  return `<div class="panel block"><h3>${esc(t)}</h3><p class="hint">Lo que debes cada año, en pesos de ese año, a partir de tu saldo de hoy.</p>${banda(r, 'saldo', {refs: ref})}</div>`;
}

function resumenHTML(r) {
  return `<div class="panel block resumen"><h3>En pocas palabras</h3><p>${esc(r.resumen)}</p>${r.alerta_pesos ? `<p class="alerta">${esc(r.alerta_pesos)}</p>` : ''}</div>`;
}

function detalleHTML(titulo, cuerpo, abierto = false) {
  return `<details class="panel block detalle"${abierto ? ' open' : ''}><summary>${esc(titulo)}</summary>${cuerpo}</details>`;
}

function botonPregunta() {
  return `<div class="ask-case"><button type="button" class="btn primary" data-preguntar>Preguntar al asistente sobre mi caso</button></div>`;
}

function tablaTotales(r, conMonto) {
  const filas = r.totales.map(f => `<tr class="${f.clave === 'pesos' ? 'hit' : ''}"><td>${esc(f.opcion)}</td>${conMonto ? `<td>${mx(f.monto)}</td>` : ''}<td>${mx(f.pago_inicial)}</td><td>${mx(f.pago_final)}</td><td><strong>${mx(f.total_pagado)}</strong></td>${conMonto ? `<td>${mx(f.saldo_maximo)}</td>` : ''}</tr>`).join('');
  return `<div class="tabla-scroll"><table class="mini-table"><tr><th>Opción</th>${conMonto ? '<th>Te prestan</th>' : ''}<th>Pago al inicio</th><th>Pago al final</th><th>Total que pagas</th>${conMonto ? '<th>Saldo más alto</th>' : ''}</tr>${filas}</table></div>`;
}

const lista = textos => textos.map(t => `<p>${esc(t)}</p>`).join('');

// ---------------------------------------------------------------- Ya tengo un crédito
function renderTengo(r, amort = null, datos = {}) {
  const d = r.diagnostico, e = r.elegibilidad;
  const cls = {'Sano': 'sano', 'Ilusión de pago': 'ilusion', 'Deteriorado': 'deteriorado'}[d.estado];
  const estimado = amort && datos.modo === 'sencillo' ? '<p class="hint">Calculado con tus datos y supuestos (ver la tabla de tu crédito, abajo). Tu estado de cuenta manda.</p>' : '';
  let h = `<div class="panel block"><h3>Cómo está tu crédito hoy</h3><div class="diag"><span class="badge ${cls}">${esc(d.estado)}</span><p>${esc(d.regla)} Tu saldo equivale a ${(d.saldo_sobre_monto * 100).toFixed(0)} % de lo que te prestaron${d.meses_vencidos > 0.05 ? ' y tienes ' + d.meses_vencidos.toFixed(1) + ' mensualidades vencidas' : ''}.</p></div>${estimado}</div>`;
  h += `<div class="panel block"><h3>¿Calificas a la reestructura de UMA a pesos (2026)?</h3>
   <ul class="crit">${e.criterios.map(c => `<li class="${c.ok ? 'ok' : 'no'}">${c.ok ? '✓' : '✗'} ${esc(c.texto)}</li>`).join('')}</ul>
   <p><strong>${e.cumple ? 'Cumples los criterios publicados.' : 'Hoy no cumples todos los criterios publicados.'}</strong> ${e.cumple ? 'La tasa sería de 9 % fija, con pago fijo en pesos y sin actualización de la UMA.' : 'Si no cumples, esto no significa que no tengas opciones: pregunta al asistente.'}</p>
   ${e.cumple ? `<table class="mini-table"><tr><th>Grupo</th><th>Adeudo hasta</th><th>Pago inicial</th></tr>${REF.grupos.map(g => `<tr class="${e.grupo_orientativo && e.grupo_orientativo.grupo === g.grupo ? 'hit' : ''}"><td>${g.grupo}</td><td>${mx(g.adeudo_hasta)}</td><td>${mx(g.aporte_inicial)}</td></tr>`).join('')}</table>` : ''}
   <p class="hint">${esc(e.nota)}</p></div>`;
  h += resumenHTML(r);
  h += graficaSaldo(r, datos.monto_original ? [{y: Number(datos.monto_original), label: 'Lo que te prestaron'}] : []);
  h += detalleHTML('Ver cuánto pagarías en total y la explicación completa',
    `<p class="hint">Con tu saldo de hoy: si sigues en UMA, tu pago sube cada febrero; si pasaras a pesos, sería fijo. Escenarios de la UMA: aumento anual mínimo, promedio y máximo observado entre 2017 y 2026.</p>${tablaTotales(r, false)}<div class="explica">${lista(r.explicacion)}</div>`);
  if (amort) h += detalleHTML('Ver tu crédito año por año desde que empezó (tabla de amortización)', amortHTML(amort, datos));
  h += `<div class="panel block"><h3>Tu siguiente paso</h3><ol class="steps">
   <li>Entra a tu estado de cuenta en el portal oficial de FOVISSSTE: ahí se confirma si calificas.</li>
   <li>Actualiza tus datos de contacto (es un requisito).</li>
   <li>Si calificas, prepara el pago inicial de tu grupo y haz el trámite desde el portal.</li>
   <li>El trámite es gratuito y no hay intermediarios: nadie está autorizado a pedirte dinero por él.</li></ol>${botonPregunta()}</div>`;
  $('#out-tengo').innerHTML = h;
  if (amort) enlazarCSV(amort);
  $('#out-tengo').scrollIntoView({behavior: 'smooth', block: 'start'});
}

// ---------------------------------------------------------------- Voy a pedir un crédito
function renderSolicitar(r) {
  let h = `<div class="kpis two-up"><div class="panel kpi"><small>Con tu sueldo, en UMA te prestarían hasta</small><strong>${mx(r.monto_uma)}</strong><span>pago inicial ${mx(r.pago_max_inicial)}, que sube cada año${r.limitado_por_tope_uma ? ' · limitado por el tope de 520 UMA' : ''}</span></div>
   <div class="panel kpi"><small>Con tu sueldo, en pesos te prestarían hasta</small><strong>${mx(r.monto_pesos)}</strong><span>pago fijo ${mx(r.pago_max_inicial)}${r.limitado_por_tope_pesos ? ' · limitado por el tope de $1,405,090' : ''}</span></div></div>`;
  h += `<p class="hint" style="margin:-8px 0 14px">Las dos cifras están en pesos y son dos créditos distintos, no el mismo préstamo convertido. No incluyen tu Subcuenta de Vivienda, que se suma al monto.</p>`;
  h += resumenHTML(r);
  h += graficaPago(r);
  h += detalleHTML('¿Por qué en UMA te prestan más? Ver la tabla y la explicación completa',
    `<p>${esc(r.por_que_uma)}</p>${tablaTotales(r, true)}<p class="hint">Escenarios de la UMA: el aumento anual mínimo, promedio y máximo observado entre 2017 y 2026.</p><div class="explica">${lista(r.explicacion)}</div>`);
  h += `<div class="panel block"><h3>Tu siguiente paso</h3><ol class="steps">
   <li>Regístrate en Mi Portal FOVISSSTE y completa el taller.</li>
   <li>Elige el esquema (UMA solo en 2026; desde 2027, pesos) y tu entidad financiera.</li>
   <li>Consulta tu monto y la fecha en que estarán disponibles los recursos.</li>
   <li>Compara también FOVISSSTE para Todos con banco: tasa fija desde 9.50 % (Banorte) o 9.90 % (BBVA).</li></ol>${botonPregunta()}</div>`;
  $('#out-sol').innerHTML = h;
  $('#out-sol').scrollIntoView({behavior: 'smooth', block: 'start'});
}

// ---------------------------------------------------------------- formularios
function leer(form) {
  const o = {};
  new FormData(form).forEach((v, k) => {
    if (v === '') return;                       // campos opcionales vacíos: no se envían
    if (v === 'true') o[k] = true; else if (v === 'false') o[k] = false;
    else if (['situacion'].includes(k)) o[k] = v;
    else o[k] = Number(v);
  });
  return o;
}

async function enviar(form, ruta, entrada, errEl, render) {
  errEl.textContent = '';
  const btn = $('button[type=submit]', form); btn.disabled = true;
  try {
    const datos = leer(form);
    caso = {entrada, datos};
    const r = await api(ruta, datos);
    render(r);
    $('#caso-estado').textContent = 'Ya cargaste un caso: puedes preguntar «Explícame mi caso».';
  } catch (e) { errEl.textContent = e.message; caso = null; }
  finally { btn.disabled = false; }
}
$('#form-sol').addEventListener('submit', ev => { ev.preventDefault(); enviar(ev.target, '/api/solicitar', 'solicitar', $('#err-sol'), renderSolicitar); });

function poner(form, valores) {
  Object.entries(valores).forEach(([k, v]) => { const el = form.elements[k]; if (el) el.value = String(v); });
}
// ---- «Ya tengo un crédito»: dos modos y un solo resultado (diagnóstico, comparación y tabla de amortización)
function modo(m) {
  $$('.modo').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.modo === m)));
  $('#form-amort').hidden = m !== 'sencillo'; $('#form-tengo').hidden = m !== 'estado';
}
$$('.modo').forEach(b => b.addEventListener('click', () => modo(b.dataset.modo)));
$('#t-sit').addEventListener('change', ev => { $$('#form-tengo .t-pens').forEach(e => { e.hidden = ev.target.value !== 'pensionado'; }); });
const entre = (x, a, b) => Math.min(b, Math.max(a, x));

// Modo con estado de cuenta: diagnóstico con sus datos y, aparte, la tabla desde que empezó el crédito
$('#form-tengo').addEventListener('submit', async ev => {
  ev.preventDefault();
  const f = ev.target, err = $('#err-tengo'), btn = $('button[type=submit]', f);
  err.textContent = ''; btn.disabled = true;
  try {
    const datos = leer(f);
    const pens = datos.situacion === 'pensionado';
    const t = await api('/api/tengo', datos);
    caso = {entrada: 'tengo', datos};
    let a = null;
    try {
      a = await api('/api/amortizacion', {anio_inicio: entre(2026 - Math.round(datos.antiguedad_anios), 2007, 2026),
        plazo_anios: entre(Math.round(datos.antiguedad_anios + datos.meses_restantes / 12), 5, 30), tasa_real: datos.tasa_real,
        monto: datos.monto_original >= 50000 ? datos.monto_original : null, escenario: 'medio',
        sueldo: pens ? null : datos.sueldo, pension_hoy: pens ? datos.sueldo : null,
        pensionado_desde: pens ? (datos.pensionado_desde || 2026) : null});
      if (pens && !datos.pensionado_desde) a.supuestos.push('No dijiste desde qué año estás pensionado: la tabla lo toma como si fuera este año.');
    } catch (e2) { a = null; }       // la tabla es un complemento: si no se puede armar, se muestra lo demás
    renderTengo(t, a, {...datos, modo: 'estado'});
    $('#caso-estado').textContent = 'Ya cargaste un caso: puedes preguntar «Explícame mi caso».';
  } catch (e) { err.textContent = e.message; caso = null; }
  finally { btn.disabled = false; }
});

$('#ej-activo').addEventListener('click', () => {
  modo('sencillo');
  poner($('#form-amort'), {anio_inicio: 2012, monto: 500000, sueldo_inicial: 10000, situacion: 'activo', sueldo: 21000, pensionado_desde: '', pension_hoy: ''});
  $('#a-sit').dispatchEvent(new Event('change')); $('#form-amort').requestSubmit();
});
$('#ej-pens').addEventListener('click', () => {
  modo('sencillo');
  poner($('#form-amort'), {anio_inicio: 2011, monto: 450000, sueldo_inicial: '', situacion: 'pensionado', sueldo: '', pensionado_desde: 2021, pension_hoy: 8000});
  $('#a-sit').dispatchEvent(new Event('change')); $('#form-amort').requestSubmit();
});
$('#ej-sol').addEventListener('click', () => { poner($('#form-sol'), {sueldo: 30000, plazo_anios: 25, tasa_real: 4}); $('#form-sol').requestSubmit(); });

// ---------------------------------------------------------------- asistente
const PREGUNTAS = ['¿Qué es la ilusión de pago?', '¿Por qué mi deuda es mayor que lo que me prestaron?', '¿Quién califica a la reestructura?',
  '¿Cuánto cuesta el pago inicial de la reestructura?', '¿Me conviene pedir un crédito en UMA o en pesos?', '¿Los créditos nuevos serán en pesos en 2027?',
  '¿Puede un pensionado entrar a la reestructura?', '¿Me cobran por el trámite?', '¿Qué porcentaje de créditos de la CDMX está deteriorado?', 'Explícame mi caso'];
const quick = $('#quick');
PREGUNTAS.forEach(p => { const b = document.createElement('button'); b.type = 'button'; b.className = 'chip'; b.textContent = p; b.addEventListener('click', () => preguntar(p)); quick.appendChild(b); });

function mensaje(texto, tipo, extra) {
  const m = document.createElement('div'); m.className = 'msg ' + tipo;
  const p = document.createElement('div'); p.textContent = texto; m.appendChild(p);
  if (extra && extra.fuentes && extra.fuentes.length) {
    const d = document.createElement('details'); d.className = 'src'; d.innerHTML = '<summary>Fuentes consultadas</summary>' + extra.fuentes.map(f => `<div><strong>${esc(f.title)}</strong> — ${esc(f.detail)}</div>`).join('');
    m.appendChild(d);
  }
  if (extra && extra.modo) { const s = document.createElement('small'); s.className = 'mode'; s.textContent = extra.modo; m.appendChild(s); }
  const box = $('#messages'); box.appendChild(m); box.scrollTop = box.scrollHeight; return m;
}

let ocupado = false;
const historial = [];   // últimos turnos, para que el asistente entienda preguntas como «¿y en pesos?»
async function preguntar(texto) {
  texto = texto.trim(); if (!texto || ocupado) return;
  ocupado = true; $('#send').disabled = true;
  mensaje(texto, 'user');
  const espera = mensaje('Buscando en las fuentes…', 'bot');
  try {
    const r = await api('/api/preguntar', {texto, caso, historial: historial.slice(-6)});
    espera.remove(); mensaje(r.respuesta, 'bot', r); leerEnVoz(r.respuesta);
    historial.push({rol: 'user', texto}, {rol: 'bot', texto: r.respuesta});
  } catch (e) { espera.remove(); mensaje(e.message, 'bot err'); }
  finally { ocupado = false; $('#send').disabled = false; }
}
$('#chat-form').addEventListener('submit', ev => { ev.preventDefault(); const q = $('#q'); const t = q.value; q.value = ''; preguntar(t); });
document.addEventListener('click', ev => {
  if (ev.target.matches('[data-preguntar]')) { ir('asistente'); preguntar('Explícame mi caso'); }
});

// ---------------------------------------------------------------- voz (reconocimiento y lectura, con el navegador)
(function () {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const mic = $('#mic');
  if (SR) {
    mic.hidden = false; $('#voz-nota').hidden = false;
    let rec = null, escuchando = false;
    mic.addEventListener('click', () => {
      if (escuchando && rec) { rec.stop(); return; }
      rec = new SR(); rec.lang = 'es-MX'; rec.interimResults = true; rec.maxAlternatives = 1; rec.continuous = false;
      rec.onstart = () => { escuchando = true; mic.textContent = '⏹'; mic.title = 'Detener'; $('#q').placeholder = 'Escuchando… habla ahora'; };
      rec.onresult = ev => { $('#q').value = [...ev.results].map(r => r[0].transcript).join(' '); };
      rec.onerror = ev => { const m = {'not-allowed': 'El navegador no tiene permiso para usar el micrófono.', 'no-speech': 'No te escuché. Intenta de nuevo.', 'audio-capture': 'No se encontró un micrófono.', 'network': 'No hubo conexión con el servicio de voz del navegador.'}[ev.error]; if (m) mensaje(m, 'bot err'); };
      rec.onend = () => {
        escuchando = false; mic.textContent = '🎤'; mic.title = 'Hablar'; $('#q').placeholder = 'Escribe o habla tu pregunta…';
        const t = $('#q').value.trim(); if (t) { $('#q').value = ''; preguntar(t); }
      };
      try { rec.start(); } catch (e) { /* ya estaba escuchando */ }
    });
  }
  if ('speechSynthesis' in window) $('#voz-opt').hidden = false;
})();

function leerEnVoz(texto) {
  if (!$('#leer') || !$('#leer').checked || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(texto.replace(/\[\d+\]/g, ''));
  u.lang = 'es-MX'; u.rate = 1;
  const v = window.speechSynthesis.getVoices().find(x => x.lang && x.lang.startsWith('es'));
  if (v) u.voice = v;
  window.speechSynthesis.speak(u);
}

// ---------------------------------------------------------------- arranque
(async function () {
  try { REF = await api('/api/referencias'); } catch (e) { console.error(e); }
  try {
    const e = await api('/api/estado');
    $('#chat-sub').textContent = 'Asistente para acreditados';
    if (!e.local) $('#datos-modo').textContent = 'No se guardan en una base de datos. El asistente está usando un modelo en la nube (' + e.proveedor + '): tus preguntas salen de esta computadora.';
    if (e.local) {
      $('#privacidad').innerHTML = '<strong>Tus preguntas escritas no salen de esta computadora.</strong> Aun así, no escribas tu nombre, RFC, CURP ni número de crédito.' + ($('#mic').hidden ? '' : ' Si usas el micrófono, tu voz sí sale: la procesa el navegador.');
    }
    if (e.clave === 'FALTA') { const b = $('#banner'); b.style.display = 'block'; b.textContent = 'El asistente aún no tiene la clave de ' + e.proveedor + '. Pégala en asistente/.env y reinicia el servidor.'; }
  } catch (e) { /* sin estado */ }
})();

// Atajos para la demostración: /#tengo-activo, /#tengo-pensionado, /#solicitar, /#asistente
(function () {
  const h = location.hash.slice(1);
  const acc = {'tengo-activo': ['tengo', '#ej-activo'], 'tengo-pensionado': ['tengo', '#ej-pens'], 'solicitar': ['solicitar', '#ej-sol']}[h];
  if (acc) setTimeout(() => { ir(acc[0]); $(acc[1]).click(); }, 400);
  else if (h === 'asistente') ir('asistente');
})();


// ---------------------------------------------------------------- Tabla de amortización (dentro del resultado)
function amortHTML(r, f0 = {}) {
  const hoy = r.hoy, sobre = r.saldo_hoy - r.monto;
  const exc = hoy.pago - hoy.pago_requerido;
  const veredicto = sobre > 0
    ? `Llevas ${mx(r.pagado_hoy)} pagados y aún debes ${mx(r.saldo_hoy)}: ${mx(sobre)} MÁS de lo que te prestaron. Esto es la ilusión de pago: cada febrero la UMA sube tu saldo y al inicio casi todo el pago se va a intereses.`
    : `Llevas ${mx(r.pagado_hoy)} pagados y debes ${mx(r.saldo_hoy)}: ${mx(-sobre)} menos de lo que te prestaron.`;
  const lineaExc = exc > 0
    ? `Hoy te retienen ${mx(hoy.pago)} y la mensualidad necesaria para terminar en ${r.plazo_anios} años es ${mx(hoy.pago_requerido)}: pagas ${mx(exc)} de más al mes, y ese excedente (si se abona a capital) adelanta tu liquidación.`
    : `Hoy te retienen ${mx(hoy.pago)} y se necesitarían ${mx(hoy.pago_requerido)}: faltan ${mx(-exc)} al mes y esa diferencia se vuelve adeudo.`;
  // Solo hasta el último año del plazo: lo que sigue no es parte del contrato
  const ultimo = r.anio_inicio + r.plazo_anios - 1;
  const enPlazo = r.anual.filter(a => a.anio <= ultimo);
  const cierre = enPlazo[enPlazo.length - 1];
  const fin = r.liquida_en_meses && r.liquida_en_meses <= r.plazo_anios * 12
    ? `Con este ritmo terminarías de pagar en ${r.anio_inicio + Math.floor((r.liquida_en_meses - 1) / 12)}.`
    : `Al terminar tu plazo, en ${ultimo}, todavía deberías unos ${mx(cierre ? cierre.saldo_fin : r.saldo_final)}.`;
  const anual = enPlazo.map(a => `<tr class="${a.anio === 2026 ? 'hit' : ''}"><td>${a.anio}${a.anio > 2026 ? ' (proy.)' : ''}</td><td>${mx(a.pago_mensual_fin)}</td><td>${mx(a.requerido_fin)}</td><td>${mx(a.intereses)}</td><td>${mx(a.actualizacion_uma)}</td><td>${mx(a.saldo_fin)}</td><td>${a.meses_vencidos_fin >= 0.05 ? a.meses_vencidos_fin.toFixed(1) : '—'}</td></tr>`).join('');
  const meses = r.filas.filter(f => f.anio <= ultimo).map(f => `<tr class="${f.proyectado ? 'proy' : ''}"><td>${f.mes}</td><td>${f.anio}</td><td>${mx(f.sueldo)}</td><td>${mx(f.pago)}</td><td>${mx(f.interes)}</td><td>${mx(f.actualizacion_uma)}</td><td>${mx(f.capital)}</td><td>${mx(f.saldo)}</td></tr>`).join('');
  return `<p>Te prestaron ${mx(r.monto)}${r.monto_estimado ? ' (estimado)' : ''}; tu sueldo de ${r.anio_inicio} era ≈${mx(r.sueldo_inicial)}${r.sueldo_inicial_estimado || !f0.sueldo_inicial ? ' (estimado)' : ''}${r.pensionado_desde ? '; te pensionaste en ' + r.pensionado_desde + ' y hoy recibes ≈' + mx(r.pension_hoy) : '; hoy ganas ≈' + mx(r.sueldo_hoy)}.</p>
   <p><strong>${esc(veredicto)}</strong></p><p>${esc(lineaExc)} ${esc(fin)}</p>
   <div class="explica"><h4>Qué está pasando en esta tabla</h4>${r.explicacion.map(t => `<p>${esc(t)}</p>`).join('')}</div>
   <div class="tabla-scroll"><table class="mini-table"><tr><th>Año</th><th>Te retienen al mes</th><th>Se necesita al mes</th><th>Intereses del año</th><th>Sube por UMA</th><th>Saldo a fin de año</th><th>Mensualidades vencidas</th></tr>${anual}</table></div>
   <details><summary>Ver mes por mes (${r.filas.filter(f => f.anio <= ultimo).length} meses)</summary><div class="tabla-scroll alta"><table class="mini-table"><tr><th>Mes</th><th>Año</th><th>Ingreso</th><th>Pago</th><th>Interés</th><th>Actualiz. UMA</th><th>Capital</th><th>Saldo</th></tr>${meses}</table></div></details>
   <button type="button" class="btn" id="csv-amort">Descargar tabla (CSV)</button>
   <div class="hint"><strong>Supuestos:</strong><ul>${r.supuestos.map(t => `<li>${esc(t)}</li>`).join('')}<li>UMA real hasta 2026 y después el escenario elegido. Es una estimación: tu estado de cuenta manda.</li></ul></div>`;
}

function enlazarCSV(r) {
  const b = $('#csv-amort'); if (!b) return;
  b.onclick = () => {
    const cab = 'mes,anio,situacion,ingreso,pago,pago_requerido,interes,actualizacion_uma,capital,saldo,meses_vencidos\n';
    const cuerpo = r.filas.map(f => [f.mes, f.anio, f.situacion, f.sueldo, f.pago, f.pago_requerido, f.interes, f.actualizacion_uma, f.capital, f.saldo, f.meses_vencidos].join(',')).join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([cab + cuerpo], {type: 'text/csv'}));
    a.download = 'tabla_amortizacion.csv'; a.click(); URL.revokeObjectURL(a.href);
  };
}
$('#a-sit').addEventListener('change', ev => {
  const pens = ev.target.value === 'pensionado';
  document.querySelectorAll('#form-amort .si-pens').forEach(e => { e.hidden = !pens; });
  document.querySelectorAll('#form-amort .si-activo').forEach(e => { e.hidden = pens; });
});
$('#form-amort').addEventListener('submit', async ev => {
  ev.preventDefault();
  const f = ev.target, err = $('#err-amort'), btn = f.querySelector('button[type=submit]');
  err.textContent = ''; btn.disabled = true;
  try {
    const v = n => f.elements[n].value;
    const num = n => v(n) ? Number(v(n)) : null;
    const pens = v('situacion') === 'pensionado';
    const cuerpo = {anio_inicio: Number(v('anio_inicio')), plazo_anios: Number(v('plazo_anios')), tasa_real: Number(v('tasa_real')),
      escenario: v('escenario'), monto: num('monto'), sueldo_inicial: num('sueldo_inicial'),
      sueldo: pens ? null : num('sueldo'), pensionado_desde: pens ? num('pensionado_desde') : null, pension_hoy: pens ? num('pension_hoy') : null};
    if (!pens && !cuerpo.sueldo) throw new Error('Escribe tu sueldo básico de hoy (o elige «Ya me pensioné»).');
    if (pens && !(cuerpo.pension_hoy && cuerpo.pensionado_desde)) throw new Error('Escribe el año en que te pensionaste y tu pensión de hoy.');
    const a = await api('/api/amortizacion', cuerpo);
    if (a.saldo_hoy < 10000) {                     // ya casi liquidado: solo la tabla
      $('#out-tengo').innerHTML = detalleHTML('Tu crédito desde que empezó (tabla de amortización)', amortHTML(a, cuerpo), true); enlazarCSV(a); return;
    }
    const datos = {saldo: Math.round(a.saldo_hoy), monto_original: Math.round(a.monto), tasa_real: cuerpo.tasa_real,
      meses_restantes: entre(cuerpo.plazo_anios * 12 - a.meses_hoy, 12, 360), obligacion: Math.max(500, Math.round(a.hoy.pago_requerido)),
      adeudo: Math.round(a.hoy.adeudo || 0), sueldo: Math.max(1000, Math.round(a.ingreso_hoy)), situacion: pens ? 'pensionado' : 'activo',
      antiguedad_anios: entre(2026 - cuerpo.anio_inicio, 0, 30), pago_por_nomina_ultimo_anio: !pens, tasa_pesos: 9,
      crec_sueldo: a.crec_sueldo_real != null ? entre(a.crec_sueldo_real * 100, 0, 15) : 6.4};
    const t = await api('/api/tengo', datos);
    caso = {entrada: 'tengo', datos};
    renderTengo(t, a, {...cuerpo, monto_original: a.monto, modo: 'sencillo'});
    $('#caso-estado').textContent = 'Ya cargaste un caso: puedes preguntar «Explícame mi caso».';
  } catch (e) { err.textContent = e.message; }
  finally { btn.disabled = false; }
});

// ---------------------------------------------------------------- tema claro / oscuro (para proyectar con luz ambiental)
function aplicarTema(t) {
  if (t !== 'claro') t = 'oscuro';
  document.documentElement.dataset.tema = t;
  const b = $('#tema'); if (b) b.textContent = t === 'claro' ? '◐ Tema oscuro' : '◐ Tema claro';
  try { localStorage.setItem('baticuenta-tema', t); } catch (e) { /* sin almacenamiento: solo esta sesión */ }
}
(function () {
  let t = 'oscuro';
  try { t = localStorage.getItem('baticuenta-tema') || 'oscuro'; } catch (e) { /* sin almacenamiento */ }
  aplicarTema(t);
  const b = $('#tema');
  if (b) b.addEventListener('click', () => aplicarTema(document.documentElement.dataset.tema === 'claro' ? 'oscuro' : 'claro'));
})();
