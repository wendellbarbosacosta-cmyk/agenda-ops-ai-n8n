# F1 — Base de Conhecimento, Regras de Transbordo, KPIs e Custos

> Domínio demonstrativo fictício: **`Clínica VidaPlena Integrada`** (100% dados sintéticos). Todos os preços, durações e políticas abaixo são carregados de fonte determinística (`doc_id`) — a IA **nunca** pode inventar ou negociar valores fora desta tabela.

## 1. Catálogo oficial e políticas (KB factual)

| `doc_id` | Especialidade / Política | Profissional (fictício) | Duração | Valor (Particular) |
| :--- | :--- | :--- | :---: | :---: |
| `KB-SERV-001` | **Fisioterapia Ortopédica** | Dra. Camila Duarte (`PROF-F1`) | 50 min | **R\$ 160,00** |
| `KB-SERV-002` | **Nutrição Clínica** | Dr. Rafael Nogueira (`PROF-N1`) | 60 min | **R\$ 220,00** |
| `KB-SERV-003` | **Psicologia Adulto** | Dra. Beatriz Tavares (`PROF-P1`) | 50 min | **R\$ 190,00** |
| `KB-SERV-004` | **Pilates Clínico (Sessão)** | Instrutor Lucas Ferreira (`PROF-L1`) | 50 min | **R\$ 120,00** |
| `KB-POL-001` | **Horário de funcionamento** | Seg–Sex `08:00–19:00` · Sáb `08:00–13:00` · Dom/feriados fechado | — | — |
| `KB-POL-002` | **Cancelamento / Remarcação** | Gratuito com até **12h** de antecedência; fora do prazo requer análise da recepção | — | — |
| `KB-POL-003` | **Pagamento e Convênios** | Pix, cartão e débito; emissão de recibo para reembolso *(sem credenciamento direto de planos no atendimento automático)* | — | — |
| `KB-POL-004` | **Endereço (fictício)** | SCS Quadra Exemplo, Bloco B, Sala 402 — Brasília/DF (atendimento presencial e teleconsulta para Psicologia/Nutrição) | — | — |

---

## 2. Gatilhos obrigatórios de transbordo humano

Sempre que qualquer uma das 5 regras abaixo disparar, a IA **interrompe a resposta automática**, define `ia_pausada = true` e entrega um resumo factual curto para a recepção:

| Gatilho | Exemplos de Padrões / Condições | Resposta de Segurança ao Paciente |
| :--- | :--- | :--- |
| **`CLINICO_URGENCIA`** | dor no peito, falta de ar, desmaio, febre alta, sangramento, crise grave, "é grave?", pedido de diagnóstico/receita | Orienta procurar emergência (SAMU 192 / UPA) se for urgência + transfere à equipe imediatamente |
| **`RECLAMACAO_INSATISFACAO`** | reclamação, absurdo, péssimo, erro na cobrança, procon, reembolso atrasado | Pedido objetivo de desculpas + encaminhamento imediato à gestão |
| **`DESCONTO_NEGOCIACAO`** | desconto, pacote mais barato, baixar preço, parcelar em 12x, cobertura especial | Informa valor de tabela (`doc_id`) + transfere negociação ao humano |
| **`CONVENIO_EXCECAO`** | exceção de plano, autorização prévia, guia médica, nota fiscal retroativa | Informa que exceções são tratadas pela recepção + transfere |
| **`BAIXA_CONFIANCA_KB` / Pedido Humano** | `confianca_kb < 0,70`, pergunta fora da KB ou *"quero falar com atendente"* | Transfere imediatamente sem inventar resposta |

---

## 3. Oito KPIs operacionais e de BI

1. **Taxa de Resolução Automática (%):** conversas encerradas pela IA sem precisar de humano.
2. **Conversão em Agendamento (%):** leads que solicitaram horário e confirmaram reserva válida.
3. **Taxa de Transbordo Humano (%):** % pausado e enviado à recepção (aberto por motivo).
4. **Tempo Médio de 1ª Resposta (s):** meta `< 5 s` na camada automatizada.
5. **Conflitos de Agenda (*Double Booking*):** meta rígida **`0%`** (garantida por trava `UNIQUE`).
6. **Lembretes Anti-No-Show Elegíveis:** agendamentos aptos a lembrete receptivo 24h antes *(template aprovado pela Meta)*.
7. **Custo Médio por Atendimento IA (US\$ / R\$):** tokens reais consumidos por conversa.
8. **Receita Estimada via WhatsApp (R\$):** soma dos valores de tabela dos agendamentos confirmados.

---

## 4. Estimativa realista de custos mensais

Premissas referenciais (`US$ 1 ≈ R$ 5,80`; valores ilustrativos variam conforme plano/câmbio):
- **Meta WhatsApp Cloud API:** conversas de **atendimento receptivo (janela 24h)** não sofrem cobrança de marketing; apenas templates ativos fora da janela (ex.: lembrete 24h aprovado) têm tarifação por utilidade.
- **LLM leve estruturado** (`gpt-4o-mini` / `gemini-2.5-flash`): ~1.000 tokens entrada + ~200 tokens saída ≈ **US\$ 0,0004–0,0008 por turno**.
- **Google Calendar:** R\$ 0,00.

| Componente | Clínica Pequena (`500` conv/mês) | Clínica Média (`2.000` conv/mês) | Rede / Escala (`8.000` conv/mês) |
| :--- | :---: | :---: | :---: |
| **API WhatsApp (janela receptiva 24h)** | R\$ 0,00 | R\$ 0,00 | R\$ 0,00 *(+ templates utilidade se usar)* |
| **Tokens LLM** *(~70% atendimentos acionam IA)* | **R\$ 1,50 – R\$ 3,00** | **R\$ 6,00 – R\$ 12,00** | **R\$ 24,00 – R\$ 48,00** |
| **Orquestrador `n8n` self-hosted (VPS)** | R\$ 30,00 – R\$ 60,00 | R\$ 50,00 – R\$ 90,00 | R\$ 90,00 – R\$ 180,00 |
| **Google Calendar + Planilha BI** | R\$ 0,00 | R\$ 0,00 | R\$ 0,00 |
| **Total estimado (operação enxuta)** | **≈ R\$ 32 – R\$ 63/mês** | **≈ R\$ 56 – R\$ 102/mês** | **≈ R\$ 114 – R\$ 228/mês** |
