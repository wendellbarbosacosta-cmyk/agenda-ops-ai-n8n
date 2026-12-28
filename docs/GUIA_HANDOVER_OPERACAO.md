# Guia de Handover e Operação (15 Minutos) — `AgendaOps AI`

> Roteiro prático para transferir o atendimento WhatsApp + Google Calendar + RAG + BI para a **própria conta do contratante**, sem dependência de credenciais do desenvolvedor e em conformidade com a **LGPD (Art. 11)**.

## 1. Transferência em 3 passos (Zero *lock-in*)

1. **Importar o workflow (`3 min`):**
   - `n8n`: **Workflows → Import from File** → [agenda_ops_whatsapp_n8n.json](../workflows/n8n/agenda_ops_whatsapp_n8n.json) (`active: false`).
   - `Make`: cenário vazio → `...` → **Import Blueprint** → [agenda_ops_whatsapp_make_blueprint.json](../workflows/make/agenda_ops_whatsapp_make_blueprint.json).
2. **Configurar credenciais próprias (`7 min`):** preencha todas as variáveis de [`.env.example`](../.env.example) (`WHATSAPP_API_URL`, `WHATSAPP_TOKEN`, `GOOGLE_CALENDAR_ID`, `GOOGLE_SHEETS_SPREADSHEET_ID`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `HASH_SALT_BI`, `KB_CONFIDENCE_THRESHOLD`).
3. **Teste controlado com 3 mensagens (`5 min`):**
   - 1 FAQ de preço (`KB-SERV-001` = R\$ 160);
   - 1 agendamento válido + reenvio do mesmo `message_id` (confirmar idempotência);
   - 1 gatilho `dor no peito` ou `desconto` (confirmar pausa `ia_pausada = true` e `0` chamada LLM).

## 2. Protocolo da recepção humana
- Sempre que um contato cair em transbordo, a IA fica em silêncio até liberação manual explícita.
- Para qualquer exceção clínica, de convênio ou de preço, o humano assume no inbox oficial e registra a conclusão.

## 3. Troubleshooting rápido

| Sintoma | Causa | Ação |
| :--- | :--- | :--- |
| Resposta duplicada | `message_id` não mapeado no webhook | Conferir campo `body.message_id` no nó `Idempotencia` |
| IA não responde após teste | Contato ficou em `ia_pausada = true` ou `opt_out` | Resetar status do contato no `staticData` / banco |
| Excesso de transbordos `BAIXA_CONFIANCA_KB` | Dúvidas novas fora da KB | Atualizar `data/kb_clinica.json` com novo `doc_id` |

## 4. Checklist LGPD pós-entrega
- [ ] Contratante confirmou recebimento e execução na própria conta (`n8n`/`Make`).
- [ ] Logs/caches locais (`data/cache/` e bancos `.db` de teste) removidos pelo prestador.
- [ ] Retenção curta de execuções configurada no `n8n` (ex.: 7 dias para dados operacionais).
- [ ] Telefones nos relatórios de BI permanecem anonimizados via hash `SHA-256`.
- [ ] Repositório de portfólio mantém **exclusivamente dados sintéticos**.
