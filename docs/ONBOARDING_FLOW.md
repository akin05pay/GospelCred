# Jornada

Em /entrar use e-mail sintético permitido. O cadastro configura senha inicial e solicita confirmação por e-mail. Após confirmar, entrar e completar nome, aceite de homologação, telefone e TOTP. A ordem segue as dependências do Supabase Auth. A página recupera estado do servidor após recarregar. O telefone nunca concede autorização financeira. O código de teste e o segredo TOTP não devem ser compartilhados.

A página /onboarding aceita retorno da jornada externa e consulta novamente o servidor. O callback do navegador não comprova identidade. Para PJ o representante deve possuir escopo prévio. As telas estão em português. Falta catálogo de traduções, retomada completa de MFA interrompido e conclusão de redefinição de senha por link seguro. A experiência de nanocrédito e o APK permanecem no simulador.

A API de MFA lista fatores TOTP pendentes do próprio usuário. A tela permite retomar com um código ou cancelar a configuração pendente antes de iniciar outra. O segredo não é recuperado. O cancelamento recusa fatores verificados. A resposta ao desafio deve confirmar o mesmo titular e nível aal2. Contrato testado com mocks, sujeito à confirmação do comportamento do Supabase em staging.
