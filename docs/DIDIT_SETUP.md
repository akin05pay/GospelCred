# Gospel Cred • Identidade

Validar no console os fluxos da aplicação sandbox de PF e PJ, domínio exato da página hospedada, documentos aceitos e recursos contratados. Não assumir disponibilidade de RG, CNH, passaporte, prova de vida, comparação facial, PEP, sanções ou KYB. Confirmar que KYB usa o contrato de sessão hospedada antes de habilitá-lo. Usar apenas documentação sintética autorizada em sandbox.

POST https://verification.didit.me/v3/session/ com x-api-key, workflow_id, vendor_data aleatório e callback HTTPS para onboarding. O portal valida a URL de destino contra DIDIT_HOST e conserva somente identificadores e estados. Pendente de homologação com o fornecedor. Testar encerramento do navegador e recuperação de sessão. Uma sessão já criada não gera automaticamente nova cobrança. A recuperação da URL perdida ainda exige suporte.

Fonte consultada no registro oficial do pacote @didit-protocol/sdk-node 2.68.0, README e implementação de webhooks. Revalidar https://docs.didit.me antes de habilitar.
