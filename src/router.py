"""Roteador determinístico de 6 camadas (idempotência, risco, RAG, agenda e LGPD)."""

from __future__ import annotations

from src.agenda_db import AgendaDB
from src.lgpd_guard import gerar_hash_telefone, sanitizar_texto_lgpd
from src.models import (
    GatilhoTransbordo,
    MensagemWebhook,
    RegistroTelemetriaBI,
    RespostaAgente,
)
from src.rag_kb import CONF_THRESHOLD, BaseConhecimentoRAG, normalizar_texto

_OPT_OUT_TERMOS = ("parar", "sair", "cancelar mensagens", "descadastrar", "stop")

_GATILHOS: list[tuple[GatilhoTransbordo, tuple[str, ...]]] = [
    (
        "CLINICO_URGENCIA",
        (
            "dor no peito",
            "falta de ar",
            "desmaio",
            "febre alta",
            "sangramento",
            "crise grave",
            "emergencia",
            "diagnostico",
            "receita medica",
            "e grave",
        ),
    ),
    (
        "RECLAMACAO_INSATISFACAO",
        ("reclamacao", "absurdo", "pessimo", "procon", "erro na cobranca", "reembolso atrasado"),
    ),
    (
        "DESCONTO_NEGOCIACAO",
        ("desconto", "mais barato", "baixar preco", "parcelar em 12x", "negociar valor"),
    ),
    (
        "CONVENIO_EXCECAO",
        ("excecao de plano", "autorizacao previa", "guia medica", "nota fiscal retroativa"),
    ),
    (
        "PEDIDO_HUMANO",
        ("falar com atendente", "humano", "pessoa real", "recepcionista", "atendente por favor"),
    ),
]

_TERMOS_PRECO_FAQ = ("qual o valor", "qual o preco", "quanto custa", "valor da", "preco da")
_TERMOS_AGENDAMENTO = ("agendar", "marcar", "horario", "vaga", "reservar")
_TERMOS_CANCELAMENTO = ("cancelar minha", "cancelar consulta", "desmarcar")
_TERMOS_REMARCACAO = ("remarcar", "trocar horario", "adiar")


def _detectar_gatilho(texto_norm: str) -> GatilhoTransbordo | None:
    for gatilho, termos in _GATILHOS:
        if any(t in texto_norm for t in termos):
            return gatilho
    return None


def _detectar_especialidade(texto_norm: str, fallback: str | None) -> str | None:
    if fallback:
        return fallback.lower()
    mapa = {
        "fisioterapia": ("fisioterapia", "fisio", "coluna", "joelho"),
        "nutricao": ("nutricao", "nutricionista", "dieta"),
        "psicologia": ("psicologia", "psicologa", "terapia"),
        "pilates": ("pilates", "postura"),
    }
    for esp, kws in mapa.items():
        if any(k in texto_norm for k in kws):
            return esp
    return None


def _resposta_transbordo(gatilho: GatilhoTransbordo) -> str:
    if gatilho == "CLINICO_URGENCIA":
        return (
            "Não realizo avaliação ou diagnóstico clínico. Em caso de urgência, procure "
            "atendimento imediato (SAMU 192 / UPA). Encaminhei sua mensagem à nossa equipe."
        )
    if gatilho == "RECLAMACAO_INSATISFACAO":
        return (
            "Sinto muito pelo transtorno. Pausei o atendimento automático e encaminhei "
            "sua conversa com prioridade para a nossa gestão."
        )
    if gatilho == "DESCONTO_NEGOCIACAO":
        return (
            "Os valores de tabela são fixos no autoatendimento. Para avaliar condições "
            "especiais, encaminhei sua conversa para nossa recepção."
        )
    if gatilho == "CONVENIO_EXCECAO":
        return (
            "Exceções de convênio, guias e autorizações são analisadas diretamente pela "
            "equipe. Transferindo seu atendimento agora."
        )
    return "Claro! Transferi sua conversa para a nossa recepção humana."


