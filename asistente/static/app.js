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
function lineas(series, {yFmt = mxk, refs = [], anios}) {
  const W = 720, H = 300, m = {l: 62, r: 14, t: 12, b: 30};
  const xs = anios, xmax = Math.max(...xs);
  const ys = series.flatMap(s => s.puntos.map(p => p.y)).concat(refs.map(r => r.y));
  const ymax = Math.max(...ys) * 1.08, ymin = 0;
  const X = x => m.l + (x / xmax) * (W - m.l - m.r), Y = y => H - m.b - ((y - ymin) / (ymax - ymin)) * (H - m.t - m.b);
  let g = '';
  for (let i = 0; i <= 4; i++) {
    const v = ymin + (ymax - ymin) * i / 4;
    g += `<line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${m.l - 8}" y="${Y(v) + 4}" text-anchor="end">${yFmt(v)}</text>`;
  }
  const paso = Math.max(1, Math.ceil(xmax / 8));
  for (let x = 0; x <= xmax; x += paso) g += `<text x="${X(x)}" y="${H - 10}" text-anchor="middle">${x}</text>`;
  g += `<text x="${W - m.r}" y="${H - 1}" text-anchor="end">años</text>`;
  refs.forEach(r => { g += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(r.y)}" y2="${Y(r.y)}" stroke="#9fb0c0" stroke-dasharray="5 4"/><text x="${W - m.r - 4}" y="${Y(r.y) - 5}" text-anchor="end">${esc(r.label)}</text>`; });
  series.forEach(s => {
    const d = s.puntos.map((p, i) => (i ? 'L' : 'M') + X(p.x).toFixed(1) + ' ' + Y(p.y).toFixed(1)).join(' ');
    g += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.ancho || 2.4}" ${s.dash ? 'stroke-dasharray="6 4"' : ''} stroke-linejoin="round"/>`;
  });
  const leyenda = series.map(s => `<span><i style="background:${s.color}"></i>${esc(s.nombre)}</span>`).join('');
  return `<div class="lg">${leyenda}</div><div class="chart-box"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gráfica de líneas">${g}</svg></div>`;
}

const COLOR = {bajo: '#72c8d4', medio: '#f5cc54', alto: '#ffa59e', pesos: '#8cdbac', nomina: '#9fb0c0'};
const NOMBRE = {bajo: 'UMA mínima', medio: 'UMA promedio', alto: 'UMA máxima'};
const pct = x => (x * 100).toFixed(2) + ' %';

function graficas(r, refSaldo) {
  const pts = (obj, campo) => obj.puntos.map(p => ({x: p.anio, y: p[campo]})).filter(p => p.y !== null);
  const anios = r.pesos.puntos.map(p => p.anio);
  const sSaldo = ['bajo', 'medio', 'alto'].map(k => ({nombre: NOMBRE[k] + ' (' + pct(r.uma[k].inflacion) + ' al año)', color: COLOR[k], puntos: pts(r.uma[k], 'saldo')}));
  sSaldo.push({nombre: 'Crédito en pesos', color: COLOR.pesos, puntos: pts(r.pesos, 'saldo'), ancho: 3});
  const sPago = ['bajo', 'medio', 'alto'].map(k => ({nombre: NOMBRE[k], color: COLOR[k], puntos: pts(r.uma[k], 'pago')}));
  sPago.push({nombre: 'Crédito en pesos (pago fijo)', color: COLOR.pesos, puntos: pts(r.pesos, 'pago'), ancho: 3});
  sPago.push({nombre: '30 % de tu sueldo', color: COLOR.nomina, dash: true, ancho: 1.8,
    puntos: r.pesos.puntos.filter(p => p.anio > 0).map(p => ({x: p.anio, y: p.tope_nomina}))});
  return `<div class="panel block"><h3>Tu saldo en el tiempo</h3><p class="hint">Lo que debes cada año, en pesos de ese año. En UMA depende de cuánto suba la UMA; en pesos sabes la trayectoria desde hoy.</p>${lineas(sSaldo, {anios, refs: refSaldo})}</div>
  <div class="panel block"><h3>Tu pago mensual cada año</h3><p class="hint">El descuento de nómina es el 30 % de tu sueldo (línea gris). Si tu pago pasa esa línea, la diferencia se vuelve adeudo.</p>${lineas(sPago, {anios})}</div>`;
}

function explicacion(r) {
  return `<div class="panel block explica"><h3>Qué significa</h3>${r.explicacion.map(t => `<p>${esc(t)}</p>`).join('')}</div>`;
}

