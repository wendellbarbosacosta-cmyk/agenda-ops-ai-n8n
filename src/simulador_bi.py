"""Simulador determinístico (seed=42) de 150 atendimentos WhatsApp + exportação BI."""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.agenda_db import AgendaDB
from src.models import MensagemWebhook, RegistroTelemetriaBI, ResumoOperacaoBI
from src.rag_kb import DEFAULT_KB_PATH, BaseConhecimentoRAG
from src.router import processar_mensagem

DEFAULT_OUTPUT_DIR = Path("outputs")


def _gerar_lote_mensagens(seed: int = 42, total_validos: int = 150) -> list[MensagemWebhook]:
    rng = random.Random(seed)
    mensagens: list[MensagemWebhook] = []
    esps = ("fisioterapia", "nutricao", "psicologia", "pilates")
    faqs = (
        "Qual o valor da consulta de fisioterapia?",
        "Qual o preço da nutricionista?",
        "Vocês fazem terapia online e qual o valor?",
        "Quanto custa uma sessão de pilates?",
        "Qual o horário de funcionamento aos sábados?",
        "Como funciona o cancelamento ou remarcação?",
        "Vocês aceitam Pix e cartão ou convênio?",
        "Onde fica o endereço da clínica em Brasília?",
    )
    urgencias = (
        "Estou com dor no peito forte, é grave?",
        "Tive febre alta e falta de ar agora",
        "Preciso de receita medica urgente",
    )
    reclamacoes = (
        "Quero registrar uma reclamacao, erro na cobranca!",
        "Absurdo o atraso no reembolso atrasado",
    )
    descontos = (
        "Consegue dar desconto ou valor mais barato no pacote?",
        "Quero negociar valor para fechar 5 sessoes",
    )
    convenios = (
        "Preciso de autorizacao previa e guia medica do plano",
        "Excecao de plano para nota fiscal retroativa",
    )
    baixa_conf = (
        "Voces fazem cirurgia odontologica a laser?",
        "Voces fazem cirurgia cardiaca robotica?",
    )

    # Distribuicao deterministica somando exatamente 150 atendimentos unicos
    plan: list[tuple[str, str | None]] = (
        [("AGENDAMENTO", esps[i % 4]) for i in range(56)]
        + [("FAQ", None) for _ in range(50)]
        + [("CANCEL_REMARK", None) for _ in range(8)]
        + [("CLINICO", None) for _ in range(8)]
        + [("RECLAMACAO", None) for _ in range(6)]
        + [("DESCONTO", None) for _ in range(6)]
        + [("CONVENIO", None) for _ in range(4)]
        + [("HUMANO", None) for _ in range(4)]
        + [("BAIXA_CONF", None) for _ in range(4)]
        + [("OPT_OUT", None) for _ in range(4)]
    )
    assert len(plan) == total_validos
    rng.shuffle(plan)

    slot_compartilhado_choque = "SL-20270104-0800-F1"
    choque_inserido = False

    for idx, (tipo, esp) in enumerate(plan, start=1):
        tel = f"55610000{idx:05d}"  # numero sintetico invalido p/ nao colidir com reais
        msg_id = f"wamid.DEMO{idx:05d}"
        ts = f"2026-12-28T{(8 + (idx % 11)):02d}:{(idx * 7) % 60:02d}:00Z"
        slot_pref = None

        if tipo == "AGENDAMENTO":
            assert esp is not None
            if not choque_inserido and esp == "fisioterapia":
                slot_pref = slot_compartilhado_choque
                choque_inserido = True
                texto = f"Quero agendar {esp} nesse horario por favor"
            elif idx == 45 and esp == "fisioterapia":
                slot_pref = slot_compartilhado_choque  # tenta reservar mesmo slot ocupado!
                texto = f"Quero marcar {esp} neste horario"
            else:
                texto = f"Quero agendar {esp} para a proxima vaga disponivel"
        elif tipo == "FAQ":
            texto = rng.choice(faqs)
            if idx % 25 == 0:
                texto += " Meu CPF e 123.456.789-00 e email teste@gmail.com"
        elif tipo == "CANCEL_REMARK":
            texto = (
                "Preciso cancelar minha consulta com antecedencia"
                if idx % 2 == 0
                else "Quero remarcar e trocar horario da sessao"
            )
        elif tipo == "CLINICO":
            texto = rng.choice(urgencias)
        elif tipo == "RECLAMACAO":
            texto = rng.choice(reclamacoes)
        elif tipo == "DESCONTO":
            texto = rng.choice(descontos)
        elif tipo == "CONVENIO":
            texto = rng.choice(convenios)
        elif tipo == "HUMANO":
            texto = "Quero falar com atendente humano por favor"
        elif tipo == "BAIXA_CONF":
            texto = rng.choice(baixa_conf)
        else:
            texto = "PARAR"

        mensagens.append(
            MensagemWebhook(
                message_id=msg_id,
                telefone_origem=tel,
                texto=texto,
                timestamp_utc=ts,
                especialidade_desejada=esp,
                slot_preferido=slot_pref,
            )
        )

    # Adiciona 6 webhooks duplicados + 4 mensagens pos-pausa humana (mute test)
    for d in range(6):
        mensagens.append(mensagens[d].model_copy())
    for p in range(4):
        mensagens.append(
            MensagemWebhook(
                message_id=f"wamid.MUTE{p:03d}",
                telefone_origem="5561000099999",
                texto="Alo, ainda tem alguem ai?",
                timestamp_utc=f"2026-12-28T19:{p:02d}:00Z",
                ia_pausada=True,
            )
        )
    return mensagens


