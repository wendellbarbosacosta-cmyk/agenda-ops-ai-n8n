# Guia de Workflows Exportáveis — `n8n` & `Make` (`AgendaOps AI`)

> Fluxos receptivos (janela de 24h) prontos para importação na **conta do contratante**, com **zero credenciais embutidas** e **zero nós de disparo em massa / spam**.

## Arquivos incluídos
- **Principal (`n8n` v1.x):** [agenda_ops_whatsapp_n8n.json](n8n/agenda_ops_whatsapp_n8n.json)
- **Alternativo (`Make` blueprint):** [agenda_ops_whatsapp_make_blueprint.json](make/agenda_ops_whatsapp_make_blueprint.json)
- **Variáveis parametrizadas:** [`.env.example`](../.env.example)
- **Prompts versionados:** [agente_atendimento_clinica.md](../prompts/agente_atendimento_clinica.md) · [resumo_transbordo_humano.md](../prompts/resumo_transbordo_humano.md)

## Importação rápida no `n8n` (3 passos)
1. **Workflows → Import from File** → selecione `workflows/n8n/agenda_ops_whatsapp_n8n.json` (`active: false`).
2. Configure todas as variáveis de `.env.example` e vincule suas próprias credenciais de Google Calendar e Google Sheets.
3. Envie 3 mensagens de teste (1 FAQ de preço, 1 agendamento e 1 gatilho `dor no peito` ou `desconto`) e confirme que a telemetria grava telefone apenas como hash `SHA-256`.

## Importação do blueprint no `Make` (3 passos)
1. Cenário vazio → `...` → **Import Blueprint** → `workflows/make/agenda_ops_whatsapp_make_blueprint.json`.
2. Conecte suas credenciais de Google Calendar, Google Sheets e preencha os placeholders `{{SEU_...}}`.
3. Teste manualmente com `Run once` validando mute humano (`ia_pausada`) e transbordo imediato.

## Travas de segurança auditadas por CI (`pytest`)
- Zero módulos de disparo em massa, SMTP/e-mail ou prospecção fria;
- Zero chaves/tokens hardcoded;
- Presença obrigatória de `message_id`, `PARAR`, `ia_pausada`, `CLINICO_URGENCIA`, `DESCONTO_NEGOCIACAO`, `[REMOVIDO_LGPD]`, `HASH_SALT_BI` e `KB_CONFIDENCE_THRESHOLD`.
