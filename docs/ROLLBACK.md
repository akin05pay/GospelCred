# Reversão

1. Suspender o worker, desativar os três canais de saída, esvaziar listas de teste e bloquear entrada no projeto isolado.
2. Preservar registros de auditoria e conciliar itens SENDING e UNKNOWN antes de qualquer reprocessamento.
3. Reverter apenas a prévia para um commit de homologação compatível. Se não existir, manter indisponível. Não apontar o simulador ao banco de homologação.
4. Revogar grants e credenciais da versão afetada. Não apagar tabelas. Se necessário restaurar backup em banco separado e validar integridade antes de trocar a conexão.
5. Validar isolamento, autenticação e indicadores de saúde novamente. Registrar operador, horários e decisão.
