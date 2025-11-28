// API REST de Ponto Eletrônico: marcações diárias e feriados

const fsp = require('fs/promises');
const path = require('path');

const headers = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'Content-Type, x-user-role, x-user-id',
  'Access-Control-Allow-Methods': 'GET,POST,PUT,PATCH,DELETE,OPTIONS',
  'Content-Type': 'application/json; charset=utf-8',
};

const DATA_DIR = path.join(__dirname, '..', '..', 'sistema_gestao_escolar', 'data');
const PONTO_FILE = path.join(DATA_DIR, 'ponto_eletronico.json');
const FERIADOS_FILE = path.join(DATA_DIR, 'feriados.json');

async function ensureDir() {
  await fsp.mkdir(DATA_DIR, { recursive: true }).catch(() => {});
}
async function readJSON(file, fallback) {
  try {
    const raw = await fsp.readFile(file, 'utf-8');
    const data = JSON.parse(raw || 'null');
    return data ?? fallback;
  } catch (e) {
    if (e.code === 'ENOENT') {
      await ensureDir();
      await fsp.writeFile(file, JSON.stringify(fallback ?? (Array.isArray(fallback) ? [] : {}), null, 2), 'utf-8');
      return fallback;
    }
    return fallback;
  }
}
async function writeJSON(file, data) {
  await ensureDir();
  await fsp.writeFile(file, JSON.stringify(data ?? [], null, 2), 'utf-8');
}

function pad(n) { return String(n).padStart(2, '0'); }
function monthDays(year, month) {
  const out = [];
  const last = new Date(year, month, 0).getDate();
  for (let d = 1; d <= last; d++) out.push(`${year}-${pad(month)}-${pad(d)}`);
  return out;
}
function isWeekend(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number);
  const wd = new Date(y, m - 1, d).getDay(); // 0 dom, 6 sáb
  return wd === 0 || wd === 6;
}

function normalizeRecord(rec) {
  const id = rec.colaborador_id ?? rec.matricula;
  return {
    colaborador_id: id,
    matricula: id,
    data: rec.data,
    entrada: rec.entrada ?? '',
    saida_intervalo: rec.saida_intervalo ?? rec.saidaIntervalo ?? '',
    retorno_intervalo: rec.retorno_intervalo ?? rec.retornoIntervalo ?? '',
    saida: rec.saida ?? '',
    observacoes: rec.observacoes ?? rec.obs ?? '',
    previsto: rec.previsto ?? false,
  };
}
function checkRole(event) {
  const qs = event.queryStringParameters || {};
  const headerRole = (event.headers?.['x-user-role'] || event.headers?.['X-User-Role'] || '').toLowerCase();
  const queryRole = (qs.role || '').toLowerCase();
  const role = headerRole || queryRole || 'user';
  const isSuper = role === 'super' || role === 'admin';
  return { role, isSuper };
}

function ok(data, status = 200) { return { statusCode: status, headers, body: JSON.stringify(data) }; }
function error(message, status = 400) { return { statusCode: status, headers, body: JSON.stringify({ error: message }) }; }

// Feriados
async function listarFeriados(mes, ano) {
  const raw = await readJSON(FERIADOS_FILE, []);
  const list = Array.isArray(raw) ? raw : [];

  // Normaliza: aceita strings (variáveis) e objetos (fixos/variáveis)
  const objetos = list.map((item) => {
    if (typeof item === 'string') return { tipo: 'variavel', data: item, descricao: '' };
    const tipo = item.tipo === 'fixo' ? 'fixo' : 'variavel';
    const descricao = item.descricao || '';
    if (tipo === 'variavel') return { tipo, data: item.data, descricao };
    const dia = String(item.dia || '').padStart(2, '0');
    const mesF = String(item.mes || '').padStart(2, '0');
    return { tipo: 'fixo', dia, mes: mesF, descricao };
  });

  if (mes && ano) {
    const m = String(mes).padStart(2, '0');
    const y = Number(ano);
    const out = [];
    for (const it of objetos) {
      if (it.tipo === 'variavel') {
        const [yy, mm] = String(it.data || '').split('-');
        if (Number(yy) === y && mm === m) out.push({ ...it });
      } else if (it.mes === m) {
        out.push({ tipo: 'fixo', data: `${y}-${m}-${it.dia}`, descricao: it.descricao, dia: it.dia, mes: it.mes });
      }
    }
    return out;
  }
  return objetos;
}
async function salvarFeriados(lista) {
  if (!Array.isArray(lista)) throw new Error('Lista deve ser array de objetos/strings');
  const normalized = [];
  for (const item of lista) {
    if (typeof item === 'string') {
      if (/^\d{4}-\d{2}-\d{2}$/.test(item)) normalized.push({ tipo: 'variavel', data: item, descricao: '' });
      continue;
    }
    const tipo = item.tipo === 'fixo' ? 'fixo' : 'variavel';
    const descricao = item.descricao || '';
    if (tipo === 'variavel') {
      if (/^\d{4}-\d{2}-\d{2}$/.test(item.data || '')) normalized.push({ tipo: 'variavel', data: item.data, descricao });
    } else {
      const dia = String(item.dia || '').padStart(2, '0');
      const mes = String(item.mes || '').padStart(2, '0');
      if (/^\d{2}$/.test(dia) && /^\d{2}$/.test(mes)) normalized.push({ tipo: 'fixo', dia, mes, descricao });
    }
  }
  await writeJSON(FERIADOS_FILE, normalized);
  return normalized;
}

