# AgendaOps AI — Atendimento WhatsApp com IA, Google Calendar, RAG Factual e BI

> **Projeto autoral de portfólio** demonstrando uma arquitetura híbrida, segura e em conformidade com a **LGPD** para atendimento via **WhatsApp**, respostas factuais baseadas em base de conhecimento (`RAG`), agendamento integrado ao **Google Calendar** sem choque de horário, **transbordo humano inteligente** e telemetria anonimizada para **BI**.

## Problema que resolve

Clínicas, consultórios e empresas de serviço perdem agendamentos fora do horário comercial — mas automatizar o WhatsApp com IA "solta" gera quatro riscos graves:

- **Respostas inventadas (alucinação):** prometer preço, convênio ou horário que não existe.
- **Choque de agenda (*double booking*):** duas pessoas reservarem o mesmo horário por falta de trava determinística.
- **Atropelo do atendimento humano e risco de banimento:** bot respondendo em cima de um atendente real, processando webhook duplicado ou enviando spam fora da janela de 24h.
- **Exposição de dados sensíveis (LGPD Art. 11):** diagnósticos improvisados por IA ou telefone/CPF expostos em logs e relatórios de BI.

## Arquitetura híbrida (6 camadas)

1. **Webhook + Idempotência + Mute Humano:** deduplicação por `message_id`, respeito imediato ao comando `PARAR` (*opt-out*) e pausa automática quando um humano assume (`ia_pausada = true`).
2. **Roteador determinístico de risco e transbordo:** detecta urgência clínica, reclamação, pedido de desconto, exceção de convênio ou pedido explícito por atendente **antes** de chamar o LLM.
3. **RAG factual auditável:** busca exclusivamente na base oficial da clínica (`Clínica VidaPlena Integrada`, fictícia), citando `doc_id` e preço real — **se não houver evidência, transfere ao humano**.
4. **Motor determinístico de agenda (`SQLite` + `Google Calendar`):** trava `UNIQUE (profissional_id, data_hora_inicio)` impedindo 100% de choque de horário, mais pré-reserva temporária.
5. **LLM estruturado + Guardrail LGPD:** respostas curtas em JSON estruturado, zero diagnóstico médico e mascaramento automático de CPF/e-mail pessoal em logs.
6. **Telemetria anonimizada para BI:** `SHA-256` para identificadores de telefone antes de exportar para planilhas, Power BI e painel executivo HTML.

## Documentação da Fase 1 (`F1`)

- [F1 — Arquitetura em Grafo e Contratos JSON](docs/F1_ARQUITETURA_GRAFO.md)
- [F1 — Base de Conhecimento, Regras de Transbordo, KPIs e Custos](docs/F1_BASE_CONHECIMENTO_REGRAS.md)
- [F1 — Governança WhatsApp (Anti-Ban) e LGPD (Saúde)](docs/F1_GOVERNANCA_WHATSAPP_LGPD.md)
- [F1 — Roadmap de Fases e Portões de Verificação](docs/F1_ROADMAP_FASES.md)

## Status das fases

| Fase | Escopo | Status |
| :--- | :--- | :--- |
| **F1** | Arquitetura em grafo (6 camadas), KB factual, regras de transbordo, KPIs, WhatsApp/LGPD e roadmap | ✅ Concluída |
| **F2** | Motor Python/SQLite/Pydantic: KB RAG, agenda anti-choque, simulador de 150 atendimentos, Excel 4 abas e `pytest` | ✅ Concluída |
| **F3** | Workflows exportáveis (`n8n` + blueprint `Make`), prompts, `.env.example` e testes de segurança | ✅ Concluída |
| **F4** | Recomendações consultivas V2 + painel HTML executivo + gráficos 300 DPI inspecionados visualmente | ✅ Concluída |
| **F5** | Guia de handover (15 min), capa `1280×769`, CI GitHub Actions e auditoria independente final | ⏳ Pendente |

## Aviso de portfólio e dados

**AgendaOps AI** e **Clínica VidaPlena Integrada** são marcas fictícias criadas exclusivamente para demonstração técnica e portfólio. O projeto utiliza **100% de dados sintéticos**, não realiza diagnósticos clínicos e não executa disparos promocionais automáticos.

---

**Autor:** Wendell Barbosa Costa — **Tecnólogo em Ciência de Dados e Inteligência Artificial** (`Instituto Infnet`)  
**GitHub:** [wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)
