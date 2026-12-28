# F1 — Governança WhatsApp (Anti-Ban) e LGPD (Saúde)

> Controles técnicos obrigatórios para evitar bloqueio de número no WhatsApp, proteger dados pessoais/sensíveis sob a **LGPD (Lei nº 13.709/2018, Art. 11)** e garantir entrega sem dependência das credenciais do prestador.

## 1. Regras anti-ban e qualidade de operação no WhatsApp

1. **Somente atendimento receptivo na janela de 24h:** o fluxo responde exclusivamente mensagens iniciadas pelo paciente. **Não** existe nó de disparo em massa ou prospecção ativa no workflow.
2. **Idempotência de webhook (`message_id`):** provedores reenviam webhooks em caso de latência; gravar e checar `message_id` antes de processar impede respostas duplicadas.
3. **Mute humano imediato (`ia_pausada = true`):** quando a recepção assume uma conversa (ou um gatilho de transbordo dispara), a IA silencia naquele contato até liberação manual explícita.
4. **Opt-out instantâneo (`PARAR` / `SAIR`):** reconhece pedido de encerramento, grava `opt_out = true` e interrompe qualquer automação futura.
5. **Fallback elegante:** se o LLM ou Calendar falhar/der timeout, transfere suavemente ao atendimento humano em vez de expor erro técnico.

---

## 2. Proteção de dados sensíveis de saúde (LGPD Art. 11)

| Controle | Como é aplicado no `AgendaOps AI` |
| :--- | :--- |
| **Zero diagnóstico clínico** | Regra determinística `CLINICO_URGENCIA` bloqueia sintomas críticos e o prompt proíbe conselhos médicos/prescrições. |
| **Anonimização em BI (`SHA-256`)** | Telefones reais são convertidos em hash truncado `SHA-256` antes de gravar `resultados_atendimentos.csv` e `painel_agenda_ops.html`. |
| **Redação automática de PII em logs** | CPF, celulares adicionais e e-mails pessoais detectados em texto livre são substituídos por `[REMOVIDO_LGPD]`. |
| **Minimização** | A base de agenda guarda apenas `slot_id`, `especialidade`, `profissional_id`, `status` e identificador hash no dataset analítico. |
| **Retenção controlada** | Checklist de handover orienta limpar caches locais (`data/cache/`) e configurar retenção curta de logs de execução no `n8n`. |

---

## 3. Entrega *zero lock-in* e travas de CI (`F3`)

- Todas as credenciais usam variáveis parametrizadas via `.env.example` (`WHATSAPP_API_URL`, `WHATSAPP_TOKEN`, `GOOGLE_CALENDAR_ID`, `LLM_API_KEY`, `HASH_SALT_BI`, etc.).
- O teste automatizado `tests/test_workflow_security.py` (na `F3`) vai falhar o CI se encontrar:
  - qualquer módulo de disparo em massa / spam / e-mail SMTP / lista fria;
  - qualquer chave ou token em texto puro (`sk-...`, `AIza...`, `EAAG...`, `ghp_...`);
  - ausência das travas `ia_pausada`, `PARAR`, `message_id` ou `[REMOVIDO_LGPD]` no workflow `n8n`.
