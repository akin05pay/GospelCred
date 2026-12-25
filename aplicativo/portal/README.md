# Gospel Cred • Portal conectado de teste

O pacote contém dist pronto e o servidor Flask. Use um domínio exclusivo para o portal, fora da landing page e da PWA offline. Não reutilize um domínio com service worker antigo. O HTML único e o APK são simuladores independentes, sem acesso ao portal.

## Rodar no Linux

Na pasta aplicativo, com Python 3.12, OpenSSL e Bash, execute os comandos abaixo. Para um checkout do GitHub sem dist, antes execute npm ci e npm run build com Node 22 ou superior.

```sh
python -m venv portal/.venv
portal/.venv/bin/pip install -r portal/requirements.txt
bash portal/run.sh
```

Abra http://localhost:5180 no computador do servidor. Use localhost exatamente. O servidor cria portal/.secret e portal/portal.db com acesso privado. Não distribua esses arquivos. Crie uma conta com nome, e-mail e celular fictícios. Guarde o código de recuperação. Perder senha e código pode impedir o acesso. Recuperar invalida a chave anterior. Sair encerra todas as sessões desse usuário. A chave de acesso depende do navegador e pode usar PIN, impressão digital ou reconhecimento facial. O aplicativo não recebe biometria.

## Experimentar os três perfis

1. Crie uma conta exclusiva de teste para administrar. Confira que é a conta certa. Em outro terminal, dentro de aplicativo/portal, com o mesmo banco, execute `APP_SECRET="$(cat .secret)" .venv/bin/flask --app service promover gestor@example.invalid`, substituindo o e-mail. Com APP_SECRET externo já exportado, execute apenas `.venv/bin/flask --app service promover gestor@example.invalid`. Entre novamente.
2. Crie uma segunda conta dedicada à igreja sem indicação ou movimentação. Verifique o responsável antes de autorizar seu e-mail em Afiliados. Após novo login, abra o link ou código QR da igreja em outro navegador. Somente pessoas que aceitam a indicação entram no grupo. O primeiro link permanece na sessão até a autenticação. Suspender o convite impede novos acessos pelo link e novas provisões enquanto suspenso.
3. O administrador pode editar valores em reais. Tarifa e comissão iniciais iguais a zero indicam valores indefinidos. Experimente R$ 1 e R$ 2 respectivamente. Uma nova tabela preserva os recibos antigos. A primeira adesão válida elegível provisiona uma comissão fixa. Após estorno integral, outra adesão pode voltar a ser elegível. O portal não paga a igreja. Totais de grupos de uma a quatro pessoas e seus complementos pequenos são suprimidos.
4. No cliente, a carteira simulada começa zerada. Use Receber Pix e confirme uma entrada fictícia. Os planos de oficinas são simulações separadas do saldo, por 30 ou 365 dias, sem renovação automática. Cancele dentro do período para simular a devolução integral. Em Atendimento, envie uma solicitação fictícia e responda pela administração.
5. Em Gestão, simule o lote com 2.000 ou 3.000 cartões. O custo inicial é de R$ 200 mil e o excedente custa R$ 30 por cartão entregue. Cada simulação de distribuição calcula os destinos em centavos e não movimenta recursos.

## Configuração para homologação

- APP_ORIGIN deve ser a origem HTTPS única do portal, sem caminho. BIND define o endereço de escuta do Gunicorn. APP_SECRET deve ser um segredo aleatório persistente com pelo menos 32 caracteres. Não envie segredos ao navegador.
- APP_DATABASE_URL aceita a conexão PostgreSQL do servidor, inclusive do Supabase, com verificação TLS completa. Configure PGSSLROOTCERT com o certificado raiz do provedor e um usuário dedicado. A inicialização cria o esquema gospel_app e as tabelas se ausentes. Não exponha esse esquema via API pública. Use banco de testes. A produção não foi validada.
- READ_WAITLIST=1 habilita somente contagem agregada de gospel_privado.interessados quando existir no mesmo PostgreSQL com permissão de leitura. Nenhum contato da lista vira conta automaticamente.
- Defina APP_ORIGIN antes de divulgar convites. Em domínio novo, cadastre novamente as chaves de acesso. Use proxy HTTPS e controle de requisições adequado. O limitador atual é local a um processo.
- A carteira guarda um retrato das simulações enviado pelo cliente com controle de versão. Não é um livro contábil de produção. Não use dados reais. Ainda são necessários verificação de e-mail e celular, KYC externo, auditoria, monitoramento, política de retenção e exclusão, revisão contratual e integração com emissor e PSP.
- Roadmap posterior inclui Pix e cartões reais, conciliação e reembolsos, tarifas homologadas, cobrança recorrente autorizada, oficinas, benefícios, contribuição voluntária e indicação elegível. Seguros, telemedicina, cartão internacional e investimentos dependem de viabilidade regulatória e comercial. Nada disso é oferecido como contratação real neste pacote.

## Testar
Na pasta portal, `.venv/bin/python -m unittest -v` usa SQLite em memória. Na raiz de aplicativo, `node --test src/account.test.js` testa o motor da carteira. Para reproduzir o teste de interface, use Playwright com Chromium instalado e uma instância descartável em localhost:5180. O teste cria uma conta fictícia.
