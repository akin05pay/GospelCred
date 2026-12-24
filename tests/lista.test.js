import test from 'node:test'
import assert from 'node:assert/strict'
import {PGlite} from '@electric-sql/pglite'
import {schema,insert,validate} from '../lib/lista.js'
import handler from '../api/interesse.js'

const lead = {email:'Teste@example.invalid',whatsapp:'(11) 91234-5678',consent:true}
test('validação', () => {
  for (const change of [{email:'x'}, {whatsapp:'1199'}, {consent:false}, {website:'spam'}])
    assert.equal(validate({...lead,...change}),null)
  assert.deepEqual(validate(lead),['teste@example.invalid','+5511912345678'])
})
test('inscrição persistida uma vez com consentimento e acesso restrito',async () => {
  const db = new PGlite()
  try {
    for(const sql of schema) await db.exec(sql)
    await db.query(insert,validate(lead))
    await db.query(insert,validate({...lead,whatsapp:'+55 11 91234-5678'}))
    const {rows} = await db.query('select * from gospel_privado.interessados')
    assert.equal(rows.length,1)
    assert.ok(rows[0].aceito_em && rows[0].consentimento.includes('WhatsApp'))
    await db.exec('create role anon; set role anon')
    await assert.rejects(db.query('select * from gospel_privado.interessados'),/permission denied/)
  } finally {await db.close()}
})
test('API recusa inscrição sem consentimento',async () => {
  const res={setHeader(){},status(n){this.code=n;return this},end(){}}
  await handler({method:'POST',headers:{'content-type':'application/json'},body:{...lead,consent:false}},res)
  assert.equal(res.code,400)
})
