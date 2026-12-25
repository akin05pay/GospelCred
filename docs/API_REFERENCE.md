# API de homologação

Prefixo /api. Enviar JSON e Origin idêntico ao portal para alterações. Cookie HttpOnly seguro de sessão. Erros usam erro e X-Correlation-ID. 401 requer login, 403 autorização, 409 conflito, 429 limite e 503 configuração ou indisponibilidade.

| Método | Caminho | Entrada ou finalidade |
|---|---|---|
| POST | auth/signup, auth/login, auth/recovery | email e password, somente email na recuperação |
| POST | auth/logout | objeto vazio |
| GET | auth/session, customers/me, customers/permissions, customers/requirements, customers/verification | resumo do onboarding do titular |
| PATCH | customers/me | name e terms, sem atribuição de papel |
| POST | auth/otp/send, auth/otp/resend, auth/otp/verify | phone, code somente na verificação |
| GET | security/mfa, security/events, security/devices, security/sessions | fatores e sessões do titular |
| POST | security/step-up | enroll verdadeiro ou factor e code |
| DELETE | security/sessions/{id}, security/devices/{id} | corpo vazio JSON, requer aal2 |
| POST | kyc/session, kyc/retry, kyb/session | aal2, nome, telefone, aceite e org na query para PJ |
| GET | kyc/status, kyc/history, kyb/status, kyb/requirements | status e requisitos |
| GET | notifications, notifications/unread, notifications/preferences | histórico do titular |
| PATCH | notifications/preferences | sms e whatsapp booleanos |
| POST | notifications/read | id |
| GET | compliance/cases, compliance/cases/{id}, compliance/customer/{id} | query org e permissão inspect |
| POST | compliance/cases/{id}/review, compliance/cases/{id}/escalate | query org, reason e decision, permissão review |
| GET | admin/integrations/status, admin/communications | monitor no escopo platform |
| POST | webhooks/didit, webhooks/twilio/status, webhooks/twilio/inbound | assinatura específica do fornecedor |
| GET | health, readiness | processo e pré-condições locais |

A presença de configuração não comprova conexão. Readiness verifica tabela e configuração, sem aferir envio ou disponibilidade de todos os fornecedores.
