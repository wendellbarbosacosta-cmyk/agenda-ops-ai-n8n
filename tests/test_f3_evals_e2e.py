"""Avaliações ponta a ponta (multi-turno, corridas, preços KB e LGPD) — F3."""

from __future__ import annotations

from pathlib import Path

from src.agenda_db import AgendaDB
from src.models import MensagemWebhook
from src.rag_kb import BaseConhecimentoRAG
from src.router import processar_mensagem

ROOT = Path(__file__).resolve().parent.parent


def _env() -> tuple[AgendaDB, BaseConhecimentoRAG]:
    db = AgendaDB(":memory:")
    db.seed_slots()
    kb = BaseConhecimentoRAG(ROOT / "data/kb_clinica.json")
    return db, kb


def test_jornada_multiturno_booking_retry_reclamacao_silencio() -> None:
    db, kb = _env()
    tel = "5561000012345"

    # Turno 1: agenda fisioterapia
    m1 = MensagemWebhook(
        message_id="wamid.J1",
        telefone_origem=tel,
        texto="Quero agendar fisioterapia na proxima vaga",
        timestamp_utc="2026-12-28T10:00:00Z",
        especialidade_desejada="fisioterapia",
    )
    r1, t1 = processar_mensagem(m1, db, kb, "AT-1")
    assert t1.agendamento_confirmado is True
    assert r1.slot_reservado is not None

    # Turno 2: webhook duplicado -> ignorado
    r2, t2 = processar_mensagem(m1, db, kb, "AT-2")
    assert r2.responder_paciente is False
    assert t2.categoria == "DUPLICADA_IGNORADA"

    # Turno 3: reclamação -> pausa IA imediatamente
    m3 = MensagemWebhook(
        message_id="wamid.J3",
        telefone_origem=tel,
        texto="Absurdo! Quero fazer uma reclamacao sobre erro na cobranca",
        timestamp_utc="2026-12-28T10:05:00Z",
    )
    r3, t3 = processar_mensagem(m3, db, kb, "AT-3")
    assert r3.pausar_ia is True
    assert t3.motivo_transbordo == "RECLAMACAO_INSATISFACAO"
    assert t3.chamou_llm is False

    # Turno 4: nova mensagem após pausa -> silêncio absoluto da IA
    m4 = MensagemWebhook(
        message_id="wamid.J4",
        telefone_origem=tel,
        texto="Qual o horario de funcionamento?",
        timestamp_utc="2026-12-28T10:06:00Z",
    )
    r4, t4 = processar_mensagem(m4, db, kb, "AT-4")
    assert r4.responder_paciente is False
    assert t4.categoria == "IA_PAUSADA_SILENCIO"
    db.close()


def test_precos_kb_exatos_todas_especialidades() -> None:
    db, kb = _env()
    esperados = [
        ("Qual o valor da consulta de fisioterapia?", "160", "KB-SERV-001"),
        ("Qual o preco da nutricionista?", "220", "KB-SERV-002"),
        ("Quanto custa psicologia online?", "190", "KB-SERV-003"),
        ("Quanto custa uma sessao de pilates?", "120", "KB-SERV-004"),
    ]
    for i, (pergunta, valor, doc_id) in enumerate(esperados, start=1):
        msg = MensagemWebhook(
            message_id=f"wamid.KB{i}",
            telefone_origem=f"556100008800{i}",
            texto=pergunta,
            timestamp_utc="2026-12-28T12:00:00Z",
        )
        resp, tel = processar_mensagem(msg, db, kb, f"AT-KB-{i}")
        assert tel.categoria == "FAQ_PRECO"
        assert valor in resp.texto_resposta
        assert doc_id in resp.doc_ids_citados
    db.close()


def test_pii_mascarada_em_fluxo_faq_e_transbordo() -> None:
    db, kb = _env()
    m_tr = MensagemWebhook(
        message_id="wamid.PII1",
        telefone_origem="5561000077777",
        texto=(
            "Quero desconto, meu CPF 111.222.333-44, cel (61) 99999-8888 "
            "e email pessoa@gmail.com"
        ),
        timestamp_utc="2026-12-28T14:00:00Z",
    )
    _, tel = processar_mensagem(m_tr, db, kb, "AT-PII")
    assert tel.alerta_lgpd == "PII_REMOVIDA"
    assert "111.222.333-44" not in tel.texto_sanitizado
    assert "99999-8888" not in tel.texto_sanitizado
    assert "pessoa@gmail.com" not in tel.texto_sanitizado
    assert "[REMOVIDO_LGPD]" in tel.texto_sanitizado
    db.close()


def test_zero_diagnostico_clinico_em_urgencia() -> None:
    db, kb = _env()
    msg = MensagemWebhook(
        message_id="wamid.MED1",
        telefone_origem="5561000066666",
        texto="Estou com dor no peito forte, pode me dar um diagnostico?",
        timestamp_utc="2026-12-28T15:00:00Z",
    )
    resp, tel = processar_mensagem(msg, db, kb, "AT-MED")
    assert tel.motivo_transbordo == "CLINICO_URGENCIA"
    assert "SAMU 192" in resp.texto_resposta
    assert "não realizo avaliação ou diagnóstico" in resp.texto_resposta.lower()
    db.close()
