import { dbGetAll, dbGet, dbPut } from './db'

export async function listReunioes() {
  return await dbGetAll('reunioes')
}

export async function getReuniao(id) {
  return (await dbGet('reunioes', id)) || null
}

export async function gerarProximoProtocolo(ano, existentes = null) {
  const list = Array.isArray(existentes) ? existentes : await dbGetAll('reunioes')
  const doAno = list.filter(x => String(x.ano) === String(ano))
  const seq = doAno.length + 1
  const seqStr = String(seq).padStart(3, '0')
  return `${seqStr}.${ano}`
}

export async function saveReuniao(item) {
  const copy = { ...item }
  if (!copy.id) {
    const ano = String(copy.dataReuniao || '').slice(0, 4)
    copy.ano = ano
    copy.protocolo = await gerarProximoProtocolo(ano)
    copy.id = copy.protocolo
  } else {
    copy.ano = copy.ano || String(copy.protocolo || '').split('.')[1]
  }
  await dbPut('reunioes', copy)
  return copy
}