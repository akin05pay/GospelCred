# Webhooks

Cadastrar URLs públicas HTTPS estáveis do ambiente de teste. Não desativar proteção global da prévia para receber callbacks. Verificar roteamento e origem antes da ativação. Limite de 256 KiB. Confirmar payload mínimo da Didit. Não registrar conteúdo.

Didit aceita status.updated com X-Signature HMAC-SHA256 hexadecimal sobre bytes originais, timestamp inteiro assinado no corpo idêntico ao X-Timestamp, tolerância 300 segundos. Não aceita Simple, V2 isolado nem KYB unsigned. O vínculo vem de session_id salvo pelo servidor. Eventos antigos e transições inválidas não alteram casos. Chave por sessão, estado e horário. Revisão de decisões corrigidas após estado terminal exige conciliação.

Twilio usa RequestValidator com Auth Token da conta, URL exata sem query, todos os campos de formulário e X-Twilio-Signature. Conferir AccountSid e MessageSid. Deduplicação por SID e estado. O callback clássico não garante timestamp. Preservar chaves de deduplicação. SENT não significa DELIVERED. STOP, SAIR e PARAR cancelam o canal associado. Sem reativação automática. Falhas anteriores à gravação do SID precisam de reconciliação. Validar política de retry do provedor e assinatura de cada canal.
