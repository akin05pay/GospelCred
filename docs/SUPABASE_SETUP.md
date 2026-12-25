# Supabase de homologação

Usar um projeto segregado. O identificador informado na conversa não comprova que o banco seja descartável. Antes de migrar, inventariar pg_namespace, pg_policies, grants, storage.buckets, auth.users, extensões e backups. Parar se gc_private já estiver ocupado. Executar 001_private.sql e 002_supabase.sql, uma vez e em ordem, com operador autorizado, após testar restauração. Nunca rodar a inicialização do piloto nesse banco.

Criar papel de aplicação sem superuser, ownership ou BYPASSRLS e sem acesso a auth.users ou à lista de interessados. Para esse papel dedicado, conceder USAGE no schema gc_private, SELECT e INSERT nas tabelas, UPDATE somente em profiles, cases, sessions, notifications e quotas. Criar policies apenas para esse papel, por operação, em janela administrativa. memberships deve ser somente leitura para o portal. A entrega não provisiona o papel remoto. A fronteira entre clientes do servidor é a API. As policies de acesso direto de anon e authenticated permanecem fechadas. Não publicar o schema no PostgREST.

Configurar confirmação de e-mail, URL de retorno de homologação, expiração curta, TOTP, limites, provedor de telefone e proteção antifraude. Validar a configuração de mudança de telefone. O BFF usa chave publicável e bearer do usuário. O bucket privado não recebe uploads nesta fase. Auditar policies preexistentes em storage.objects antes de qualquer uso.

Referências a revalidar em https://supabase.com/docs/guides/auth/phone-login e https://supabase.com/docs/guides/database/postgres/row-level-security
