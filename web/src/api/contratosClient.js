import { dbGetAll, dbGet, dbPut, dbDelete } from './db'

// Estrutura esperada do contrato:
// { id, matricula, tipo, turmaId, primeiroVencimento, mensalidade, desconto, valorFinal,
//   pagamentos: [{ pagamento, status? }], materias: [{ nome, aulas, nota, presencaPct, presenca }],
//   dataExtensoContrato, atualizadoEm }

export async function listContratosByMatricula(matricula) {
  const all = await dbGetAll('contratos')
  return (Array.isArray(all) ? all : []).filter(c => String(c.matricula || '') === String(matricula || ''))
}

export async function listContratos() {
  return await dbGetAll('contratos')
}

export async function getContrato(id) {
  return (await dbGet('contratos', String(id))) || null
}

export async function saveContrato(c) {
  const matricula = String(c?.matricula || '')
  if (!matricula) throw new Error('Contrato sem matrícula do aluno.')
  const id = String(c?.id || `${matricula}|${Date.now()}`)
  const payload = { ...c, id, matricula, atualizadoEm: c?.atualizadoEm || new Date().toISOString() }
  await dbPut('contratos', payload)
  return payload
}

export async function deleteContrato(id) {
  await dbDelete('contratos', String(id))
  return { ok: true }
}