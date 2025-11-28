// Função Netlify: API REST para 'alunos'
import { Handler } from '@netlify/functions' // para tipagem (opcional)
import { getStore } from '@netlify/blobs'

const storeName = 'alunos' // store que conterá um arquivo com key 'all' ou registros por id

const getStoreInstance = async () => {
  // Em production no Netlify, getStore('alunos') funciona sem parâmetros.
  try {
    return getStore(storeName)
  } catch (err) {
    // Fallback: tente com variáveis de ambiente (útil para execução local)
    const siteID = process.env.SITE_ID || process.env.NETLIFY_SITE_ID
    const token = process.env.NETLIFY_API_TOKEN
    return getStore({ name: storeName, siteID, token })
  }
}

export const handler = async (event) => {
  const store = await getStoreInstance()

  try {
    const method = event.httpMethod
    if (method === 'GET') {
      const id = event.queryStringParameters && event.queryStringParameters.id
      if (id) {
        const item = await store.get(id)
        if (item === null) return { statusCode: 404, body: JSON.stringify({ error: 'Aluno não encontrado' }) }
        return { statusCode: 200, body: typeof item === 'string' ? item : JSON.stringify(item) }
      } else {
        // lista todos - assumindo que mantemos índice 'all' com array
        const all = await store.get('all')
        return { statusCode: 200, body: JSON.stringify(all || []) }
      }
    }

    if (method === 'POST') {
      const payload = JSON.parse(event.body || '{}')
      // gerar id se necessário
      const id = payload.id || `al_${Date.now()}`
      await store.set(id, JSON.stringify(payload))
      // atualizar índice 'all' (simples: re-obter e inserir)
      const allRaw = await store.get('all')
      const all = Array.isArray(allRaw) ? allRaw : (allRaw ? JSON.parse(allRaw) : [])
      all.push(payload)
      await store.set('all', JSON.stringify(all))
      return { statusCode: 201, body: JSON.stringify({ id }) }
    }

    if (method === 'PUT') {
      const payload = JSON.parse(event.body || '{}')
      const id = payload.id
      if (!id) return { statusCode: 400, body: JSON.stringify({ error: 'ID requerido' }) }
      await store.set(id, JSON.stringify(payload))
      // atualizar índice (substituir)
      const allRaw = await store.get('all')
      const all = Array.isArray(allRaw) ? allRaw : (allRaw ? JSON.parse(allRaw) : [])
      const idx = all.findIndex(a => a.id === id)
      if (idx >= 0) { all[idx] = payload } else { all.push(payload) }
      await store.set('all', JSON.stringify(all))
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    if (method === 'DELETE') {
      const id = event.queryStringParameters && event.queryStringParameters.id
      if (!id) return { statusCode: 400, body: JSON.stringify({ error: 'ID requerido' }) }
      await store.delete(id)
      // atualizar índice
      const allRaw = await store.get('all')
      const all = Array.isArray(allRaw) ? allRaw : (allRaw ? JSON.parse(allRaw) : [])
      const newAll = all.filter(a => a.id !== id)
      await store.set('all', JSON.stringify(newAll))
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    return { statusCode: 405, body: JSON.stringify({ error: 'Method not allowed' }) }
  } catch (err) {
    return { statusCode: 500, body: JSON.stringify({ error: err.message, stack: err.stack }) }
  }
}