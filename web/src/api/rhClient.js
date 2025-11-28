import { dbGetAll, dbGet, dbPut, dbDelete } from './db'

// Cliente de RH via IndexedDB (store 'rh_years')

export async function listYears() {
  return await dbGetAll('rh_years')
}

export async function getYear(ano) {
  return (await dbGet('rh_years', ano)) || null
}

export async function saveYear(item) {
  await dbPut('rh_years', { ...item, ano: String(item.ano) })
  return { ok: true }
}

export async function deleteYear(ano) {
  await dbDelete('rh_years', String(ano))
  return { ok: true }
}