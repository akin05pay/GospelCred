# Gospel Cred • Arquitetura

O portal de homologação usa a mesma aplicação Flask/Jinja, identidade visual e empacotamento da prévia, com uma fábrica de aplicação isolada em aplicativo/portal/integrated.py. A função api/index.py seleciona apenas staging. A versão local em service.py permanece separada, com senhas fictícias, passkeys, simulador e painéis de teste. Não compartilhar tokens, tabelas ou credenciais entre os dois ambientes. A landing em main e a prévia preview-login permanecem independentes.

providers.py concentra HTTP, assinaturas e normalização. foundation.py declara as tabelas SQLAlchemy. A fábrica aceita adaptadores injetados em testes. contracts.py delimita contratos financeiros sem implementações. Somente o Supabase Auth estabelece identidade no ambiente integrado. A autorização para dinheiro real é sempre falsa.

Processamento síncrono de webhooks curtos. A transação de domínio inclui histórico e notificações. O worker processa fora da requisição. A tabela de notificações exerce a função de outbox. Não há barramento distribuído, Realtime ou Edge Functions ativados. O portal atualiza dados sob demanda.
