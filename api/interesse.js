import postgres from 'postgres'
import {schema, insert, validate} from '../lib/lista.js'

let sql, ready
async function database() {
  const url = process.env.POSTGRES_URL || process.env.SUPABASE_DB_URL
  if (!url) throw new Error('Banco não configurado')
  sql ??= postgres(url, {ssl:'verify-full', prepare:false, max:1, idle_timeout:10, connect_timeout:6})
  ready ??= sql.begin(async tx => {
    await tx.unsafe('SELECT pg_advisory_xact_lock(73251001)')
    for (const statement of schema) await tx.unsafe(statement)
  }).catch(error => { ready = undefined; throw error })
  await ready
  return sql
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store')
  if (!['GET','POST'].includes(req.method)) return res.status(405).end()
  let values
  if (req.method === 'POST') {
    if (req.headers['sec-fetch-site'] === 'cross-site' ||
        !/^application\/json(?:;|$)/i.test(req.headers['content-type'] || '')) return res.status(403).end()
    if (Number(req.headers['content-length']) > 2048) return res.status(413).end()
    values = validate(req.body)
    if (!values) return res.status(400).end()
  }
  try {
    const db = await database()
    if (values) await db.unsafe(insert,values)
    else await db.unsafe('SELECT 1 FROM gospel_privado.interessados LIMIT 0')
    return res.status(200).json({ok:true})
  } catch {
    return res.status(503).json({ok:false})
  }
}
