import { dbGet, dbPut } from './db'

// Cliente de configurações com fallback para localStorage
const FN_URL = '/.netlify/functions/configuracoes'

const IDB_STORE = 'configuracoes'
const SINGLETON_ID = 'syscfg'
const LS_KEY = 'configuracoesSistema'

// Leitura de configurações via IndexedDB, com migração automática de localStorage
export async function getConfig() {
  try {
    const stored = await dbGet(IDB_STORE, SINGLETON_ID)
    if (stored) {
      const { id, ...rest } = stored
      return rest
    }
    // Migração a partir do localStorage (se existir)
    try {
      const raw = localStorage.getItem(LS_KEY)
      const json = raw ? JSON.parse(raw) : null
      if (json) {
        await dbPut(IDB_STORE, { id: SINGLETON_ID, ...json })
        return json
      }
    } catch {}
    return null
  } catch {
    return null
  }
}

// Escrita de configurações via IndexedDB
export async function saveConfig(config) {
  try {
    await dbPut(IDB_STORE, { id: SINGLETON_ID, ...config })
    return { ok: true }
  } catch {
    return { ok: false }
  }
}