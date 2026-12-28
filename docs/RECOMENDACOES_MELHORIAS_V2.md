# Recomendações Consultivas de Evolução (V2) — `AgendaOps AI`

> Análise pós-simulação dos **150 atendimentos** (`seed=42`, *Clínica VidaPlena Integrada*, fictícia) com 5 evoluções práticas para reduzir faltas (*no-show*), acelerar a recepção e aumentar conversão no WhatsApp.

## 1. Resumo executivo da simulação (`150` atendimentos válidos)

| Indicador | Resultado | Leitura Prática |
| :--- | :---: | :--- |
| **Webhooks recebidos → Válidos** | **`160 → 150`** | `6` duplicados ignorados + `4` silenciados por mute humano |
| **Taxa de resolução automática** | **`78,7%`** *(`118`)* | Quase 4 em cada 5 atendimentos resolvidos sem fila |
| **Agendamentos confirmados** | **`56`** *(`37,3%`)* | **R\$ 9.660,00** em receita estimada de tabela |
| **Transbordos humanos** | **`32`** *(`21,3%`)* | Bloqueio imediato para urgência, reclamação, desconto e convênio |
| **Conflitos de agenda** | **`0` (`0,0%`)** | Trava `UNIQUE` SQLite impediu 100% de *double booking* |
| **Tempo médio de 1ª resposta** | **`2,64 s`** | Resposta imediata inclusive fora do horário comercial |
| **Custo LLM total / por atendimento** | **US\$ 0,0626** | **US\$ 0,00042** por atendimento (menos de 1 centavo de real) |
| **PII mascarada / Telefone BI** | **`1` redação / `SHA-256`** | Nenhum telefone puro exportado aos relatórios de BI |

---

## 2. Cinco melhorias priorizadas para a V2

1. **Lembrete 24h anti-no-show (template oficial Meta):** usar os **`56` agendamentos elegíveis** para disparar um único lembrete de utilidade aprovado pela Meta (`Confirmar` / `Remarcar`), recuperando horários perdidos.
2. **Transcrição de áudios (Whisper / STT):** pacientes de saúde enviam muitos áudios; transcrever antes do roteador de risco garante que urgências faladas em áudio também acionem `CLINICO_URGENCIA`.
3. **Comando `/retomar_ia` na recepção:** após finalizar o atendimento humano, um comando rápido libera `ia_pausada = false` sem precisar abrir o banco ou o `n8n`.
4. **Sincronização bidirecional Google Calendar ↔ prontuário:** refletir cancelamentos/encaixes feitos presencialmente na recepção no índice `SQLite` para manter `0%` de choque entre canais.
5. **Calibração mensal da KB a partir de `BAIXA_CONFIANCA_KB`:** revisar toda pergunta transferida por falta de doc (`4` casos no piloto), transformando dúvidas recorrentes em novos `doc_id`s oficiais.

---

## 3. Roadmap de evolução

```mermaid
flowchart LR
    P["Piloto Atual (F1–F5): SQLite + n8n + BI"] --> V15["V1.5: Áudio STT + /retomar_ia"]
    V15 --> V2["V2: Lembrete 24h Meta + Sync Prontuário"]
    V2 --> V25["V2.5: Curadoria Mensal KB + Funil No-Show"]
```
