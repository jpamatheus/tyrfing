import { dbGetAll, dbGet, dbPut, dbDelete } from './db'

// Setores e códigos de vinculação
export const SETOR_CODES = {
  Zerotes: 101,
  Edax: 102,
  'Ordo Draconum': 103,
  Anansis: 104,
}
export function setorCode(setor) {
  const k = String(setor || '').trim()
  return SETOR_CODES[k] || 0
}

// Máscara e geração de número do processo
export function maskNumeroProcesso(v) {
  const digits = String(v || '').replace(/\D+/g, '').slice(0, 7 + 2 + 4 + 3 + 4)
  const p1 = digits.slice(0, 7).padEnd(7, '0')
  const p2 = digits.slice(7, 9).padEnd(2, '0')
  const p3 = digits.slice(9, 13).padEnd(4, '0')
  const p4 = digits.slice(13, 16).padEnd(3, '0')
  const p5 = digits.slice(16, 20).padEnd(4, '0001')
  return `${p1}-${p2}.${p3}.${p4}.${p5}`
}

export async function gerarNumeroProcesso({ dataInicioISO, setorVinculo }) {
  const list = await dbGetAll('processos')
  const ano = String(dataInicioISO || '').slice(0, 4) || new Date().getFullYear()
  const vinc = String(setorCode(setorVinculo)).padStart(3, '0')
  let uniq
  const used = new Set(list.map(p => String(p.numero)))
  for (let tries = 0; tries < 1000; tries++) {
    const p1 = Math.floor(Math.random() * 10_000_000).toString().padStart(7, '0')
    const p2 = Math.floor(Math.random() * 100).toString().padStart(2, '0')
    const cand = `${p1}-${p2}.${ano}.${vinc}.0001`
    if (!used.has(cand)) { uniq = cand; break }
  }
  return uniq || `${'0'.repeat(7)}-00.${String(ano).padStart(4, '0')}.${vinc}.0001`
}

// Protocolo de documentos do processo: "AAAA.DDDDD-DD"
export async function gerarProtocoloDocumento(ano, existentes = null) {
  const base = Array.isArray(existentes) ? existentes : await dbGetAll('processos')
  const year = String(ano || new Date().getFullYear()).padStart(4, '0')
  const used = new Set(
    base
      .map(d => String(d?.protocolo || ''))
      .filter(p => p.startsWith(`${year}.`))
  )
  let cand = ''
  for (let tries = 0; tries < 5000; tries++) {
    const seq = Math.floor(Math.random() * 100000).toString().padStart(5, '0')
    const suf = Math.floor(Math.random() * 100).toString().padStart(2, '0')
    const p = `${year}.${seq}-${suf}`
    if (!used.has(p)) { cand = p; break }
  }
  if (!cand) {
    const tail = String(Date.now()).slice(-7)
    const seq = tail.slice(0, 5).padStart(5, '0')
    const suf = tail.slice(5, 7).padStart(2, '0')
    cand = `${year}.${seq}-${suf}`
  }
  return cand
}

// CRUD
export async function listProcessos() {
  return await dbGetAll('processos')
}

export async function getProcesso(id) {
  const byId = await dbGet('processos', id)
  if (byId) return byId
  const list = await dbGetAll('processos')
  return list.find(p => String(p.numero) === String(id)) || null
}

export async function saveProcesso(proc) {
  const copy = { ...proc }
  if (!copy.numero) {
    copy.numero = await gerarNumeroProcesso({ dataInicioISO: copy.dataInicio, setorVinculo: copy.setorJulgador })
  }
  copy.id = copy.id || copy.numero
  await dbPut('processos', copy)
  return copy
}

export async function deleteProcesso(id) {
  await dbDelete('processos', id)
  return { ok: true }
}