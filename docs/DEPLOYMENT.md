# Publicação

A branch integracoes-gospel-cred usa função Python explícita para Preview e dependências de requirements.txt. Não substituir main, preview-login ou o domínio público. Configurar projeto isolado ou variáveis específicas da branch. Manter proteção de acesso. Validar migrations, secret scanning e ambiente antes do tráfego externo. A Vercel pode publicar Preview automaticamente via Git. Não há ação para produção.

Executar npm ci e npm run build em aplicativo para atualizar os assets. O HTML integrado consome onboarding.js e onboarding.css de dist. Executar vercel build em cópia limpa com configurações de Preview. Confirmar /api/health, /api/readiness e /entrar. Revisar logs por correlation ID. Observar latência, erros, filas paradas e gastos nos painéis dos fornecedores. Configurar alertas antes de autorizar envios. Referências https://vercel.com/docs/functions/runtimes/python e https://docs.github.com/actions
