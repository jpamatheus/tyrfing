// USO: set NETLIFY_API_TOKEN=... & set SITE_ID=... & node migrate-to-blobs.js
import fs from 'fs'
import path from 'path'
import { getStore } from '@netlify/blobs'

const dataDir = path.resolve(process.cwd(), 'sistema_gestao_escolar', 'data')

async function uploadFile(filename) {
  const name = path.basename(filename, '.json')
  const store = getStore({ name, siteID: process.env.SITE_ID, token: process.env.NETLIFY_API_TOKEN })
  const content = JSON.parse(fs.readFileSync(filename, 'utf-8'))
  // gravar como um índice 'all' (array completo)
  await store.set('all', JSON.stringify(content))
  console.log(`Uploaded ${filename} to store ${name}`)
}

async function main() {
  const files = fs.readdirSync(dataDir).filter(f => f.endsWith('.json'))
  for (const f of files) {
    await uploadFile(path.join(dataDir, f))
  }
}

main().catch(err => { console.error(err); process.exit(1) })