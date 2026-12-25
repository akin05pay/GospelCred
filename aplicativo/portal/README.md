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

## Financeiro do servidor

O simulador livre em `/conta` continua independente. Acesse `/financeiro` para operar o livro de homologação. A inicialização importa planos e estornos existentes. Cada evento registra autor, titular, horário, dados e lançamentos em centavos. A gravação usa uma transação por vez e reconstrói o estado pelo histórico. É uma implementação para pequenos testes, sem proteção contra alteração direta no banco. Antes de escalar, valide concorrência no PostgreSQL, auditoria independente, retenção, backups, permissões e desempenho.

### Roteiro de homologação

1. Como cliente, inicie a verificação. Como administrador, veja o identificador e protocolo nos últimos eventos. Registre kyc com o mesmo protocolo e estado aprovado. Para igreja use kyb. Estados de teste incluem pendente, aprovado, recusado e suspenso. Validade da aprovação de 365 dias. Nenhuma validação documental é feita aqui.
2. Registre aporte de R$ 1.000 e reserve R$ 100 em perdas. Conceda R$ 200 em limite. Sobram R$ 700 livres. A reserva é gerencial. Receitas de plano e saldos de clientes não financiam limites automaticamente. O limite depende de decisão manual e cobertura integral. A indicação religiosa não entra no cálculo.
3. Registre pix_entrada, solicite um Pix pelo cliente e simule pix_confirmado ou pix_falhou com valor e protocolo iguais. O campo destino recebe apenas um identificador fictício. Conciliar compara o fluxo líquido Pix acumulado da instituição com o total externo informado. A comparação não cobre o extrato bancário completo.
4. Solicite cartão pelo cliente. Simule emitido, enviado (apenas físico) e ativo com o mesmo protocolo. Registre compra_credito usando um protocolo novo e o protocolo do cartão. A fatura vence dia 10 do mês seguinte em São Paulo. Pague parte ou tudo pelo cliente. Atraso impede novas compras a crédito e aumentos de limite. O saldo vencido é classificado por dias de atraso. Adimplência divide faturas quitadas no prazo pelas que passaram do vencimento.
5. O administrador registra repasse simulado após sete dias com afiliado habilitado e KYB válido. Estorno posterior cria um valor a recuperar. O resultado acumulado deduz despesas registradas, tarifas e comissões das receitas líquidas de estornos. Não inclui automaticamente tributos, perdas efetivas ou juros. Categorias de despesa aceitas são tecnologia, logistica, emissao, licencas, atendimento e outras.
6. O administrador pode publicar em `/transparencia` uma fotografia por mês, a partir de cinco titulares com faturas. Grupos pequenos ocultam os indicadores financeiros. O limiar é experimental e exige revisão de privacidade antes de qualquer divulgação real. A página também responde a Accept application/json.
7. Para monitoramento, execute `.venv/bin/flask --app service monitorar --strict` com as variáveis do servidor. O comando gera JSON e retorna 1 quando há alertas. A execução periódica e o envio de avisos dependem do agendador do ambiente.

### API de teste

GET /api/financeiro retorna os dados do perfil autenticado. POST na mesma rota exige sessão, origem do portal e X-CSRF da página. Exemplo de solicitação de teste em centavos.

```json
{"kind":"pix_solicitado","key":"pedido_001","data":{"ref":"pix_001","destino":"conta_teste","amount":2500}}
```

O administrador informa uid para movimentar outra conta. source assume local ou recebe o identificador do adaptador na abertura de um pedido. Consulte FIELDS e BANK em financeiro.py para campos obrigatórios e eventos permitidos. Reenvie com a mesma key para recuperar o mesmo seq. Conteúdo divergente com a mesma chave retorna 422. Posições cdb, wealth e token_credito servem apenas à consulta simulada, sem custódia, emissão ou negociação.

POST /api/instituicoes/banco recebe eventos de um adaptador de teste. Desativado por padrão. Configure GC_BANK_KEYS no cofre do servidor como objeto JSON com chave banco e campos secret (segredo aleatório exclusivo com pelo menos 32 caracteres), accounts (lista de identificadores autorizados, incluindo sistema apenas para conciliar) e events (lista restrita de operações). Exemplo de corpo para o protocolo anterior, se o pedido foi aberto com source banco.

```json
{"key":"evento_001","uid":"ID_DO_CLIENTE","currency":"BRL","kind":"pix_confirmado","data":{"ref":"pix_001","amount":2500}}
```

Envie Content-Type application/json, X-Timestamp em segundos Unix e X-Signature em hexadecimal minúsculo com HMAC-SHA256 sobre o timestamp ASCII, um ponto e os bytes exatos do corpo. Tolerância de cinco minutos. Use apenas dados sintéticos e protocolos opacos. Nunca envie dados de cartão, documentos, fotos ou credenciais de clientes. Esta interface só recebe eventos normalizados. Para operar será preciso implementar o adaptador de cada parceiro, autenticação exigida, envio de ordens, conciliação independente, tratamento de disputas e homologação jurídica e operacional.
