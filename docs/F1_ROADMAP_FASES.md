# F1 — Roadmap de Fases e Portões de Verificação (`AgendaOps AI`)

> Planejamento hierárquico (`F1`–`F5`) seguindo engenharia em grafo, testes automatizados e verificação visual real antes de cada merge em `main`.

## 1. Grafo de dependências

```mermaid
flowchart LR
    F1["F1: Arquitetura, KB, Transbordo & LGPD"] --> F2["F2: Motor Python/SQLite + 150 Atendimentos + Excel"]
    F2 --> F3["F3: Workflows n8n & Make + Testes de Segurança"]
    F2 --> F4["F4: Melhorias V2 + Painel HTML + Gráficos"]
    F3 --> F4
    F3 --> F5["F5: Handover 15 min, Capa 1280x769, CI & Auditor"]
    F4 --> F5
```

---

## 2. Escopo e portões por fase

### `F1` — Arquitetura e Governança ✅
- `F1.1` Inicialização do repositório `agenda-ops-ai-n8n`, `.gitignore` e `README.md`.
- `F1.2` Grafo de 6 camadas, sequência e contratos JSON (`docs/F1_ARQUITETURA_GRAFO.md`).
- `F1.3` KB factual fictícia, 5 gatilhos de transbordo, 8 KPIs e custos (`docs/F1_BASE_CONHECIMENTO_REGRAS.md`).
- `F1.4` Governança WhatsApp (anti-ban) e LGPD Saúde (`docs/F1_GOVERNANCA_WHATSAPP_LGPD.md`).
- **Portão de saída:** 0 links quebrados, Mermaid balanceado, 0 dados pessoais/termos proibidos, PR #1 mergeado.

### `F2` — Motor Python/SQLite/Pydantic + Simulação de 150 Atendimentos ✅
- `F2.1` `pyproject.toml`, `requirements.txt`, `src/models.py`, `src/lgpd_guard.py` (com hash `SHA-256` + mascaramento PII).
- `F2.2` Base factual `data/kb_clinica.json` + buscador determinístico `src/rag_kb.py` citando `doc_id`.
- `F2.3` Banco relacional `SQLite` (`src/agenda_db.py`) com constraint `UNIQUE (profissional_id, data_hora_inicio)` impedindo choque de horário.
- `F2.4` Roteador determinístico `src/router.py` (idempotência, opt-out, mute humano e 5 gatilhos de transbordo) + simulador determinístico (`seed=42`) de **150 atendimentos** + exportação **`outputs/agenda_ops_bi.xlsx`** (4 abas) e CSVs `utf-8-sig`.
- **Portão de saída:** `ruff` limpo + `pytest` validando 0 conflitos de agenda, idempotência, mute humano, 5 gatilhos, RAG factual e anonimização `SHA-256`.

### `F3` — Workflows Exportáveis (`n8n` + `Make`) e Segurança ✅
- `F3.1` `workflows/n8n/agenda_ops_whatsapp_n8n.json` (`active: false`, webhook, idempotência, mute humano, roteador, KB, Calendar, LLM JSON, LGPD, BI).
- `F3.2` `workflows/make/agenda_ops_whatsapp_make_blueprint.json` + `workflows/README_WORKFLOWS.md`.
- `F3.3` `.env.example` + `prompts/agente_atendimento_clinica.md` + `prompts/resumo_transbordo_humano.md`.
- `F3.4` `tests/test_workflow_security.py` auditando conexões, zero segredos, paridade `.env.example` e travas obrigatórias.

### `F4` — Melhorias Consultivas (V2) e Painel Executivo HTML ✅
- `F4.1` `docs/RECOMENDACOES_MELHORIAS_V2.md` (lembrete 24h anti-no-show, triagem de áudio via Whisper, confirmação em 1 toque, dashboards de conversão por canal/horário).
- `F4.2` `src/gerar_painel.py` → `outputs/painel_agenda_ops.html` + 2 gráficos 300 DPI em `outputs/graficos/`.
- **Portão de saída:** inspeção visual real via Chrome headless + `read_file` corrigindo qualquer sobreposição ou corte.

### `F5` — Handover (15 min), Capa `1280×769`, CI e Auditor Independente ✅
- `F5.1` `docs/GUIA_HANDOVER_OPERACAO.md` + `.github/workflows/ci.yml`.
- `F5.2` Capa `1280×769` RGB inspecionada visualmente (`outputs/capa_agenda_ops_1280x769.png`).
- `F5.3` Revisão final por auditor independente (`5/5 PASS`), PR #5 e CI verde em `main`.

---

## 3. Painel de acompanhamento

| Fase | Entregável Principal | Status |
| :--- | :--- | :--- |
| **F1** | Arquitetura em grafo, KB, transbordo, KPIs, WhatsApp/LGPD e roadmap | ✅ Concluída |
| **F2** | Motor SQLite/RAG/Roteador + 150 atendimentos + planilha 4 abas | ✅ Concluída |
| **F3** | `n8n` `.json` + `Make` blueprint + prompts + testes de segurança | ✅ Concluída |
| **F4** | Recomendações V2 + painel HTML + gráficos 300 DPI | ✅ Concluída |
| **F5** | Handover + capa `1280×769` + CI verde + auditoria independente | ✅ Concluída |
