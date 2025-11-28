import { dbGetAll, dbGet, dbPut } from './db'

// Cliente de alunos com IndexedDB

export async function listarAlunos() {
  const list = await dbGetAll('alunos')
  return Array.isArray(list) ? list : []
}

export function gerarProximaMatricula(existingList) {
  const list = Array.isArray(existingList) ? existingList : []
  const nums = list
    .map(a => (a.matricula || ''))
    .map(m => {
      const match = /^MAH(\d{4})$/.exec(m)
      return match ? parseInt(match[1], 10) : 0
    })
  const max = nums.length ? Math.max(...nums) : 0
  const next = (max + 1).toString().padStart(4, '0')
  return `MAH${next}`
}

export async function obterAluno(matricula) {
  const item = await dbGet('alunos', matricula)
  return item || null
}

export async function atualizarAluno(aluno) {
  const payload = { ...aluno, id: aluno.matricula }
  await dbPut('alunos', payload)
  try {
    const raw = localStorage.getItem('alunos_db')
    const db = raw ? JSON.parse(raw) : {}
    db[String(payload.matricula)] = payload
    localStorage.setItem('alunos_db', JSON.stringify(db))
  } catch {}
  return { ok: true }
}

export async function criarAluno(aluno) {
  const payload = { ...aluno, id: aluno.matricula }
  await dbPut('alunos', payload)
  try {
    const raw = localStorage.getItem('alunos_db')
    const db = raw ? JSON.parse(raw) : {}
    db[String(payload.matricula)] = payload
    localStorage.setItem('alunos_db', JSON.stringify(db))
  } catch {}
  return payload
}

export async function desvincularContratosDeTodosAlunos() {
  // Carrega todos os alunos da store
  const lista = await dbGetAll('alunos');
  const arr = Array.isArray(lista) ? lista : [];

  // Limpa os campos de contrato e persiste
  for (const a of arr) {
    const next = { ...a };
    delete next.contrato;
    delete next.contratos;
    await dbPut('alunos', { ...next, id: next.matricula });

    // Mantém coerente o cache em localStorage (se existente)
    try {
      const raw = localStorage.getItem('alunos_db');
      const db = raw ? JSON.parse(raw) : {};
      if (db[String(next.matricula)]) {
        const copy = { ...db[String(next.matricula)] };
        delete copy.contrato;
        delete copy.contratos;
        db[String(next.matricula)] = copy;
        localStorage.setItem('alunos_db', JSON.stringify(db));
      }
    } catch {}
  }

  return { ok: true, count: arr.length };
}