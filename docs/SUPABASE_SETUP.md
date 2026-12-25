# Supabase de homologação

Usar um projeto segregado. O identificador informado na conversa não comprova que o banco seja descartável. Antes de migrar, inventariar pg_namespace, pg_policies, grants, storage.buckets, auth.users, extensões e backups. Parar se gc_private já estiver ocupado. Executar 001_private.sql e 002_supabase.sql, uma vez e em ordem, com operador autorizado, após testar restauração. Nunca rodar a inicialização do piloto nesse banco.

Provisionar um login exclusivo gc_portal_staging sem superuser, ownership, memberships, BYPASSRLS ou grants anteriores. Executar 003_portal.sql com o operador administrativo. A migração concede leitura de memberships sem escrita, auditoria apenas para inserir e consultar e acesso operacional sem DELETE nas demais tabelas. Usar o login dedicado em APP_DATABASE_URL, nunca o administrador. A fronteira entre clientes do servidor é a API. As policies de acesso direto de anon e authenticated permanecem fechadas. Não publicar o schema no PostgREST.

Configurar confirmação de e-mail, URL de retorno de homologação, expiração curta, TOTP, limites, provedor de telefone e proteção antifraude. Validar a configuração de mudança de telefone. O BFF usa chave publicável e bearer do usuário. O bucket privado não recebe uploads nesta fase. Auditar policies preexistentes em storage.objects antes de qualquer uso.

Referências a revalidar em https://supabase.com/docs/guides/auth/phone-login e https://supabase.com/docs/guides/database/postgres/row-level-security
