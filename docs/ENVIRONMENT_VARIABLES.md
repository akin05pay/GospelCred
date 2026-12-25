# Configuração por ambiente

Usar .env.example como inventário sem valores reais. Na Vercel limitar cada variável ao projeto e branch de Preview. Não anexar dumps ou arquivos .env em chamados. LOCAL e DEVELOPMENT ficam no piloto isolado. STAGING usa APP_ENV=staging, APP_ORIGIN HTTPS exato sem caminho, APP_DATABASE_URL PostgreSQL, SUPABASE_URL e SUPABASE_PUBLISHABLE_KEY. PGSSLROOTCERT aponta para o certificado quando o sistema não basta. APP_SECRET pertence ao piloto local. Não é usado pelo portal integrado.

STAGING_EMAILS em minúsculas e STAGING_PHONES em E.164 são listas separadas por vírgula sem espaços. OTP_ENABLED, IDENTITY_ENABLED e MESSAGING_ENABLED ficam desativadas por padrão. Somente yes habilita uma função. Cadastro e recuperação podem gerar e-mail ao destinatário permitido quando o Auth está configurado. Manter listas vazias até autorização.

Variáveis Twilio e Didit são apenas de servidor. Usar o cofre de cada ambiente e rotação com registro de responsável. Não é necessária service role, segredo interno compartilhado ou credencial duplicada de Verify. PRODUÇÃO bloqueada. POSTGRES_URL e SUPABASE_DB_URL pertencem à landing independente. GC_BANK_KEYS permanece exclusivo do piloto.
