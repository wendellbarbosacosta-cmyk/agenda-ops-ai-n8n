"""Contratos Pydantic v2 alinhados a docs/F1_ARQUITETURA_GRAFO.md."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

CategoriaIntencao = Literal[
    "FAQ_PRECO",
    "AGENDAMENTO",
    "REMARCACAO",
    "CANCELAMENTO",
    "TRANSBORDO_HUMANO",
    "OPT_OUT",
    "DUPLICADA_IGNORADA",
    "IA_PAUSADA_SILENCIO",
]

GatilhoTransbordo = Literal[
    "CLINICO_URGENCIA",
    "RECLAMACAO_INSATISFACAO",
    "DESCONTO_NEGOCIACAO",
    "CONVENIO_EXCECAO",
    "BAIXA_CONFIANCA_KB",
    "PEDIDO_HUMANO",
    "CONFLITO_AGENDA",
]

AlertaLGPD = Literal["OK_ANONIMIZADO", "PII_REMOVIDA"]


class DocumentoKB(BaseModel):
    doc_id: str
    titulo: str
    especialidade: str | None = None
    profissional_id: str | None = None
    profissional_nome: str | None = None
    duracao_min: int | None = None
    valor_brl: float | None = None
    palavras_chave: list[str] = Field(default_factory=list)
    conteudo: str


class MensagemWebhook(BaseModel):
    message_id: str
    telefone_origem: str
    texto: str
    timestamp_utc: str
    canal: str = "meta_cloud_api"
    ia_pausada: bool = False
    especialidade_desejada: str | None = None
    slot_preferido: str | None = None


class IntencaoClassificada(BaseModel):
    categoria: CategoriaIntencao
    gatilho_transbordo: GatilhoTransbordo | None = None
    especialidade: str | None = None
    confianca_kb: float = Field(ge=0.0, le=1.0, default=0.0)
    doc_ids_citados: list[str] = Field(default_factory=list)


class SlotAgenda(BaseModel):
    slot_id: str
    profissional_id: str
    especialidade: str
    data_hora_inicio: str
    duracao_min: int
    valor_brl: float
    status: Literal["DISPONIVEL", "RESERVADO", "CANCELADO"] = "DISPONIVEL"


class RespostaAgente(BaseModel):
    responder_paciente: bool
    texto_resposta: str
    pausar_ia: bool = False
    motivo_transbordo: str | None = None
    doc_ids_citados: list[str] = Field(default_factory=list)
    slot_reservado: SlotAgenda | None = None
    alerta_lgpd: AlertaLGPD = "OK_ANONIMIZADO"


class RegistroTelemetriaBI(BaseModel):
    atendimento_id: str
    message_id: str
    telefone_hash_sha256: str
    categoria: CategoriaIntencao
    especialidade: str = ""
    resolvido_ia: bool
    transbordo_humano: bool
    motivo_transbordo: str = "NENHUM"
    agendamento_confirmado: bool = False
    slot_id: str = ""
    receita_estimada_brl: float = 0.0
    lembrete_24h_elegivel: bool = False
    tempo_resposta_seg: float = 0.0
    chamou_llm: bool = False
    custo_llm_usd: float = 0.0
    doc_ids_citados: str = ""
    alerta_lgpd: AlertaLGPD = "OK_ANONIMIZADO"
    texto_sanitizado: str = ""


class ResumoOperacaoBI(BaseModel):
    seed: int
    total_webhooks_recebidos: int
    atendimentos_validos: int
    webhooks_duplicados_ignorados: int
    opt_outs_registrados: int
    silencio_ia_pausada: int
    resolvidos_automaticamente: int
    taxa_resolucao_auto_pct: float
    agendamentos_confirmados: int
    conversao_agendamento_pct: float
    transbordos_humanos: int
    taxa_transbordo_pct: float
    tempo_medio_1a_resposta_seg: float
    conflitos_agenda_detectados: int
    conflitos_agenda_pct: float
    lembretes_anti_no_show_elegiveis: int
    chamadas_llm: int
    custo_total_llm_usd: float
    custo_medio_atendimento_usd: float
    receita_estimada_whatsapp_brl: float
    registros_pii_removida: int