function tablaTotales(r, conMonto) {
  const filas = r.totales.map(f => `<tr class="${f.clave === 'pesos' ? 'hit' : ''}"><td>${esc(f.opcion)}</td>${conMonto ? `<td>${mx(f.monto)}</td>` : ''}<td>${mx(f.pago_inicial)}</td><td>${mx(f.pago_final)}</td><td><strong>${mx(f.total_pagado)}</strong></td><td>${mx(f.saldo_maximo)}</td></tr>`).join('');
  return `<div class="tabla-scroll"><table class="mini-table"><tr><th>Opción</th>${conMonto ? '<th>Te prestan</th>' : ''}<th>Pago al inicio</th><th>Pago al final</th><th>Total que pagas</th><th>Saldo más alto</th></tr>${filas}</table></div>`;
}

function botonPregunta() {
  return `<div class="ask-case"><button type="button" class="btn primary" data-preguntar>Preguntar al asistente sobre mi caso</button></div>`;
}

// ---------------------------------------------------------------- Ya tengo un crédito
function renderTengo(r) {
  const d = r.diagnostico, e = r.elegibilidad;
  const cls = {'Sano': 'sano', 'Ilusión de pago': 'ilusion', 'Deteriorado': 'deteriorado'}[d.estado];
  let h = `<div class="panel block"><h3>Cómo está tu crédito hoy</h3><div class="diag"><span class="badge ${cls}">${esc(d.estado)}</span><p>${esc(d.regla)} Tu saldo equivale a ${(d.saldo_sobre_monto * 100).toFixed(0)} % de lo que te prestaron${d.meses_vencidos > 0 ? ' y tienes ' + d.meses_vencidos.toFixed(1) + ' mensualidades vencidas' : ''}.</p></div></div>`;
  h += `<div class="panel block"><h3>¿Calificas a la reestructura de UMA a pesos (2026)?</h3>
   <ul class="crit">${e.criterios.map(c => `<li class="${c.ok ? 'ok' : 'no'}">${c.ok ? '✓' : '✗'} ${esc(c.texto)}</li>`).join('')}</ul>
   <p><strong>${e.cumple ? 'Cumples los criterios publicados.' : 'Hoy no cumples todos los criterios publicados.'}</strong> ${e.cumple ? 'La tasa sería de 9 % fija, con pago fijo en pesos y sin actualización de la UMA.' : 'Si no cumples, esto no significa que no tengas opciones: pregunta al asistente.'}</p>
   ${e.cumple ? `<table class="mini-table"><tr><th>Grupo</th><th>Adeudo hasta</th><th>Pago inicial</th></tr>${REF.grupos.map(g => `<tr class="${e.grupo_orientativo && e.grupo_orientativo.grupo === g.grupo ? 'hit' : ''}"><td>${g.grupo}</td><td>${mx(g.adeudo_hasta)}</td><td>${mx(g.aporte_inicial)}</td></tr>`).join('')}</table>` : ''}
   <p class="hint">${esc(e.nota)}</p></div>`;
  h += graficas(r, [{y: Number(caso.datos.monto_original), label: 'Lo que te prestaron'}]);
  h += `<div class="panel block"><h3>Cuánto pagarías en total con tu saldo de hoy</h3><p class="hint">Si sigues en UMA, tu pago sube cada febrero; si pasaras a pesos, sería fijo. Escenarios de la UMA: aumento anual mínimo, promedio y máximo observado entre 2017 y 2026.</p>${tablaTotales(r, false)}</div>`;
  h += explicacion(r);
  h += `<div class="panel block"><h3>Tu siguiente paso</h3><ol class="steps">
   <li>Entra a tu estado de cuenta en el portal oficial de FOVISSSTE: ahí se confirma si calificas.</li>
   <li>Actualiza tus datos de contacto (es un requisito).</li>
   <li>Si calificas, prepara el pago inicial de tu grupo y haz el trámite desde el portal.</li>
   <li>El trámite es gratuito y no hay intermediarios: nadie está autorizado a pedirte dinero por él.</li></ol>${botonPregunta()}</div>`;
  $('#out-tengo').innerHTML = h;
}