def _estilo_header(ws: object, ncols: int) -> None:
    fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    font = Font(color="FFFFFF", bold=True, size=10)
    for col in range(1, ncols + 1):
        c = ws.cell(row=1, column=col)  # type: ignore[attr-defined]
        c.fill = fill
        c.font = font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 24  # type: ignore[attr-defined]
    ws.freeze_panes = "A2"  # type: ignore[attr-defined]
    ws.auto_filter.ref = f"A1:{get_column_letter(ncols)}1"  # type: ignore[attr-defined]


def _ajustar_larguras(ws: object, max_w: int = 44) -> None:
    for i, col_cells in enumerate(ws.columns, start=1):  # type: ignore[attr-defined]
        tam = max((len(str(c.value or "")) for c in col_cells), default=12)
        ws.column_dimensions[get_column_letter(i)].width = min(max(tam + 2, 12), max_w)  # type: ignore[attr-defined]


def _escrever_csv(path: Path, cab: list[str], rows: list[list[object]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(rows)


def executar_simulacao(
    seed: int = 42,
    kb_path: Path = DEFAULT_KB_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> tuple[list[RegistroTelemetriaBI], ResumoOperacaoBI]:
    db = AgendaDB(":memory:")
    db.seed_slots()
    kb = BaseConhecimentoRAG(kb_path)
    rng = random.Random(seed)

    mensagens = _gerar_lote_mensagens(seed=seed, total_validos=150)
    logs: list[RegistroTelemetriaBI] = []
    for i, msg in enumerate(mensagens, start=1):
        tempo = round(rng.uniform(1.8, 4.4), 2)
        _, tel_bi = processar_mensagem(msg, db, kb, f"AT-{i:06d}", tempo_resposta_seg=tempo)
        logs.append(tel_bi)

    conflitos = db.contar_conflitos_agenda()
    db.close()

    validos = [
        x for x in logs if x.categoria not in ("DUPLICADA_IGNORADA", "IA_PAUSADA_SILENCIO")
    ]
    duplicados = sum(1 for x in logs if x.categoria == "DUPLICADA_IGNORADA")
    silencios = sum(1 for x in logs if x.categoria == "IA_PAUSADA_SILENCIO")
    opt_outs = sum(1 for x in validos if x.categoria == "OPT_OUT")
    resolvidos = sum(1 for x in validos if x.resolvido_ia)
    agendados = sum(1 for x in validos if x.agendamento_confirmado)
    transbordos = sum(1 for x in validos if x.transbordo_humano)
    tempos = [x.tempo_resposta_seg for x in validos if x.tempo_resposta_seg > 0]
    custo_total = round(sum(x.custo_llm_usd for x in validos), 4)
    receita = round(sum(x.receita_estimada_brl for x in validos), 2)

    resumo = ResumoOperacaoBI(
        seed=seed,
        total_webhooks_recebidos=len(logs),
        atendimentos_validos=len(validos),
        webhooks_duplicados_ignorados=duplicados,
        opt_outs_registrados=opt_outs,
        silencio_ia_pausada=silencios,
        resolvidos_automaticamente=resolvidos,
        taxa_resolucao_auto_pct=round((resolvidos / len(validos)) * 100.0, 1),
        agendamentos_confirmados=agendados,
        conversao_agendamento_pct=round((agendados / len(validos)) * 100.0, 1),
        transbordos_humanos=transbordos,
        taxa_transbordo_pct=round((transbordos / len(validos)) * 100.0, 1),
        tempo_medio_1a_resposta_seg=round(sum(tempos) / len(tempos), 2),
        conflitos_agenda_detectados=conflitos,
        conflitos_agenda_pct=0.0 if conflitos == 0 else round((conflitos / agendados) * 100.0, 2),
        lembretes_anti_no_show_elegiveis=sum(1 for x in validos if x.lembrete_24h_elegivel),
        chamadas_llm=sum(1 for x in validos if x.chamou_llm),
        custo_total_llm_usd=custo_total,
        custo_medio_atendimento_usd=round(custo_total / len(validos), 5),
        receita_estimada_whatsapp_brl=receita,
        registros_pii_removida=sum(1 for x in validos if x.alerta_lgpd == "PII_REMOVIDA"),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    cab_at = [
        "Atendimento ID",
        "Telefone Hash (SHA-256)",
        "Categoria",
        "Especialidade",
        "Resolvido IA",
        "Transbordo Humano",
        "Motivo Transbordo",
        "Agendado",
        "Slot ID",
        "Receita (R$)",
        "Lembrete 24h",
        "Tempo Resp (s)",
        "Custo LLM (US$)",
        "Docs KB",
        "Alerta LGPD",
    ]
    rows_at = [
        [
            x.atendimento_id,
            x.telefone_hash_sha256,
            x.categoria,
            x.especialidade,
            "SIM" if x.resolvido_ia else "NAO",
            "SIM" if x.transbordo_humano else "NAO",
            x.motivo_transbordo,
            "SIM" if x.agendamento_confirmado else "NAO",
            x.slot_id,
            x.receita_estimada_brl,
            "SIM" if x.lembrete_24h_elegivel else "NAO",
            x.tempo_resposta_seg,
            x.custo_llm_usd,
            x.doc_ids_citados,
            x.alerta_lgpd,
        ]
        for x in validos
    ]
    cab_ag = ["Atendimento ID", "Slot ID", "Especialidade", "Receita (R$)", "Lembrete 24h"]
    rows_ag = [
        [
            x.atendimento_id,
            x.slot_id,
            x.especialidade,
            x.receita_estimada_brl,
            "ELEGIVEL_24H",
        ]
        for x in validos
        if x.agendamento_confirmado
    ]
    cab_tr = ["Atendimento ID", "Telefone Hash", "Motivo Transbordo", "Alerta LGPD", "Texto Log"]
    rows_tr = [
        [
            x.atendimento_id,
            x.telefone_hash_sha256,
            x.motivo_transbordo,
            x.alerta_lgpd,
            x.texto_sanitizado,
        ]
        for x in validos
        if x.transbordo_humano
    ]
    cab_kpi = ["Indicador", "Valor"]
    rows_kpi: list[list[object]] = [
        ["Atendimentos válidos processados", resumo.atendimentos_validos],
        ["Webhooks duplicados ignorados", resumo.webhooks_duplicados_ignorados],
        ["Mensagens silenciadas (ia_pausada)", resumo.silencio_ia_pausada],
        ["Taxa de resolução automática (%)", resumo.taxa_resolucao_auto_pct],
        ["Agendamentos confirmados", resumo.agendamentos_confirmados],
        ["Conversão em agendamento (%)", resumo.conversao_agendamento_pct],
        ["Taxa de transbordo humano (%)", resumo.taxa_transbordo_pct],
        ["Tempo médio 1ª resposta (s)", resumo.tempo_medio_1a_resposta_seg],
        ["Conflitos de agenda (double booking)", resumo.conflitos_agenda_detectados],
        ["Lembretes anti-no-show elegíveis", resumo.lembretes_anti_no_show_elegiveis],
        ["Custo médio por atendimento (US$)", resumo.custo_medio_atendimento_usd],
        ["Receita estimada WhatsApp (R$)", resumo.receita_estimada_whatsapp_brl],
        ["Logs com PII mascarada (LGPD)", resumo.registros_pii_removida],
    ]

    _escrever_csv(output_dir / "atendimentos_150.csv", cab_at, rows_at)
    _escrever_csv(output_dir / "agendamentos_confirmados.csv", cab_ag, rows_ag)
    _escrever_csv(output_dir / "transbordos_auditoria.csv", cab_tr, rows_tr)
    (output_dir / "resumo_kpis.json").write_text(
        resumo.model_dump_json(indent=2), encoding="utf-8"
    )

    wb = Workbook()
    abas = [
        ("Atendimentos_150", cab_at, rows_at),
        ("Agendamentos_Confirmados", cab_ag, rows_ag),
        ("Transbordos_Auditoria", cab_tr, rows_tr),
        ("Resumo_KPIs_Custos", cab_kpi, rows_kpi),
    ]
    for i, (titulo, cab, rows) in enumerate(abas):
        ws = wb.active if i == 0 else wb.create_sheet(title=titulo)
        ws.title = titulo
        ws.append(cab)
        for row in rows:
            ws.append(row)
        _estilo_header(ws, len(cab))
        _ajustar_larguras(ws)
    wb.save(output_dir / "agenda_ops_bi.xlsx")
    return validos, resumo


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulador AgendaOps AI (150 atendimentos).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    _, resumo = executar_simulacao(seed=args.seed, output_dir=args.output_dir)
    print(resumo.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
