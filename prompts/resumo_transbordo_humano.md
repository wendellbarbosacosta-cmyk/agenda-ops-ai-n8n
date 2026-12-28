# Prompt — Resumo Factual de Transbordo Humano

> Executado apenas quando um dos 5 gatilhos obrigatórios dispara (`CLINICO_URGENCIA`, `RECLAMACAO_INSATISFACAO`, `DESCONTO_NEGOCIACAO`, `CONVENIO_EXCECAO`, `BAIXA_CONFIANCA_KB` / `PEDIDO_HUMANO`) — gera um cartão curto para a recepção sem expor dados sensíveis brutos.

## Formato do Resumo Interno

```json
{
  "atendimento_id": "AT-000142",
  "telefone_hash_sha256": "a9f8c2...",
  "motivo_transbordo": "CLINICO_URGENCIA",
  "prioridade": "ALTA",
  "ia_pausada": true,
  "resumo_factual": "Paciente relatou sintoma crítico. Orientado a procurar SAMU 192 / UPA e IA pausada aguardando atendimento humano.",
  "acao_sugerida": "Assumir conversa imediatamente no inbox oficial."
}
```
