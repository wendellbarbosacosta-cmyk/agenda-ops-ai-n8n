# AgendaOps AI — Atendimento WhatsApp com IA, Google Calendar, RAG Factual e BI

![Capa AgendaOps AI](outputs/capa_agenda_ops_1280x769.png)

> **Projeto autoral de portfólio** demonstrando uma arquitetura híbrida, segura e em conformidade com a **LGPD (Art. 11)** para atendimento receptivo via **WhatsApp**, respostas factuais baseadas em base de conhecimento (`RAG`), agendamento integrado ao **Google Calendar** sem choque de horário, **transbordo humano inteligente** e telemetria anonimizada (`SHA-256`) para **BI**.

## Resultados da simulação (`150` atendimentos · `seed=42`)

![Resolução Automática vs Transbordo](outputs/graficos/01_resolucao_transbordo.png)

| Indicador | Resultado |
| :--- | :---: |
| **Webhooks recebidos → Válidos** | **`160 → 150`** *(`6` duplicados ignorados + `4` silenciados `ia_pausada`)* |
| **Taxa de resolução automática** | **`78,7%`** *(`118` atendimentos)* |
| **Agendamentos confirmados** | **`56`** *(`37,3%` — **R\$ 9.660,00** estimados)* |
| **Transbordos humanos** | **`32`** *(`21,3%` — 5 gatilhos obrigatórios)* |
| **Conflitos de agenda (*double booking*)** | **`0` (`0,0%`)** *(trava `UNIQUE` SQLite)* |
| **Tempo médio de 1ª resposta** | **`2,64 s`** |
| **Custo LLM total / por atendimento** | **US\$ 0,0626** *(US\$ 0,00042 / atendimento)* |
| **Telefones em BI / PII mascarada** | **`SHA-256` / `1` redação** *(zero telefone puro exportado)* |

## Como reproduzir localmente (3 comandos)

```bash
pip install -r requirements.txt
python -m src.simulador_bi --seed 42
python -m src.gerar_painel
```

*(Para executar toda a suíte unitária, evals multi-turno, LGPD e segurança `n8n`/`Make`: `pytest -v`.)*

## Documentação e artefatos

- **Fase 1 (`F1`):** [Arquitetura e Grafo](docs/F1_ARQUITETURA_GRAFO.md) · [KB, Transbordo, KPIs e Custos](docs/F1_BASE_CONHECIMENTO_REGRAS.md) · [Governança WhatsApp e LGPD](docs/F1_GOVERNANCA_WHATSAPP_LGPD.md) · [Roadmap `F1`–`F5`](docs/F1_ROADMAP_FASES.md)
- **Fase 2 (`F2`):** [Base Factual (`kb_clinica.json`)](data/kb_clinica.json) · [Planilha 4 Abas (`agenda_ops_bi.xlsx`)](outputs/agenda_ops_bi.xlsx) · [Resumo KPIs](outputs/resumo_kpis.json)
- **Fase 3 (`F3`):** [Guia de Workflows (`n8n` & `Make`)](workflows/README_WORKFLOWS.md) · [`.env.example`](.env.example) · [Prompt Atendimento](prompts/agente_atendimento_clinica.md) · [Resumo Transbordo](prompts/resumo_transbordo_humano.md)
- **Fase 4 (`F4`):** [Recomendações Consultivas V2](docs/RECOMENDACOES_MELHORIAS_V2.md) · [Painel Executivo HTML](outputs/painel_agenda_ops.html)
- **Fase 5 (`F5`):** [Guia de Handover (15 min) e Limpeza LGPD](docs/GUIA_HANDOVER_OPERACAO.md) · [CI GitHub Actions](.github/workflows/ci.yml)

## Status das fases

| Fase | Escopo | Status |
| :--- | :--- | :--- |
| **F1** | Arquitetura em grafo (6 camadas), KB factual, regras de transbordo, KPIs, WhatsApp/LGPD e roadmap | ✅ Concluída |
| **F2** | Motor Python/SQLite/Pydantic: KB RAG, agenda anti-choque, simulador de 150 atendimentos, Excel 4 abas e `pytest` | ✅ Concluída |
| **F3** | Workflows exportáveis (`n8n` + blueprint `Make`), prompts, `.env.example`, evals E2E e segurança | ✅ Concluída |
| **F4** | Recomendações consultivas V2 + painel HTML executivo + gráficos 300 DPI inspecionados visualmente | ✅ Concluída |
| **F5** | Guia de handover (15 min), capa `1280×769`, CI GitHub Actions e auditoria independente final | ✅ Concluída |

## Aviso de portfólio e dados

**AgendaOps AI** e **Clínica VidaPlena Integrada** são marcas fictícias criadas exclusivamente para demonstração técnica e portfólio. O projeto utiliza **100% de dados sintéticos**, não realiza diagnósticos clínicos e não executa disparos promocionais automáticos.

---

**Autor:** Wendell Barbosa Costa — **Tecnólogo em Ciência de Dados e Inteligência Artificial** (`Instituto Infnet`)  
**GitHub:** [wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)
