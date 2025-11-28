import { dbGetAll, dbGet, dbPut, dbDelete, dbClear } from './db'

// utils únicos (IndexedDB)
function pad2(n) { return String(n).padStart(2, '0'); }
function ymd(ano, mes, dia) { return `${ano}-${pad2(mes)}-${pad2(dia)}`; }
function parseHoraToMinutos(hhmm) {
  const m = String(hhmm || '').match(/^(\d{2}):(\d{2})$/);
  if (!m) return null;
  const h = Number(m[1]), min = Number(m[2]);
  if (h < 0 || h > 23 || min < 0 || min > 59) return null;
  return h * 60 + min;
}
function minutesToHHMM(min) {
  const n = Math.max(0, Number(min) || 0);
  const h = Math.floor(n / 60);
  const m = n % 60;
  return `${pad2(h)}:${pad2(m)}`;
}
function computeTotalMin(eventos) {
  const e = (Array.isArray(eventos) ? eventos : []).reduce((acc, ev) => ({ ...acc, [ev.tipo]: ev.hora }), {});
  const entrada = parseHoraToMinutos(e.entrada);
  const saida = parseHoraToMinutos(e.saida);
  const saidaInt = parseHoraToMinutos(e.saida_intervalo);
  const retornoInt = parseHoraToMinutos(e.retorno_intervalo);
  let total = 0;
  if (entrada != null && saida != null) total += (saida - entrada);
  if (saidaInt != null && retornoInt != null) total -= (retornoInt - saidaInt);
  return total > 0 ? total : 0;
}
function eventosParaHistoricoDia(eventos, dataISO, observacoes) {
  const ordenados = (Array.isArray(eventos) ? eventos : [])
    .filter(e => typeof e?.hora === 'string')
    .sort((a, b) => (a.hora || '').localeCompare(b.hora || ''));
  const pick = t => ordenados.find(e => e.tipo === t)?.hora || '';
  const totalMin = computeTotalMin(ordenados);
  return {
    data: dataISO,
    entrada: pick('entrada'),
    saida_intervalo: pick('saida_intervalo'),
    retorno_intervalo: pick('retorno_intervalo'),
    saida: pick('saida'),
    total_horas: minutesToHHMM(totalMin),
    observacoes: String(observacoes || ''),
  };
}
function dayId(matricula, ano, mes, dia) {
  return `${String(matricula)}|${ymd(ano, mes, dia)}`;
}

// Grade do mês (IndexedDB)
export async function listarGradeMes({ ano, mes, matricula }) {
  const all = await dbGetAll('ponto_registros');
  const ofColabMonth = all.filter(r =>
    String(r.matricula) === String(matricula) &&
    String(r.data || '').startsWith(`${ano}-${pad2(mes)}-`)
  );
  return ofColabMonth
    .map(r => eventosParaHistoricoDia(r.eventos || [], r.data, r.observacoes))
    .sort((a, b) => (a.data || '').localeCompare(b.data || ''));
}

// Registrar evento (compatível com PontoEletronico.jsx)
export async function registrarEvento(payload) {
  // usa dbGet/dbPut em 'ponto_registros'
  const now = new Date();
  const matricula = String(payload?.matricula || payload?.colaborador_id || '');
  if (!matricula) throw new Error('Matrícula inválida.');

  const ano = Number(payload?.ano || now.getFullYear());
  const mes = Number(payload?.mes || (now.getMonth() + 1));
  const dia = Number(payload?.dia || now.getDate());
  const hora = String(payload?.hora || `${pad2(now.getHours())}:${pad2(now.getMinutes())}`);
  const tipo = String(payload?.tipo || '');
  const obs = String(payload?.obs || '');

  const tiposAceitos = new Set(['entrada', 'saida_intervalo', 'retorno_intervalo', 'saida']);
  if (!tiposAceitos.has(tipo)) throw new Error('Tipo inválido: entrada/saida_intervalo/retorno_intervalo/saida.');

  const id = dayId(matricula, ano, mes, dia);
  const existing = await dbGet('ponto_registros', id);
  const eventos = Array.isArray(existing?.eventos) ? existing.eventos : [];
  const novo = { tipo, hora, obs };
  const idx = eventos.findIndex(e => e.tipo === tipo);
  if (idx >= 0) eventos[idx] = novo; else eventos.push(novo);

  const rec = {
    id,
    matricula,
    data: ymd(ano, mes, dia),
    eventos: eventos.sort((a, b) => (a.hora || '').localeCompare(b.hora || '')),
  };
  await dbPut('ponto_registros', rec);
  return { ok: true };
}

