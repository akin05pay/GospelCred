Para contas individuais, igrejas e administração, consulte [portal/README.md](portal/README.md).

# Gospel Cred • aplicação de demonstração

Aplicação independente da página de interesse. O domínio final ainda está em aberto. Para hospedagem, use outro projeto HTTPS, publique o conteúdo do ZIP Web na raiz e mantenha o projeto da landing page inalterado. A opção Mais oferece o instalador quando o pacote está disponível em HTTPS. O APK incorpora a interface, sem permissão de internet, sem precisar de domínio ou de loja.

## Experimente

- A conta de Maria começa com R$ 1.267,50 de saldo fictício e nenhum limite. Em Receber, informe um valor, copie o código antes de confirmar e use em outra instância de teste para exercitar o leitor de texto. Não existe comunicação entre aparelhos. Cada lançamento é uma simulação local.
- Em Cartões, experimente bloquear o físico, selecionar o virtual, simular limite em Limite e fatura, comprar e pagar a fatura. A entrega é ilustrativa. Mais permite reiniciar a demonstração.
- O arquivo HTML independente deve ser aberto em navegador com JavaScript e armazenamento local permitidos. A versão PWA requer HTTPS ou localhost e uma primeira visita online. Não envie dados pessoais, documentos, chaves Pix ou pagamentos reais.
- No Android 8 ou superior use WebView atualizado. Baixe o APK, confira o SHA-256 e abra o instalador. Se o aparelho exigir, autorize temporariamente a fonte do arquivo e revogue a autorização após instalar. A chave é exclusiva do demonstrador. Não reutilizar em produção.

## Reproduzir

Use Node 22+ e npm ci nesta pasta. npm run build monta dist para a web. Teste com node --test src/account.test.js e python -m http.server 8686 --directory dist. Para testes de navegador execute python test-browser.py com Playwright e Chromium instalados.

Para gerar os três formatos, configure TOOLS como o diretório do Android Build Tools 35.0.0 e ANDROID_JAR como o caminho para platforms/android-35/android.jar. Use JDK 21, openssl, zip e bash release.sh. O instalador assinado sai em build e dist. O arquivo HTML único fica em build. Preserve a chave e a senha locais em build em armazenamento protegido para futuras atualizações do APK. Não distribua a pasta build inteira. Publique somente dist. O ZIP de hospedagem já inclui o instalador.

## Limites

A conta não usa o banco de contatos da landing page. Não há autenticação real, validação de identidade, emissão, empréstimo, transferência, pagamento, coleta de contatos ou doação. O botão de ocultar valores afeta o resumo e não protege o histórico. Os códigos QR são fictícios. O aplicativo persiste dados apenas no armazenamento local do perfil. A integração real exigirá servidor com autenticação, autorização, ledger transacional, conciliação do PSP, contratos com emissor, política de privacidade e homologação.
