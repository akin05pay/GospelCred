export const schema = [
  'CREATE SCHEMA IF NOT EXISTS gospel_privado',
  'REVOKE ALL ON SCHEMA gospel_privado FROM PUBLIC',
  `CREATE TABLE IF NOT EXISTS gospel_privado.interessados (
    email text NOT NULL,
    whatsapp text NOT NULL,
    consentimento text NOT NULL,
    aceito_em timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (email, whatsapp)
  )`,
  'ALTER TABLE gospel_privado.interessados ENABLE ROW LEVEL SECURITY'
]

export const insert = `INSERT INTO gospel_privado.interessados (email, whatsapp, consentimento)
  VALUES ($1, $2, 'v1 - Aviso de lançamento do cartão Gospel Cred por e-mail e WhatsApp')
  ON CONFLICT (email, whatsapp) DO NOTHING`

export function validate(body) {
  if (body?.consent !== true || typeof body.email !== 'string' ||
      typeof body.whatsapp !== 'string' || body.website) return null
  const email = body.email.trim().toLowerCase()
  const phone = body.whatsapp.replace(/[ ()-]/g, '').replace(/^\+?55(?=\d{11}$)/, '')
  if (email.length > 254 || !/^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/.test(email) ||
      !/^[1-9]{2}9\d{8}$/.test(phone)) return null
  return [email, '+55' + phone]
}