// Salvar dia manual (substituir horários)
export async function salvarDia({ ano, mes, dia, data, matricula, colaborador_id, entrada, saida_intervalo, retorno_intervalo, saida, observacoes }, replaceAll = false) {
  // usa dbGet/dbPut em 'ponto_registros'
  const iso = data || ymd(ano, mes, dia);
  const [yyyy, mm, dd] = iso.split('-').map(Number);
  const m = String(matricula || colaborador_id || '');
  if (!m) throw new Error('Matrícula inválida.');

  const eventos = replaceAll ? [
    entrada ? { tipo: 'entrada', hora: entrada } : null,
    saida_intervalo ? { tipo: 'saida_intervalo', hora: saida_intervalo } : null,
    retorno_intervalo ? { tipo: 'retorno_intervalo', hora: retorno_intervalo } : null,
    saida ? { tipo: 'saida', hora: saida } : null,
  ].filter(Boolean) : [];

  const id = dayId(m, yyyy, mm, dd);
  const existing = await dbGet('ponto_registros', id);
  const merged = replaceAll ? eventos : Array.isArray(existing?.eventos) ? existing.eventos : eventos;

  const rec = {
    id,
    matricula: m,
    data: iso,
    observacoes: String(observacoes || existing?.observacoes || ''),
    eventos: merged.sort((a, b) => (a.hora || '').localeCompare(b.hora || '')),
  };
  await dbPut('ponto_registros', rec);
  return rec;
}

export async function apagarDia({ ano, mes, dia, data, matricula, colaborador_id }) {
  // usa dbDelete em 'ponto_registros'
  const iso = data || ymd(ano, mes, dia);
  const [yyyy, mm, dd] = iso.split('-').map(Number);
  const m = String(matricula || colaborador_id || '');
  if (!m) throw new Error('Matrícula inválida.');
  await dbDelete('ponto_registros', dayId(m, yyyy, mm, dd));
  return { ok: true };
}

// Feriados
export async function listarFeriados(mes, ano) {
  const arr = await dbGetAll('feriados');
  if (mes && ano) {
    const mesStr = pad2(mes);
    const anoStr = String(ano);
    return arr
      .filter((f) => String(f.date || '').startsWith(`${anoStr}-${mesStr}-`))
      .map((f) => f.date);
  }
  return arr.map((f) => f.date);
}

export async function listarFeriadosFull(mes, ano) {
  const arr = await dbGetAll('feriados');
  if (mes && ano) {
    const mesStr = pad2(mes);
    const anoStr = String(ano);
    return arr.filter((f) => String(f.date || '').startsWith(`${anoStr}-${mesStr}-`));
  }
  return arr;
}

export async function salvarFeriados(novos, replaceAll = false) {
  const atuais = await dbGetAll('feriados');
  const normNovos = (Array.isArray(novos) ? novos : []).map((f) => {
    if (f?.tipo === 'fixo') {
      const dd = pad2(f.dia), mm = pad2(f.mes), yyyy = String(f.ano || new Date().getFullYear());
      return { date: `${yyyy}-${mm}-${dd}`, descricao: f.descricao || '', tipo: 'fixo' };
    }
    if (f?.tipo === 'variavel') {
      return { date: String(f.data), descricao: f.descricao || '', tipo: 'variavel' };
    }
    if (typeof f === 'string') { return { date: f, descricao: '' }; }
    return { date: String(f?.data || f?.date || ''), descricao: f?.descricao || '' };
  }).filter(x => x.date);

  const byDate = new Map((replaceAll ? [] : atuais).map((f) => [f.date, f]));
  for (const f of normNovos) byDate.set(f.date, f);
  const merged = Array.from(byDate.values()).sort((a, b) => (a.date || '').localeCompare(b.date || ''));

  // clear e put
  await Promise.all((await dbGetAll('feriados')).map(f => dbDelete('feriados', f.date)));
  for (const f of merged) await dbPut('feriados', f);
  return merged;
}

