# Gospel Cred • Diagnóstico e sequência

Base 4ff0727 da prévia Flask na Vercel. A main serve a landing estática, com lista de interesse Node/postgres no schema gospel_privado. O ramo app-gospel-cred contém a PWA JavaScript, esbuild, APK WebView e portal Jinja. A prévia inclui o artefato web e uma função Python. Cadastro local, cookies, senhas, passkeys, planos e convites funcionam em teste. O simulador recebe estado do cliente. O livro do servidor, comissões, Pix e cartões são simulações. As contas temporárias dependem da instância. Não importar como identidades verificadas.

Inventário em service.py, financeiro.py e livro.py. gc_accounts, gc_partners, gc_prices, gc_events, gc_plans, gc_challenges, gc_ledger e gc_disclosures pertencem ao piloto. O projeto Supabase indicado pelo proprietário é eeyzqhayislowormvwdy. Sem acesso a catálogo remoto, políticas, ambientes ou workflows. Produção main e prévia preview-login identificadas nas capturas. A consulta de rede retornou 403. Não há prova de configuração de staging. Git remoto disponível. SDKs oficiais consultados localmente em versões supabase-auth 2.34.3, twilio 9.14.1 e @didit-protocol/sdk-node 2.68.0. Revalidar documentação online antes da homologação.

Plano incremental na branch integracoes-gospel-cred
1. Isolar identidade Supabase e tabelas privadas sem migrar dados do piloto.
2. Confirmar telefone via fluxo único do Auth. Normalizar entregas assinadas e consentimentos.
3. Criar sessões hospedadas, registrar transições, revisão independente e auditoria.
4. Integrar segurança, onboarding e painéis com estilos atuais.
5. Exercitar contratos locais, build e migração isolada. Homologação real depende de acesso e autorização. Não promover.