// ---------------------------------------------------------------- Voy a pedir un crédito
function renderSolicitar(r) {
  let h = `<div class="kpis two-up"><div class="panel kpi"><small>Con tu sueldo, en UMA te prestarían hasta</small><strong>${mx(r.monto_uma)}</strong><span>pago inicial ${mx(r.pago_max_inicial)}${r.limitado_por_tope_uma ? ' · limitado por el tope de 520 UMA' : ''}</span></div>
   <div class="panel kpi"><small>Con tu sueldo, en pesos te prestarían hasta</small><strong>${mx(r.monto_pesos)}</strong><span>pago fijo ${mx(r.pago_max_inicial)}${r.limitado_por_tope_pesos ? ' · limitado por el tope de $1,405,090' : ''}</span></div></div>`;
  h += `<p class="hint" style="margin:-8px 0 14px">No incluye tu Subcuenta de Vivienda, que se suma al monto. Cada gráfica usa el monto de su propia vía.</p>`;
  h += `<div class="panel block"><h3>¿Por qué en UMA te prestan más?</h3><p>${esc(r.por_que_uma)}</p>${tablaTotales(r, true)}
   <p class="hint">Las dos cifras de arriba están en pesos y son dos créditos distintos, no el mismo préstamo convertido. Escenarios de la UMA: el aumento anual mínimo, promedio y máximo observado entre 2017 y 2026.</p></div>`;
  h += graficas(r, [{y: r.monto_uma, label: 'Lo que pedirías en UMA'}]);
  h += explicacion(r);
  h += `<div class="panel block"><h3>Tu siguiente paso</h3><ol class="steps">
   <li>Regístrate en Mi Portal FOVISSSTE y completa el taller.</li>
   <li>Elige el esquema (UMA solo en 2026; desde 2027, pesos) y tu entidad financiera.</li>
   <li>Consulta tu monto y la fecha en que estarán disponibles los recursos.</li>
   <li>Compara también FOVISSSTE para Todos con banco: tasa fija desde 9.50 % (Banorte) o 9.90 % (BBVA).</li></ol>${botonPregunta()}</div>`;
  $('#out-sol').innerHTML = h;
}

