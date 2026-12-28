# F1 — Arquitetura em Grafo e Contratos JSON (`AgendaOps AI`)

> Arquitetura híbrida de 6 camadas para atendimento receptivo via **WhatsApp**, **RAG factual** (`doc_id` obrigatório), agendamento determinístico sem choque de horário (**`SQLite` + `Google Calendar`**), **transbordo humano inteligente** e telemetria anonimizada para **BI**.

## 1. Princípios de engenharia

1. **Idempotência e respeito ao humano primeiro:** nenhum webhook repetido gera resposta dupla, e se um atendente humano assumiu a conversa (`ia_pausada = true`), a IA permanece em silêncio absoluto.
2. **Transbordo determinístico antes do LLM:** urgência clínica, reclamação, desconto, exceção de convênio ou pedido explícito de atendente são capturados por regras antes de gastar tokens.
3. **Zero preço ou horário inventado:** preços e políticas saem apenas da base factual (`doc_id`), e horários saem apenas da agenda determinística (`UNIQUE (profissional_id, data_hora_inicio)`).
4. **Minimização e privacidade (LGPD Art. 11):** nenhum diagnóstico clínico é gerado pela IA, dados pessoais são mascarados nos logs e telefones viram hash `SHA-256` nas saídas analíticas de BI.
5. **Portabilidade total (*zero lock-in*):** fluxos exportáveis em **`n8n`** (principal) e **`Make`** (blueprint equivalente) sem nenhuma credencial *hardcoded*.

---

## 2. Grafo de arquitetura (6 camadas)

```mermaid
flowchart TD
    A["Camada 1: Webhook WhatsApp (Meta Cloud / Evolution)"] --> B{"message_id já processado?"}
    B -- "Sim" --> Z1["Ignore (Idempotência 200 OK)"]
    B -- "Não" --> C{"Opt-out (PARAR) ou ia_pausada = true?"}
    C -- "Opt-out" --> Z2["Marca opt_out + Confirma parada"]
    C -- "IA pausada" --> Z3["Encaminha direto ao Humano (Silêncio IA)"]
    C -- "Ativa" --> D["Camada 2: Roteador Determinístico de Risco & Intenção"]
    D -- "Urgência / Reclamação / Desconto / Convênio / Humano" --> H["Transbordo Humano Imediato (ia_pausada = true)"]
    D -- "FAQ / Preço / Política" --> E["Camada 3: RAG Factual (KB + doc_id)"]
    D -- "Agendar / Remarcar / Cancelar" --> F["Camada 4: Motor Agenda (SQLite UNIQUE + Google Calendar)"]
    E -- "Confiança baixa / sem doc_id" --> H
    E -- "Evidência verificada" --> G["Camada 5: LLM Estruturado + Guardrail LGPD"]
    F -- "Slot livre / pré-reserva" --> G
    F -- "Choque de horário / exceção" --> H
    G --> I["Resposta Receptiva (Janela 24h) + Log Mascarado"]
    H --> J["Camada 6: Telemetria Anonimizada (SHA-256) → BI / Excel"]
    I --> J
    style H fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    style J fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
```

---

## 3. Fluxo de sequência (Agendamento × Transbordo)

```mermaid
sequenceDiagram
    participant P as Paciente (WhatsApp)
    participant O as Orquestrador (n8n / Make)
    participant R as Roteador & RAG (KB)
    participant A as Agenda (SQLite + Calendar)
    participant L as LLM Estruturado + LGPD
    participant H as Recepção Humana
    participant B as BI (SHA-256)

    P->>O: Mensagem receptiva (message_id)
    O->>O: Checa idempotência, opt-out e ia_pausada
    O->>R: Avalia gatilhos determinísticos
    alt Urgência / Reclamação / Desconto / Exceção
        R-->>O: TRANSBORDO_OBRIGATORIO
        O->>H: Pausa IA + envia resumo factual + motivo
        O->>B: Registra evento transbordo (hash telefone)
    else FAQ ou Agendamento
        R->>A: Consulta slots livres (trava UNIQUE)
        A-->>O: Slots disponíveis + pré-reserva válida
        O->>L: Monta JSON curto baseado SOMENTE nos fatos
        L-->>P: Confirmação clara com doc_id / horário
        O->>B: Grava telemetria anonimizada
    end
```

