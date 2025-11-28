const base = '/.netlify/functions/colaboradores'

const ADMIN_LOGIN = 'administrador.tyrfing'

const COLABS_KEY = 'colaboradores_db'

function lsGet() {
  try {
    const raw = localStorage.getItem(COLABS_KEY);
    const json = raw ? JSON.parse(raw) : [];
    return Array.isArray(json) ? json : [];
  } catch { return []; }
}
function lsSet(list) {
  try { localStorage.setItem(COLABS_KEY, JSON.stringify(Array.isArray(list) ? list : [])) } catch {}
}
import { dbGetAll, dbGet, dbPut, dbDelete } from './db'
import { listarMatriculasRegistradas } from './pontoClient'

function normalizeColab(c) {
  const id = c?.matricula ?? c?.id ?? c?.colaborador_id ?? '';
  const login = c?.login || c?.username || '';
  const statusBase = c?.status || 'Ativo';
  const isAdmin = (login || '').toLowerCase() === ADMIN_LOGIN || String(id || '').toLowerCase() === ADMIN_LOGIN;
  const status = isAdmin ? 'Inativo' : statusBase;

  return {
    // Identificação e acesso
    matricula: String(id || ''),
    login,
    senha: c?.senha || '123456',
    status,

    // Dados pessoais
    nome: c?.nome || c?.nomeCompleto || '',
    cpf: c?.cpf || '',
    rg: c?.rg || '',
    orgaoExpedidor: c?.orgaoExpedidor || '',
    sexo: c?.sexo || '',
    nascimento: c?.nascimento || '',
    idade: c?.idade || '', // armazenado como string no form

    estadoCivil: c?.estadoCivil || '',
    nacionalidade: c?.nacionalidade || '',
    profissao: c?.profissao || '',
    titulo: c?.titulo || '',
    aura: c?.aura || '',

    telefone: c?.telefone || '',
    email: c?.email || '',

    // Endereço
    cep: c?.cep || '',
    logradouro: c?.logradouro || '',
    numero: c?.numero || '',
    complemento: c?.complemento || '',
    bairro: c?.bairro || '',
    cidade: c?.cidade || '',
    estado: c?.estado || '',

    // Vínculo
    setor: c?.setor || '',
    cargo: c?.cargo || c?.funcao || '',
    funcao: c?.funcao || '',

    // Situação contratual
    admissao: c?.admissao || '',
    rescisao: c?.rescisao || '',
    tempoEmpresa: c?.tempoEmpresa || '',

    // Documentos e remuneração
    nit: c?.nit || '',
    salarioAtual: c?.salarioAtual || '',

    // Benefícios
    dependentes: Number(c?.dependentes ?? 0),
    salarioFamilia: c?.salarioFamilia || 'não',
    salarioFamiliaValor: c?.salarioFamiliaValor || '',

    vtQuantidade: Number(c?.vtQuantidade ?? 0),
    vtValor: c?.vtValor || '',

    vaSimNao: c?.vaSimNao || c?.valeAlimentacao || 'não',
    vaValorDiario: c?.vaValorDiario || '',
    insalubridade: c?.insalubridade || 'Nenhuma',
    periculosidade: c?.periculosidade || 'não',
    pensaoAlimenticia: c?.pensaoAlimenticia || '',
    salarioMaternidadeSimNao: c?.salarioMaternidadeSimNao || 'não',
    salarioMaternidadePct: c?.salarioMaternidadePct || '',
  };
}

async function seedIfEmpty() {
  const base = await dbGetAll('colaboradores');
  if (Array.isArray(base) && base.length > 0) return base;
  try {
    const raw = localStorage.getItem('authUser');
    const u = raw ? JSON.parse(raw) : null;
    const basic = u ? normalizeColab({
      matricula: u.matricula,
      nome: u.username,
      cargo: u.role,
      setor: u.setor,
      login: u.username,
      status: 'Ativo',
      senha: '123456'
    }) : null;
    if (basic && basic.matricula) await dbPut('colaboradores', basic);
    return basic ? [basic] : [];
  } catch {
    return [];
  }
}

export async function listColaboradores() {
  const baseList = await seedIfEmpty();
  const byMat = new Map(
    (Array.isArray(baseList) ? baseList : []).map(c => [String(c.matricula || ''), c])
  );
  try {
    const mats = await listarMatriculasRegistradas();
    for (const m of (Array.isArray(mats) ? mats : [])) {
      const id = String(m || '');
      if (!id) continue;
      if (!byMat.has(id)) {
        byMat.set(id, normalizeColab({ matricula: id }));
      }
    }
  } catch {}
  const finalRaw = Array.from(byMat.values());
  const final = finalRaw.map(normalizeColab); // aplica normalização sempre (marca admin como inativo)
  for (const c of final) await dbPut('colaboradores', c);
  return final;
}

export async function getColaborador(matricula) {
  const id = String(matricula || '');
  if (!id) return null;
  const hit = await dbGet('colaboradores', id);
  return hit || null;
}

export async function saveColaborador(item) {
  const next = normalizeColab(item);
  if (!next.matricula) throw new Error('Matrícula inválida');

  // Mescla com registro existente para preservar campos não enviados
  const prev = await dbGet('colaboradores', next.matricula);
  const merged = prev ? { ...prev, ...next } : next;

  await dbPut('colaboradores', merged);
  return merged;
}

export async function deleteColaborador(matricula) {
  const id = String(matricula || '');
  if (!id) return;
  await dbDelete('colaboradores', id);
}