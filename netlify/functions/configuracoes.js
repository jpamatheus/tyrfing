// Função Netlify: leitura/escrita de configuracoes.json
import { Handler } from '@netlify/functions'
import { readFile, writeFile, mkdir } from 'fs/promises'
import path from 'path'

const filePath = path.resolve(process.cwd(), 'sistema_gestao_escolar', 'data', 'configuracoes.json')
const dirPath = path.dirname(filePath)

async function ensureDir() {
  try {
    await mkdir(dirPath, { recursive: true })
  } catch {}
}

export const handler = async (event) => {
  try {
    const method = event.httpMethod

    if (method === 'GET') {
      const raw = await readFile(filePath, 'utf-8')
      return { statusCode: 200, body: raw }
    }

    if (method === 'PUT') {
      await ensureDir()
      const payload = event.body || '{}'
      await writeFile(filePath, payload, 'utf-8')
      return { statusCode: 200, body: JSON.stringify({ ok: true }) }
    }

    return { statusCode: 405, body: JSON.stringify({ error: 'Method not allowed' }) }
  } catch (err) {
    // Se não existir, retorna padrão vazio
    if (event.httpMethod === 'GET') {
      return {
        statusCode: 200,
        body: JSON.stringify({
          geral: {
            instituicao: '', cnpj: '', telefone: '', email: '', liderDiretor: '',
            cep: '', logradouro: '', numero: '', complemento: '', bairro: '', cidade: '', estado: ''
          },
          cargaHoraria: {
            segunda: '00:00', terca: '00:00', quarta: '00:00', quinta: '00:00',
            sexta: '00:00', sabado: '00:00', domingo: '00:00'
          },
          contratos: []
        })
      }
    }
    return { statusCode: 500, body: JSON.stringify({ error: err.message }) }
  }
}