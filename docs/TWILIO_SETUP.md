# Gospel Cred • Comunicações

Configurar Twilio Verify dentro do Supabase Auth com o serviço de verificação autorizado. Não colocar o SID de Verify no portal. O fluxo PUT user e POST verify de phone_change pertence ao Auth. Confirmar compatibilidade com o projeto e expiração do provedor. Limites adicionais locais de 60 segundos entre pedidos, três por número/hora, vinte por dia no ambiente e cinco tentativas por desafio de cinco minutos. O número é celular brasileiro E.164. Habilitar Fraud Guard, controles geográficos e orçamento no provedor. Não confiar nos limites do portal para chamadas feitas diretamente ao Auth.

Para avisos, configurar uma subconta de testes com Messaging Service, remetentes habilitados e templates Content aprovados por canal. A chave de API envia e o Auth Token valida callbacks. Ativar opt-out avançado. Somente templates são usados, mesmo na janela de atendimento. Não enviar marketing. Bloquear WhatsApp até confirmar autorização e remetente. Não há evidência de saldo, compra ou entrega. STAGING_PHONES deve conter exclusivamente destinos controlados autorizados.

Após autorização de teste, o operador pode agendar uma execução serial de flask --app api.index dispatch-one por item com ambiente configurado. Não instalar scheduler em produção. O worker ignora contatos sem consentimento. Erro incerto fica UNKNOWN e exige conciliação antes de eventual reenvio. Não há envio externo em testes automáticos.
Referências https://www.twilio.com/docs/usage/webhooks/webhooks-security e https://www.twilio.com/docs/verify
