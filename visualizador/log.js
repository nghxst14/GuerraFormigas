// Lê os registos da simulação (JSON Lines) e reconstrói o estado de cada turno. Usado pelo mapa e pelos gráficos.
// Registo: 1.ª linha {inicio}; depois uma linha por turno; a última é {fim}. As fontes só vêm quando mudam e os
// genes só vêm nos eventos (nascimento e mutação), por isso guardam-se aqui os últimos conhecidos.

async function lerLinhas(url) {
  const r = await fetch(url + '?t=' + Date.now(), {cache: 'no-store'});
  if (!r.ok) throw new Error('não encontrei ' + url + ' — corre py main.py e abre isto pelo servidor');
  return (await r.text()).split('\n').filter(Boolean).map(l => JSON.parse(l));
}

async function carregarSimulacao() {
  const linhas = await lerLinhas('../logs/simulacao.jsonl');
  const inicio = linhas[0].inicio, turnos = [], eventos = [], ciclos = [];
  let fim = null, fontes = [], genes = {};
  for (const l of linhas.slice(1)) {
    if (l.fim) { fim = l.fim; continue; }
    if (l.fontes) fontes = l.fontes;
    if (l.ev) {
      genes = {...genes};                          // cópia só quando há eventos (fim de ciclo)
      for (const [colonia, evs] of Object.entries(l.ev))
        for (const e of evs) { eventos.push({...e, t: l.t, colonia}); if (e.genes) genes[e.id] = e.genes; }
    }
    if (l.disp !== undefined) ciclos.push({t: l.t, disp: l.disp, g: l.g, c: l.c});
    turnos.push({t: l.t, f: l.f, c: l.c, fontes, genes});
  }
  return {inicio, turnos, eventos, ciclos, fim};
}

async function carregarMensagens() {
  try { return await lerLinhas('../logs/mensagens.jsonl'); } catch (e) { return []; }
}

const eExploradora = id => id.includes('_expl_');
const coloniaDe = id => id.split('_')[0];
const cssVar = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const corColonia = nome => cssVar(nome === 'A' ? '--colA' : '--colB');
const esc = s => String(s).replace(/[&<>"]/g, ch => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[ch]));

// Data de modificação do registo: o mapa só volta a descarregar quando corres uma simulação nova.
async function versaoDoRegisto() {
  const h = await fetch('../logs/simulacao.jsonl?t=' + Date.now(), {method: 'HEAD', cache: 'no-store'});
  return (h.headers.get('Last-Modified') || '') + '|' + (h.headers.get('Content-Length') || '');
}