// ---------------------------------------------------------------- formularios
function leer(form) {
  const o = {};
  new FormData(form).forEach((v, k) => {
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
$('#form-tengo').addEventListener('submit', ev => { ev.preventDefault(); enviar(ev.target, '/api/tengo', 'tengo', $('#err-tengo'), renderTengo); });
$('#form-sol').addEventListener('submit', ev => { ev.preventDefault(); enviar(ev.target, '/api/solicitar', 'solicitar', $('#err-sol'), renderSolicitar); });

function poner(form, valores) {
  Object.entries(valores).forEach(([k, v]) => { const el = form.elements[k]; if (el) el.value = String(v); });
}
$('#ej-activo').addEventListener('click', () => { poner($('#form-tengo'), {saldo: 1050000, monto_original: 900000, tasa_real: 4, meses_restantes: 240, obligacion: 8500,
  adeudo: 62000, sueldo: 28000, situacion: 'activo', antiguedad_anios: 11, pago_por_nomina_ultimo_anio: 'true'}); $('#form-tengo').requestSubmit(); });
$('#ej-pens').addEventListener('click', () => { poner($('#form-tengo'), {saldo: 780000, monto_original: 620000, tasa_real: 4, meses_restantes: 150, obligacion: 6200,
  adeudo: 45000, sueldo: 14000, situacion: 'pensionado', antiguedad_anios: 14, pago_por_nomina_ultimo_anio: 'true'}); $('#form-tengo').requestSubmit(); });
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
    $('#chat-sub').textContent = 'Asistente para acreditados · ' + e.proveedor;
    if (e.local) {
      $('#privacidad').innerHTML = '<strong>Modo local:</strong> el modelo corre en esta computadora y tus preguntas escritas no salen de ella. Aun así, evita escribir tu nombre, RFC, CURP o números de crédito. <strong>La voz (🎤) la procesa el servicio de voz del navegador y sí sale de la PC:</strong> si necesitas privacidad total, escribe.';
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


// ---------------------------------------------------------------- Tabla de amortización
function renderAmort(r, f0 = {}) {
  const hoy = r.hoy, sobre = r.saldo_hoy - r.monto;
  const exc = hoy.pago - hoy.pago_requerido;
  const veredicto = sobre > 0
    ? `Llevas ${mx(r.pagado_hoy)} pagados y aún debes ${mx(r.saldo_hoy)}: ${mx(sobre)} MÁS de lo que te prestaron. Esto es la ilusión de pago: cada febrero la UMA sube tu saldo y al inicio casi todo el pago se va a intereses.`
    : `Llevas ${mx(r.pagado_hoy)} pagados y debes ${mx(r.saldo_hoy)}: ${mx(-sobre)} menos de lo que te prestaron.`;
  const lineaExc = exc > 0
    ? `Hoy te retienen ${mx(hoy.pago)} y la mensualidad necesaria para terminar en ${r.plazo_anios} años es ${mx(hoy.pago_requerido)}: pagas ${mx(exc)} de más al mes, y ese excedente (si se abona a capital) adelanta tu liquidación.`
    : `Hoy te retienen ${mx(hoy.pago)} y se necesitarían ${mx(hoy.pago_requerido)}: faltan ${mx(-exc)} al mes y esa diferencia se suma a tu deuda.`;
  const fin = r.liquida_en_meses ? `Con este ritmo terminarías de pagar en ${r.anio_inicio + Math.floor((r.liquida_en_meses - 1) / 12)}.` : `Al terminar el plazo todavía deberías ${mx(r.saldo_final)}.`;
  const anual = r.anual.map(a => `<tr class="${a.anio === 2026 ? 'hit' : ''}"><td>${a.anio}${a.anio > 2026 ? ' (proy.)' : ''}</td><td>${mx(a.pago_mensual_fin)}</td><td>${mx(a.requerido_fin)}</td><td>${mx(a.intereses)}</td><td>${mx(a.actualizacion_uma)}</td><td>${mx(a.saldo_fin)}</td><td>${a.meses_vencidos_fin >= 0.05 ? a.meses_vencidos_fin.toFixed(1) : '—'}</td></tr>`).join('');
  const meses = r.filas.map(f => `<tr class="${f.proyectado ? 'proy' : ''}"><td>${f.mes}</td><td>${f.anio}</td><td>${mx(f.sueldo)}</td><td>${mx(f.pago)}</td><td>${mx(f.interes)}</td><td>${mx(f.actualizacion_uma)}</td><td>${mx(f.capital)}</td><td>${mx(f.saldo)}</td></tr>`).join('');
  $('#out-amort').innerHTML = `<div class="panel block"><h3>Tu tabla de amortización</h3>
   <p>Te prestaron ${mx(r.monto)}${r.monto_estimado ? ' (estimado)' : ''}; tu sueldo de ${r.anio_inicio} era ≈${mx(r.sueldo_inicial)}${r.sueldo_inicial_estimado || !f0.sueldo_inicial ? ' (estimado)' : ''}${r.pensionado_desde ? '; te pensionaste en ' + r.pensionado_desde + ' y hoy recibes ≈' + mx(r.pension_hoy) : '; hoy ganas ≈' + mx(r.sueldo_hoy)}.</p>
   ${r.estado_hoy === 'Deteriorado' ? `<p><strong>Según este cálculo tu crédito está deteriorado: hoy tendrías unas ${r.meses_vencidos_hoy.toFixed(1)} mensualidades vencidas (pasaste de 6 en ${r.anio_deterioro}).</strong></p>` : ''}
   <p><strong>${esc(veredicto)}</strong></p><p>${esc(lineaExc)} ${esc(fin)}</p>
   <div class="explica"><h4>Qué está pasando en esta tabla</h4>${r.explicacion.map(t => `<p>${esc(t)}</p>`).join('')}</div>
   <div class="tabla-scroll"><table class="mini-table"><tr><th>Año</th><th>Te retienen al mes</th><th>Se necesita al mes</th><th>Intereses del año</th><th>Sube por UMA</th><th>Saldo a fin de año</th><th>Mensualidades vencidas</th></tr>${anual}</table></div>
   <details><summary>Ver mes por mes (${r.filas.length} meses)</summary><div class="tabla-scroll alta"><table class="mini-table"><tr><th>Mes</th><th>Año</th><th>Sueldo</th><th>Pago</th><th>Interés</th><th>Actualiz. UMA</th><th>Capital</th><th>Saldo</th></tr>${meses}</table></div></details>
   <button type="button" class="btn" id="csv-amort">Descargar tabla (CSV)</button>
   <div class="hint"><strong>Supuestos:</strong><ul>${r.supuestos.map(t => `<li>${esc(t)}</li>`).join('')}<li>UMA real hasta 2026 y después el escenario elegido. Es una estimación: tu estado de cuenta manda.</li></ul></div></div>`;
  $('#csv-amort').onclick = () => {
    const cab = 'mes,anio,sueldo,pago,pago_requerido,interes,actualizacion_uma,capital,saldo\n';
    const cuerpo = r.filas.map(f => [f.mes, f.anio, f.sueldo, f.pago, f.pago_requerido, f.interes, f.actualizacion_uma, f.capital, f.saldo].join(',')).join('\n');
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
    renderAmort(await api('/api/amortizacion', cuerpo), cuerpo);
  } catch (e) { err.textContent = e.message; }
  finally { btn.disabled = false; }
});
