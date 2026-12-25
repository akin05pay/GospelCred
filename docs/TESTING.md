# Validação

Para testes do piloto e integração, instalar aplicativo/portal/requirements.txt em venv isolado e usar python -m unittest discover -s aplicativo/portal -p 'test_*.py'. Adicionar Playwright e Chromium para python aplicativo/portal/browser_staging.py. O navegador usa Flask test_client interceptado, dados artificiais e Auth simulado, sem testar infraestrutura TLS, cookies de proxy ou entregas reais.

Na raiz, npm ci e npm test executam lista e PGlite descartável com stubs de auth.users e storage.buckets. node --test aplicativo/src/*.test.js cobre carteira e nanocrédito. Conferir .github/workflows/integracoes.yml. Usar somente secrets de teste autorizados na etapa posterior. Testar em staging ausência de confirmação, expiração, MFA, mudança de sessão, múltiplas organizações, negação de writes diretos, reenvio de webhooks, canal indisponível e consentimento revogado. Não enviar a clientes reais.