export async function listarMatriculasRegistradas() {
  const all = await dbGetAll('ponto_registros');
  const set = new Set(all.map(r => String(r.matricula || '')));
  return Array.from(set).filter(Boolean);
}

// Relatórios
export async function listarHistoricoMes({ matricula, ano, mes }) {
  const all = await dbGetAll('ponto_registros');
  const diasObj = all.filter(r =>
    String(r.matricula) === String(matricula) &&
    String(r.data || '').startsWith(`${ano}-${pad2(mes)}-`)
  );
  const out = diasObj.map(r => eventosParaHistoricoDia(r.eventos || [], r.data, r.observacoes));
  out.sort((a, b) => (a.data || '').localeCompare(b.data || ''));
  return out;
}

export async function listarTodosPorMes({ ano, mes }) {
  const all = await dbGetAll('ponto_registros');
  const result = {};
  for (const r of all) {
    if (!String(r.data || '').startsWith(`${ano}-${pad2(mes)}-`)) continue;
    const hist = eventosParaHistoricoDia(r.eventos || [], r.data, r.observacoes);
    const m = String(r.matricula || '');
    if (!result[m]) result[m] = [];
    result[m].push(hist);
  }
  for (const m of Object.keys(result)) {
    result[m].sort((a, b) => (a.data || '').localeCompare(b.data || ''));
  }
  return result;
}

export async function exportPontoGeral() {
  const ponto_registros = await dbGetAll('ponto_registros');
  const feriados = await dbGetAll('feriados');
  return {
    meta: {
      exportedAt: new Date().toISOString(),
      db: 'tyrfing_app',
      stores: ['ponto_registros', 'feriados'],
      version: 1,
    },
    ponto_registros,
    feriados,
  };
}

function normalizeRegistro(r) {
  const tiposAceitos = new Set(['entrada', 'saida_intervalo', 'retorno_intervalo', 'saida']);
  let matricula = String(r.matricula || '');
  let dataISO = String(r.data || '');
  const idRaw = String(r.id || '');

  if (!dataISO && idRaw.includes('|')) {
    dataISO = idRaw.split('|')[1];
  }
  if (!matricula && idRaw.includes('|')) {
    matricula = idRaw.split('|')[0];
  }
  if (!matricula || !/^\d{4}-\d{2}-\d{2}$/.test(dataISO)) return null;

  const id = idRaw || `${matricula}|${dataISO}`;
  const eventos = Array.isArray(r.eventos) ? r.eventos
    .filter(ev => tiposAceitos.has(String(ev?.tipo)) && /^(\d{2}):(\d{2})$/.test(String(ev?.hora)))
    .sort((a, b) => (a.hora || '').localeCompare(b.hora || '')) : [];

  return {
    id,
    matricula,
    data: dataISO,
    eventos,
    observacoes: String(r.observacoes || ''),
  };
}

function normalizeFeriado(f) {
  const date = String(f?.date || f?.data || '');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return null;
  return {
    date,
    descricao: String(f?.descricao || ''),
    tipo: String(f?.tipo || ''),
  };
}

export async function importPontoGeral(payload, replaceAll = false) {
  const obj = typeof payload === 'string' ? JSON.parse(payload) : payload;
  const listaReg = Array.isArray(obj?.ponto_registros) ? obj.ponto_registros
    : Array.isArray(obj?.registros) ? obj.registros : [];
  const listaFer = Array.isArray(obj?.feriados) ? obj.feriados
    : Array.isArray(obj?.holidays) ? obj.holidays : [];

  if (replaceAll) {
    await dbClear('ponto_registros');
    await dbClear('feriados');
  }

  let countReg = 0;
  for (const r of listaReg) {
    const norm = normalizeRegistro(r);
    if (!norm) continue;
    await dbPut('ponto_registros', norm);
    countReg++;
  }

  let countFer = 0;
  for (const f of listaFer) {
    const norm = normalizeFeriado(f);
    if (!norm) continue;
    await dbPut('feriados', norm);
    countFer++;
  }

  return { ok: true, registros: countReg, feriados: countFer };
}