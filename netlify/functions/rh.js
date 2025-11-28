// Função Netlify: CRUD para rh_regras_anuais.json
import { Handler } from '@netlify/functions'
import { readFile, writeFile, mkdir } from 'fs/promises'
import path from 'path'

const filePath = path.resolve(process.cwd(), 'sistema_gestao_escolar', 'data', 'rh_regras_anuais.json')
const dirPath = path.dirname(filePath)

async function ensureDir() {
  try {
    await mkdir(dirPath, { recursive: true })
  } catch {}
}

async function readList() {
  try {
    const raw = await readFile(filePath, 'utf-8')
    const json = JSON.parse(raw || '[]')
    return Array.isArray(json) ? json : []
  } catch {
    return []
  }
}

async function writeList(list) {
  await ensureDir()
  await writeFile(filePath, JSON.stringify(list || [], null, 2), 'utf-8')
}

export const handler = async (event) => {
  try {
    const method = event.httpMethod

    if (method === 'GET') {
      const ano = event.queryStringParameters && event.queryStringParameters.ano
      const list = await readList()
      if (ano) {
        const item = list.find((x) => String(x.ano) === String(ano))
        if (!item) return { statusCode: 404, body: JSON.stringify({ error: 'Ano não encontrado' }) }
        return { statusCode: 200, body: JSON.stringify(item) }
      }
      return { statusCode: 200, body: JSON.stringify(list) }
    }

    if (method === 'POST' || method === 'PUT') {
      const payload = JSON.parse(event.body || '{}')
      if (!payload.ano) return { statusCode: 400, body: JSON.stringify({ error: 'Campo ano é obrigatório' }) }
      const list = await readList()
      const filtered = list.filter((x) => String(x.ano) !== String(payload.ano))
      filtered.push(payload)
      await writeList(filtered)
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    if (method === 'DELETE') {
      const ano = event.queryStringParameters && event.queryStringParameters.ano
      if (!ano) return { statusCode: 400, body: JSON.stringify({ error: 'ano requerido' }) }
      const list = await readList()
      const filtered = list.filter((x) => String(x.ano) !== String(ano))
      await writeList(filtered)
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    return { statusCode: 405, body: JSON.stringify({ error: 'Method not allowed' }) }
  } catch (err) {
    return { statusCode: 500, body: JSON.stringify({ error: err.message }) }
  }
}