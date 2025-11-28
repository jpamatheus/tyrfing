const fs = require('fs')
const fsp = require('fs/promises')
const path = require('path')

const DATA_DIR = path.join(__dirname, '..', '..', 'sistema_gestao_escolar', 'data')
const FILE_PATH = path.join(DATA_DIR, 'colaboradores.json')

async function readAll() {
  try {
    const raw = await fsp.readFile(FILE_PATH, 'utf-8')
    const data = JSON.parse(raw)
    return Array.isArray(data) ? data : (data.items || [])
  } catch (e) {
    if (e.code === 'ENOENT') {
      await fsp.mkdir(DATA_DIR, { recursive: true })
      await fsp.writeFile(FILE_PATH, '[]', 'utf-8')
      return []
    }
    throw e
  }
}

async function writeAll(items) {
  await fsp.writeFile(FILE_PATH, JSON.stringify(items, null, 2), 'utf-8')
}

exports.handler = async (event) => {
  const method = event.httpMethod
  const id = event.queryStringParameters?.matricula

  try {
    if (method === 'GET') {
      const items = await readAll()
      if (id) {
        const found = items.find(x => String(x.matricula) === String(id))
        return { statusCode: 200, body: JSON.stringify(found || null) }
      }
      return { statusCode: 200, body: JSON.stringify(items) }
    }

    if (method === 'POST') {
      const body = JSON.parse(event.body || '{}')
      const items = await readAll()
      // upsert by matricula
      const idx = items.findIndex(x => String(x.matricula) === String(body.matricula))
      if (idx >= 0) {
        items[idx] = body
      } else {
        items.push(body)
      }
      await writeAll(items)
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    if (method === 'PUT') {
      const body = JSON.parse(event.body || '{}')
      if (!body.matricula) {
        return { statusCode: 400, body: JSON.stringify({ error: 'matricula obrigatória' }) }
      }
      const items = await readAll()
      const idx = items.findIndex(x => String(x.matricula) === String(body.matricula))
      if (idx >= 0) {
        items[idx] = body
      } else {
        items.push(body)
      }
      await writeAll(items)
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    if (method === 'DELETE') {
      if (!id) {
        return { statusCode: 400, body: JSON.stringify({ error: 'matricula obrigatória' }) }
      }
      const items = await readAll()
      const filtered = items.filter(x => String(x.matricula) !== String(id))
      await writeAll(filtered)
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    return { statusCode: 405, body: JSON.stringify({ error: 'Método não permitido' }) }
  } catch (err) {
    return { statusCode: 500, body: JSON.stringify({ error: String(err.message || err) }) }
  }
}