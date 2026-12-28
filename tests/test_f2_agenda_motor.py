"""Testes unitários, LGPD, anti-choque de agenda e E2E da Fase 2 (AgendaOps AI)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from src.agenda_db import AgendaDB
from src.lgpd_guard import gerar_hash_telefone, sanitizar_texto_lgpd
from src.models import MensagemWebhook
from src.rag_kb import BaseConhecimentoRAG
from src.router import processar_mensagem
from src.simulador_bi import executar_simulacao

ROOT = Path(__file__).resolve().parent.parent


def _novo_ambiente() -> tuple[AgendaDB, BaseConhecimentoRAG]:
    db = AgendaDB(":memory:")
    db.seed_slots()
    kb = BaseConhecimentoRAG(ROOT / "data/kb_clinica.json")
    return db, kb


def test_idempotencia_webhook_duplicado() -> None:
    db, kb = _novo_ambiente()
    msg = MensagemWebhook(
        message_id="wamid.DUP1",
        telefone_origem="5561000000001",
        texto="Qual o valor da fisioterapia?",
        timestamp_utc="2026-12-28T10:00:00Z",
    )
    r1, t1 = processar_mensagem(msg, db, kb, "AT-1")
    r2, t2 = processar_mensagem(msg, db, kb, "AT-2")
    assert r1.responder_paciente is True
    assert t1.categoria == "FAQ_PRECO"
    assert r2.responder_paciente is False
    assert t2.categoria == "DUPLICADA_IGNORADA"
    db.close()


def test_mute_humano_e_opt_out_parar() -> None:
    db, kb = _novo_ambiente()
    m_stop = MensagemWebhook(
        message_id="wamid.OPT1",
        telefone_origem="5561000000002",
        texto="PARAR",
        timestamp_utc="2026-12-28T10:00:00Z",
    )
    r1, t1 = processar_mensagem(m_stop, db, kb, "AT-1")
    assert t1.categoria == "OPT_OUT"
    assert r1.pausar_ia is True

    m_pos = MensagemWebhook(
        message_id="wamid.OPT2",
        telefone_origem="5561000000002",
        texto="Quero agendar fisioterapia",
        timestamp_utc="2026-12-28T10:05:00Z",
    )
    r2, t2 = processar_mensagem(m_pos, db, kb, "AT-2")
    assert r2.responder_paciente is False
    assert t2.categoria == "IA_PAUSADA_SILENCIO"
    db.close()


@pytest.mark.parametrize(
    ("texto", "gatilho_esperado"),
    [
        ("Estou com dor no peito e falta de ar", "CLINICO_URGENCIA"),
        ("Quero registrar uma reclamacao, erro na cobranca", "RECLAMACAO_INSATISFACAO"),
        ("Consegue dar desconto no pacote?", "DESCONTO_NEGOCIACAO"),
        ("Preciso de autorizacao previa e guia medica", "CONVENIO_EXCECAO"),
        ("Quero falar com atendente humano", "PEDIDO_HUMANO"),
        ("Voces vendem passagem de aviao?", "BAIXA_CONFIANCA_KB"),
    ],
)
def test_gatilhos_transbordo_obrigatorio(texto: str, gatilho_esperado: str) -> None:
    db, kb = _novo_ambiente()
    msg = MensagemWebhook(
        message_id="wamid.TR1",
        telefone_origem="5561000000010",
        texto=texto,
        timestamp_utc="2026-12-28T10:00:00Z",
    )
    resp, tel = processar_mensagem(msg, db, kb, "AT-1")
    assert tel.categoria == "TRANSBORDO_HUMANO"
    assert tel.motivo_transbordo == gatilho_esperado
    assert tel.chamou_llm is False
    assert tel.custo_llm_usd == 0.0
    assert resp.pausar_ia is True
    db.close()


def test_agenda_unique_impede_double_booking() -> None:
    db, kb = _novo_ambiente()
    slot_alvo = "SL-20270104-0800-F1"
    m1 = MensagemWebhook(
        message_id="wamid.AG1",
        telefone_origem="5561000000020",
        texto="Quero agendar fisioterapia",
        timestamp_utc="2026-12-28T10:00:00Z",
        especialidade_desejada="fisioterapia",
        slot_preferido=slot_alvo,
    )
    m2 = m1.model_copy(
        update={"message_id": "wamid.AG2", "telefone_origem": "5561000000021"}
    )
    r1, t1 = processar_mensagem(m1, db, kb, "AT-1")
    r2, t2 = processar_mensagem(m2, db, kb, "AT-2")
    assert t1.agendamento_confirmado is True
    assert r1.slot_reservado is not None and r1.slot_reservado.slot_id == slot_alvo
    assert t2.agendamento_confirmado is False
    assert t2.motivo_transbordo == "CONFLITO_AGENDA"
    assert r2.pausar_ia is True
    assert db.contar_conflitos_agenda() == 0
    db.close()


    # Garante que remarcação com palavra 'horario' não cria novo agendamento
    db2, kb2 = _novo_ambiente()
    m_rem = MensagemWebhook(
        message_id="wamid.REM1",
        telefone_origem="5561000000099",
        texto="Quero remarcar e trocar horario da sessao",
        timestamp_utc="2026-12-28T11:00:00Z",
    )
    _, t_rem = processar_mensagem(m_rem, db2, kb2, "AT-REM")
    assert t_rem.categoria == "REMARCACAO"
    assert t_rem.agendamento_confirmado is False
    db2.close()


def test_lgpd_hash_e_mascaramento_pii() -> None:
    h1 = gerar_hash_telefone("5561000000001", salt="demo-salt")
    h2 = gerar_hash_telefone("+55 (61) 00000-0001", salt="demo-salt")
    assert len(h1) == 16
    assert h1 == h2
    assert "00000001" not in h1

    limpo, status, alertas = sanitizar_texto_lgpd(
        "CPF 123.456.789-00, cel (61) 98888-7777 e joao@gmail.com"
    )
    assert status == "PII_REMOVIDA"
    assert len(alertas) == 3
    assert "123.456.789-00" not in limpo
    assert "joao@gmail.com" not in limpo
    assert "98888-7777" not in limpo


def test_simulacao_e2e_150_atendimentos(tmp_path: Path) -> None:
    validos, resumo = executar_simulacao(
        seed=42,
        kb_path=ROOT / "data/kb_clinica.json",
        output_dir=tmp_path,
    )
    assert len(validos) == 150
    assert resumo.atendimentos_validos == 150
    assert resumo.webhooks_duplicados_ignorados == 6
    assert resumo.silencio_ia_pausada == 4
    assert resumo.conflitos_agenda_detectados == 0
    assert resumo.conflitos_agenda_pct == 0.0
    assert resumo.agendamentos_confirmados >= 50
    assert resumo.transbordos_humanos >= 30
    assert resumo.registros_pii_removida >= 1
    assert resumo.receita_estimada_whatsapp_brl > 5000.0

    xlsx = tmp_path / "agenda_ops_bi.xlsx"
    assert xlsx.exists()
    wb = load_workbook(xlsx)
    assert wb.sheetnames == [
        "Atendimentos_150",
        "Agendamentos_Confirmados",
        "Transbordos_Auditoria",
        "Resumo_KPIs_Custos",
    ]
    assert wb["Atendimentos_150"].max_row == 151

    with (tmp_path / "atendimentos_150.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 150
    assert all(len(r["Telefone Hash (SHA-256)"]) == 16 for r in rows)
    assert all("55610000" not in r["Telefone Hash (SHA-256)"] for r in rows)

    kpis = json.loads((tmp_path / "resumo_kpis.json").read_text(encoding="utf-8"))
    assert kpis["conflitos_agenda_detectados"] == 0


@pytest.mark.parametrize("termo", ["praf", "bacharelado", "99688", "011.383", "3.457"])
def test_higiene_privacidade_repositorio(termo: str) -> None:
    extensoes = {".md", ".py", ".csv", ".json", ".toml", ".txt", ".html"}
    for arq in ROOT.rglob("*"):
        if ".git" in arq.parts or ".pytest_cache" in arq.parts or ".ruff_cache" in arq.parts:
            continue
        if arq.is_file() and arq.suffix in extensoes and arq.name != "test_f2_agenda_motor.py":
            conteudo = arq.read_text(encoding="utf-8", errors="ignore").lower()
            assert termo not in conteudo, f"Termo proibido [{termo}] em {arq}"
