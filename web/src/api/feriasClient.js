import { dbGetAll, dbPut, dbDelete } from './db'

// Cliente de Férias via IndexedDB; itens individuais por período
// Estrutura: { id: `${matricula}|${inicioISO}`, matricula, inicioISO, fimISO, periodoAquisitivo }

export async function listFerias(matricula) {
  const all = await dbGetAll('ferias')
  const list = all.filter(x => String(x.matricula) === String(matricula))
  return Array.isArray(list) ? list : []
}

export async function saveFerias(matricula, item) {
  const inicioISO = String(item.inicioISO || '')
  const fimISO = String(item.fimISO || '')
  const periodoAquisitivo = String(item.periodoAquisitivo || '')
  const id = `${String(matricula)}|${inicioISO}`
  await dbPut('ferias', { id, matricula: String(matricula), inicioISO, fimISO, periodoAquisitivo })
  return { ok: true }
}

export async function deleteFerias(matricula, inicioISO) {
  const id = `${String(matricula)}|${String(inicioISO)}`
  await dbDelete('ferias', id)
  return { ok: true }
}

export async function listAllFerias() {
  const all = await dbGetAll('ferias')
  // manter retorno agrupado por matrícula (compatível com versão anterior)
  return all.reduce((acc, cur) => {
    const k = String(cur.matricula)
    acc[k] = acc[k] || []
    acc[k].push({ inicioISO: cur.inicioISO, fimISO: cur.fimISO, periodoAquisitivo: cur.periodoAquisitivo })
    return acc
  }, {})
}