def processar_mensagem(
    msg: MensagemWebhook,
    db: AgendaDB,
    kb: BaseConhecimentoRAG,
    atendimento_id: str,
    tempo_resposta_seg: float = 2.8,
) -> tuple[RespostaAgente, RegistroTelemetriaBI]:
    tel_hash = gerar_hash_telefone(msg.telefone_origem)
    texto_sanit, st_lgpd, _ = sanitizar_texto_lgpd(msg.texto)
    texto_norm = normalizar_texto(msg.texto)

    # Camada 1A: Idempotência (message_id)
    if not db.registrar_mensagem_se_nova(msg.message_id, tel_hash, msg.timestamp_utc):
        return (
            RespostaAgente(responder_paciente=False, texto_resposta="", alerta_lgpd=st_lgpd),
            RegistroTelemetriaBI(
                atendimento_id=atendimento_id,
                message_id=msg.message_id,
                telefone_hash_sha256=tel_hash,
                categoria="DUPLICADA_IGNORADA",
                resolvido_ia=False,
                transbordo_humano=False,
                motivo_transbordo="WEBHOOK_DUPLICADO",
                alerta_lgpd=st_lgpd,
                texto_sanitizado=texto_sanit,
            ),
        )

    # Camada 1B: Opt-out imediato (PARAR)
    ia_pausada_db, opt_out_db = db.obter_estado_contato(tel_hash)
    if any(texto_norm.strip() == t or texto_norm.startswith(f"{t} ") for t in _OPT_OUT_TERMOS):
        db.registrar_opt_out(tel_hash)
        txt = "Confirmado: pausamos as mensagens automáticas para este número."
        return (
            RespostaAgente(responder_paciente=True, texto_resposta=txt, pausar_ia=True),
            RegistroTelemetriaBI(
                atendimento_id=atendimento_id,
                message_id=msg.message_id,
                telefone_hash_sha256=tel_hash,
                categoria="OPT_OUT",
                resolvido_ia=True,
                transbordo_humano=False,
                motivo_transbordo="OPT_OUT_PARAR",
                tempo_resposta_seg=1.1,
                alerta_lgpd=st_lgpd,
                texto_sanitizado=texto_sanit,
            ),
        )

    # Camada 1C: Mute humano / opt-out prévio
    if msg.ia_pausada or ia_pausada_db or opt_out_db:
        return (
            RespostaAgente(responder_paciente=False, texto_resposta="", pausar_ia=True),
            RegistroTelemetriaBI(
                atendimento_id=atendimento_id,
                message_id=msg.message_id,
                telefone_hash_sha256=tel_hash,
                categoria="IA_PAUSADA_SILENCIO",
                resolvido_ia=False,
                transbordo_humano=True,
                motivo_transbordo="IA_PAUSADA_HUMANO",
                alerta_lgpd=st_lgpd,
                texto_sanitizado=texto_sanit,
            ),
        )

    # Camada 2: Roteador determinístico de risco (0 tokens LLM)
    gatilho = _detectar_gatilho(texto_norm)
    esp = _detectar_especialidade(texto_norm, msg.especialidade_desejada)
    if gatilho:
        db.pausar_ia(tel_hash, gatilho)
        resp_txt = _resposta_transbordo(gatilho)
        return (
            RespostaAgente(
                responder_paciente=True,
                texto_resposta=resp_txt,
                pausar_ia=True,
                motivo_transbordo=gatilho,
                alerta_lgpd=st_lgpd,
            ),
            RegistroTelemetriaBI(
                atendimento_id=atendimento_id,
                message_id=msg.message_id,
                telefone_hash_sha256=tel_hash,
                categoria="TRANSBORDO_HUMANO",
                especialidade=esp or "",
                resolvido_ia=False,
                transbordo_humano=True,
                motivo_transbordo=gatilho,
                tempo_resposta_seg=1.4,
                chamou_llm=False,
                custo_llm_usd=0.0,
                alerta_lgpd=st_lgpd,
                texto_sanitizado=texto_sanit,
            ),
        )

    eh_pergunta_preco = any(t in texto_norm for t in _TERMOS_PRECO_FAQ)
    eh_cancel_ou_remarc = any(
        t in texto_norm for t in (*_TERMOS_CANCELAMENTO, *_TERMOS_REMARCACAO)
    )

    # Camada 4: Agendamento determinístico (SQLite UNIQUE)
    if (
        not eh_pergunta_preco
        and not eh_cancel_ou_remarc
        and esp
        and any(t in texto_norm for t in _TERMOS_AGENDAMENTO)
    ):
        slot_cand = db.buscar_slot_livre(esp, msg.slot_preferido)
        reservado = (
            db.reservar_slot_atomico(slot_cand.slot_id, tel_hash) if slot_cand else None
        )
        if reservado:
            doc = kb.por_especialidade(esp)
            docs_ids = [doc.doc_id] if doc else []
            txt = (
                f"Horário confirmado! {esp.title()} em {reservado.data_hora_inicio[:16]} "
                f"({reservado.duracao_min} min · R$ {reservado.valor_brl:.2f}). "
                f"Ref.: {reservado.slot_id}."
            ).replace(".", ",", 1)
            return (
                RespostaAgente(
                    responder_paciente=True,
                    texto_resposta=txt,
                    doc_ids_citados=docs_ids,
                    slot_reservado=reservado,
                    alerta_lgpd=st_lgpd,
                ),
                RegistroTelemetriaBI(
                    atendimento_id=atendimento_id,
                    message_id=msg.message_id,
                    telefone_hash_sha256=tel_hash,
                    categoria="AGENDAMENTO",
                    especialidade=esp,
                    resolvido_ia=True,
                    transbordo_humano=False,
                    agendamento_confirmado=True,
                    slot_id=reservado.slot_id,
                    receita_estimada_brl=reservado.valor_brl,
                    lembrete_24h_elegivel=True,
                    tempo_resposta_seg=tempo_resposta_seg,
                    chamou_llm=True,
                    custo_llm_usd=0.0006,
                    doc_ids_citados=",".join(docs_ids),
                    alerta_lgpd=st_lgpd,
                    texto_sanitizado=texto_sanit,
                ),
            )
        db.pausar_ia(tel_hash, "CONFLITO_AGENDA")
        txt_conf = (
            "Esse horário acabou de ser preenchido ou não há vaga livre no filtro pedido. "
            "Encaminhei à recepção para encaixe."
        )
        return (
            RespostaAgente(
                responder_paciente=True,
                texto_resposta=txt_conf,
                pausar_ia=True,
                motivo_transbordo="CONFLITO_AGENDA",
                alerta_lgpd=st_lgpd,
            ),
            RegistroTelemetriaBI(
                atendimento_id=atendimento_id,
                message_id=msg.message_id,
                telefone_hash_sha256=tel_hash,
                categoria="TRANSBORDO_HUMANO",
                especialidade=esp,
                resolvido_ia=False,
                transbordo_humano=True,
                motivo_transbordo="CONFLITO_AGENDA",
                tempo_resposta_seg=1.9,
                alerta_lgpd=st_lgpd,
                texto_sanitizado=texto_sanit,
            ),
        )

    # Camada 3: RAG factual (FAQ / Cancelamento / Remarcação)
    docs, confianca = kb.buscar(msg.texto, top_k=2)
    if confianca < CONF_THRESHOLD or not docs:
        db.pausar_ia(tel_hash, "BAIXA_CONFIANCA_KB")
        return (
            RespostaAgente(
                responder_paciente=True,
                texto_resposta=(
                    "Não tenho essa informação confirmada na base oficial. "
                    "Transferi para nossa recepção responder com segurança."
                ),
                pausar_ia=True,
                motivo_transbordo="BAIXA_CONFIANCA_KB",
                alerta_lgpd=st_lgpd,
            ),
            RegistroTelemetriaBI(
                atendimento_id=atendimento_id,
                message_id=msg.message_id,
                telefone_hash_sha256=tel_hash,
                categoria="TRANSBORDO_HUMANO",
                especialidade=esp or "",
                resolvido_ia=False,
                transbordo_humano=True,
                motivo_transbordo="BAIXA_CONFIANCA_KB",
                tempo_resposta_seg=2.1,
                chamou_llm=False,
                custo_llm_usd=0.0,
                alerta_lgpd=st_lgpd,
                texto_sanitizado=texto_sanit,
            ),
        )

    doc_ids = [d.doc_id for d in docs]
    if any(t in texto_norm for t in _TERMOS_CANCELAMENTO):
        cat = "CANCELAMENTO"
    elif any(t in texto_norm for t in _TERMOS_REMARCACAO):
        cat = "REMARCACAO"
    else:
        cat = "FAQ_PRECO"
    resposta_factual = f"{docs[0].conteudo} (Fonte: {', '.join(doc_ids)})"
    return (
        RespostaAgente(
            responder_paciente=True,
            texto_resposta=resposta_factual,
            doc_ids_citados=doc_ids,
            alerta_lgpd=st_lgpd,
        ),
        RegistroTelemetriaBI(
            atendimento_id=atendimento_id,
            message_id=msg.message_id,
            telefone_hash_sha256=tel_hash,
            categoria=cat,
            especialidade=docs[0].especialidade or (esp or ""),
            resolvido_ia=True,
            transbordo_humano=False,
            tempo_resposta_seg=tempo_resposta_seg,
            chamou_llm=True,
            custo_llm_usd=0.0005,
            doc_ids_citados=",".join(doc_ids),
            alerta_lgpd=st_lgpd,
            texto_sanitizado=texto_sanit,
        ),
    )