---

## 4. Contratos de dados (Pydantic v2 ↔ `n8n` / `Make`)

### 4.1 `MensagemWebhook`
```json
{
  "message_id": "wamid.HBgMNTU2MTk5OTk5",
  "telefone_origem": "5500000000001",
  "texto": "Quero agendar fisioterapia para quinta à tarde",
  "timestamp_utc": "2026-12-28T20:10:00Z",
  "canal": "meta_cloud_api",
  "ia_pausada": false
}
```

### 4.2 `IntencaoClassificada`
```json
{
  "categoria": "FAQ_PRECO | AGENDAMENTO | REMARCACAO | CANCELAMENTO | TRANSBORDO_HUMANO | OPT_OUT",
  "gatilho_transbordo": null,
  "especialidade": "fisioterapia",
  "confianca_kb": 0.94,
  "doc_ids_citados": ["KB-SERV-001", "KB-POL-002"]
}
```

### 4.3 `SlotDisponivel` e `ReservaAgenda`
```json
{
  "slot_id": "SL-20261231-1400-F1",
  "profissional_id": "PROF-F1",
  "especialidade": "fisioterapia",
  "data_hora_inicio": "2026-12-31T14:00:00-03:00",
  "duracao_min": 50,
  "valor_brl": 160.0,
  "status": "RESERVADO | PRE_RESERVADO | DISPONIVEL | CANCELADO"
}
```

### 4.4 `RespostaAgente`
```json
{
  "responder_paciente": true,
  "texto_resposta": "Temos horário de Fisioterapia na quinta (31/12) às 14h (R$ 160, 50 min)...",
  "pausar_ia": false,
  "motivo_transbordo": null,
  "alerta_lgpd": "OK_ANONIMIZADO"
}
```

### 4.5 `RegistroTelemetriaBI`
```json
{
  "atendimento_id": "AT-000142",
  "telefone_hash_sha256": "a9f8c2...",
  "categoria": "AGENDAMENTO",
  "resolvido_ia": true,
  "transbordo_humano": false,
  "motivo_transbordo": "NENHUM",
  "agendamento_confirmado": true,
  "receita_estimada_brl": 160.0,
  "tempo_resposta_seg": 3.4,
  "custo_llm_usd": 0.0006
}
```

---

## 5. Equivalência `n8n` (Principal) × `Make` (Blueprint)

| Camada | `n8n` (Executável `.json`) | `Make` (Blueprint `.json`) |
| :--- | :--- | :--- |
| Recepção | `Webhook` (POST WhatsApp) | `Custom Webhook` |
| Idempotência + Mute | `Code (JS)` (`message_id`, `opt_out`, `ia_pausada`) | `Data Store` + `Filter` |
| Roteador de risco | `Code (JS)` + `Switch` determinístico | `Router` + condições explícitas |
| RAG factual | `Code (JS)` busca KB oficial com `doc_id` | `Data Store / HTTP` KB oficial |
| Agenda | `Google Calendar` + trava `SQLite`/API | `Google Calendar — List/Create Events` |
| LLM estruturado | `HTTP Request` (`response_format: json_object`) | `HTTP — Make a request` (`JSON`) |
| Guardrail LGPD | `Code (JS)` mascara CPF/e-mail + hash `SHA-256` | `Set Variables` + mascaramento |
| Telemetria BI | `Google Sheets` (`appendOrUpdate`) | `Google Sheets — Add a Row` |
| **Disparo promocional** | **AUSENTE (proibido por arquitetura)** | **AUSENTE (proibido por arquitetura)** |
