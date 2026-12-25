# Dados

As migrações aditivas criam gc_private sem modificar dados do piloto. profiles referencia auth.users por coluna UUID gerada. memberships associa um titular, um escopo e uma permissão provisionados externamente. sessions associa o session_id validado à conta. cases tem referência única do provedor e trava de caso ativo. audit recebe eventos com id, versão, origem, horário, titular, organização, correlação, chave opcional de idempotência e detalhes mínimos. Trigger bloqueia alteração, exclusão e truncate. notifications guarda fila, referência de evento, entrega e falha por canal. quotas mantém contadores por janela.

Os modelos em foundation.py geram a base 001. A segunda migração é exclusiva do Supabase. Não há grants para navegador. Não criar cadastro paralelo de sócios, endereços ou documentos antes de definir finalidade, retenção e acesso. Ainda faltam cadastro de organizações com integridade referencial própria, histórico de termos completo e rotina de retenção.
