import { dbGetAll, dbGet, dbPut, dbDelete } from './db'

// Regulamento Interno (PDF em base64) — armazena em 'documentos' com id fixo
const REGULAMENTO_ID = 'regulamento_pdf_b64'

export async function saveRegulamentoPDF(file) {
  const b64DataUrl = await fileToBase64(file) // data URL
  const payload = String(b64DataUrl).split('base64,')[1] || ''
  await dbPut('documentos', { id: REGULAMENTO_ID, b64: payload })
  return true
}

export async function getRegulamentoPDFDataUrl() {
  const item = await dbGet('documentos', REGULAMENTO_ID)
  if (!item || !item.b64) return null
  return `data:application/pdf;base64,${item.b64}`
}

// util
function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result)
    reader.onerror = reject
    reader.readAsDataURL(file)
  })
}

// CRUD de documentos (mem/requ/emenda) todos no store 'documentos'
export async function listDocs(tipo) {
  const all = await dbGetAll('documentos')
  const tab = String(tipo || '').toLowerCase()
  const letter = tab === 'memorandos' ? 'm' : (tab === 'requisicoes' ? 'r' : 'e')
  return (Array.isArray(all) ? all : []).filter(d => {
    const t = String(d.tipo || '').toLowerCase()
    const proto = String(d.protocolo || '')
    const notRegulamento = d.id !== REGULAMENTO_ID
    const matchesTipo = t === tab || t === letter
    const matchesProto = !t && proto.toLowerCase().startsWith(`${letter}-`)
    return notRegulamento && (matchesTipo || matchesProto)
  })
}

export async function saveDoc(tipo, doc) {
  const id = doc.id || `${tipo}-${Date.now()}`
  const next = { ...doc, id, tipo }
  await dbPut('documentos', next)
  return next
}

export async function deleteDoc(tipo, id) {
  await dbDelete('documentos', id)
  return true
}