// Grade mensal
async function listarGradeMes(colaborador_id, mes, ano) {
  const todos = await readJSON(PONTO_FILE, []);
  const feriados = await listarFeriados(mes, ano);
  const feriadoSet = new Set(feriados.map((f) => f.data));
  const dias = monthDays(Number(ano), Number(mes));

  const map = new Map();
  for (const r of Array.isArray(todos) ? todos : []) {
    const id = r.colaborador_id ?? r.matricula;
    if (String(id) === String(colaborador_id)) map.set(r.data, normalizeRecord(r));
  }

  return dias.map((data) => {
    const weekend = isWeekend(data);
    const ehFeriado = feriadoSet.has(data);
    const base = {
      colaborador_id,
      data,
      entrada: '',
      saida_intervalo: '',
      retorno_intervalo: '',
      saida: '',
      observacoes: '',
      previsto: false,
      eh_fim_semana: weekend,
      eh_feriado: ehFeriado,
    };
    return map.get(data) ? { ...base, ...map.get(data) } : base;
  });
}
async function salvarDia(rec) {
  const merged = normalizeRecord(rec);
  if (!merged.colaborador_id || !merged.data) throw new Error('Parâmetros: colaborador_id e data');
  const todos = await readJSON(PONTO_FILE, []);
  const idx = todos.findIndex(
    (r) => String(r.colaborador_id ?? r.matricula) === String(merged.colaborador_id) && r.data === merged.data
  );
  if (idx >= 0) {
    const current = normalizeRecord(todos[idx]);
    todos[idx] = { ...current, ...merged };
  } else {
    todos.push(merged);
  }
  await writeJSON(PONTO_FILE, todos);
  return merged;
}
async function apagarDia(colaborador_id, data) {
  const todos = await readJSON(PONTO_FILE, []);
  const next = todos.filter(
    (r) => !(String(r.colaborador_id ?? r.matricula) === String(colaborador_id) && r.data === data)
  );
  await writeJSON(PONTO_FILE, next);
  return { ok: true };
}
async function registrarEvento({ colaborador_id, tipo, hora, data }) {
  if (!colaborador_id || !tipo) throw new Error('Parâmetros: colaborador_id e tipo');
  const now = new Date();
  const defaultData = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  const defaultHora = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
  const efetivaData = data || defaultData;
  const efetivaHora = hora || defaultHora;

  const todos = await readJSON(PONTO_FILE, []);
  const idx = todos.findIndex(
    (r) => String(r.colaborador_id ?? r.matricula) === String(colaborador_id) && r.data === efetivaData
  );
  const base = normalizeRecord({ colaborador_id, data: efetivaData, previsto: false });
  let rec = idx >= 0 ? normalizeRecord(todos[idx]) : base;

  switch (tipo) {
    case 'entrada': rec.entrada = efetivaHora; break;
    case 'saida_intervalo': rec.saida_intervalo = efetivaHora; break;
    case 'retorno_intervalo': rec.retorno_intervalo = efetivaHora; break;
    case 'saida': rec.saida = efetivaHora; break;
    default: throw new Error('Tipo inválido');
  }

  if (idx >= 0) todos[idx] = rec; else todos.push(rec);
  await writeJSON(PONTO_FILE, todos);
  return rec;
}

exports.handler = async (event) => {
  if (event.httpMethod === 'OPTIONS') return { statusCode: 204, headers };
  const { isSuper } = checkRole(event);

  try {
    const params = event.queryStringParameters || {};
    const action = params.action || '';
    const body = event.body ? JSON.parse(event.body) : {};

    switch (event.httpMethod) {
      case 'GET': {
        if (action === 'listar_grade_mes') {
          const { colaborador_id, mes, ano } = params;
          if (!colaborador_id || !mes || !ano) return error('Parâmetros: colaborador_id, mes, ano');
          const out = await listarGradeMes(colaborador_id, Number(mes), Number(ano));
          return ok(out);
        }
        if (action === 'listar_feriados') {
          const { mes, ano } = params;
          const out = await listarFeriados(mes ? Number(mes) : undefined, ano ? Number(ano) : undefined);
          return ok(out);
        }
        return error('Ação GET inválida', 404);
      }

      case 'POST': {
        if (action === 'registrar_evento') {
          // usuários comuns podem marcar eventos; admins também
          const rec = await registrarEvento(body);
          return ok(rec);
        }
        return error('Ação POST inválida', 404);
      }

      case 'PUT':
      case 'PATCH': {
        if (action === 'salvar_dia') {
          if (!isSuper) return error('Apenas administrador pode salvar dia', 403);
          const rec = await salvarDia(body);
          return ok(rec);
        }
        if (action === 'salvar_feriados') {
          if (!isSuper) return error('Apenas administrador pode salvar feriados', 403);
          const lista = await salvarFeriados(body.lista ?? body);
          return ok(lista);
        }
        return error('Ação PUT/PATCH inválida', 404);
      }

      case 'DELETE': {
        if (action === 'apagar_dia') {
          if (!isSuper) return error('Apenas administrador pode apagar dia', 403);
          const { colaborador_id, data } = params;
          if (!colaborador_id || !data) return error('Parâmetros: colaborador_id, data');
          const out = await apagarDia(colaborador_id, data);
          return ok(out);
        }
        return error('Ação DELETE inválida', 404);
      }

      default: return error('Método não suportado', 405);
    }
  } catch (e) {
    return error(e.message || 'Erro interno', 500);
  }
};