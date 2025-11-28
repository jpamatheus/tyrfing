import { dbGetAll, dbGet, dbPut, dbDelete } from './db'

// Turmas via IndexedDB (store 'turmas')

export async function listTurmas() {
  return await dbGetAll('turmas')
}

export async function getTurma(id) {
  return (await dbGet('turmas', id)) || null
}

export async function saveTurma(item) {
  await dbPut('turmas', { ...item, id: String(item.id) })
  return item
}

export async function deleteTurma(id) {
  await dbDelete('turmas', String(id))
  return { ok: true }
}

// Zera os alunos cadastrados em todas as turmas (para reprocessar contratos atuais)
export async function resetAlunosTurmas() {
  const all = await dbGetAll('turmas')
  const list = Array.isArray(all) ? all : []
  for (const t of list) {
    const next = { ...t, alunos: [] }
    await dbPut('turmas', { ...next, id: String(next.id) })
  }
  return { ok: true, count: list.length }
}