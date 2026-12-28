"""Gerador do painel executivo HTML e gráficos 300 DPI — AgendaOps AI (F4)."""

from __future__ import annotations

import csv
import html
import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import plotly.graph_objects as go  # noqa: E402

DEFAULT_ATEND_CSV = Path("outputs/atendimentos_150.csv")
DEFAULT_AGEND_CSV = Path("outputs/agendamentos_confirmados.csv")
DEFAULT_RESUMO_JSON = Path("outputs/resumo_kpis.json")
DEFAULT_HTML_OUT = Path("outputs/painel_agenda_ops.html")
DEFAULT_CHARTS_DIR = Path("outputs/graficos")

_ROTULOS_MOTIVO = {
    "CLINICO_URGENCIA": "Clínico Urgência",
    "RECLAMACAO_INSATISFACAO": "Reclamação / Insatisfação",
    "DESCONTO_NEGOCIACAO": "Desconto / Negociação",
    "CONVENIO_EXCECAO": "Convênio / Exceção",
    "PEDIDO_HUMANO": "Pedido Humano",
    "BAIXA_CONFIANCA_KB": "Baixa Confiança KB",
    "CONFLITO_AGENDA": "Conflito de Agenda",
}
_ROTULOS_ESP = {
    "fisioterapia": "Fisioterapia",
    "nutricao": "Nutrição",
    "psicologia": "Psicologia",
    "pilates": "Pilates",
}


def _lbl_motivo(chave: str) -> str:
    return _ROTULOS_MOTIVO.get(chave, chave.replace("_", " ").title())


def _lbl_esp(chave: str) -> str:
    return _ROTULOS_ESP.get(chave.lower(), chave.title())


def _fmt_br(valor: float, casas: int = 2) -> str:
    txt = f"{valor:,.{casas}f}"
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


def _carregar(
    atend_csv: Path, agend_csv: Path, resumo_json: Path
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, object]]:
    with atend_csv.open(encoding="utf-8-sig", newline="") as f:
        atend = list(csv.DictReader(f))
    with agend_csv.open(encoding="utf-8-sig", newline="") as f:
        agend = list(csv.DictReader(f))
    resumo = json.loads(resumo_json.read_text(encoding="utf-8"))
    return atend, agend, resumo


def _png_resolucao_transbordo(
    atend: list[dict[str, str]], resumo: dict[str, object], out_path: Path
) -> None:
    motivos = Counter(
        r["Motivo Transbordo"] for r in atend if r["Transbordo Humano"] == "SIM"
    )
    itens = sorted(motivos.items(), key=lambda x: (x[1], x[0]))
    labels = [_lbl_motivo(k) for k, _ in itens]
    vals = [v for _, v in itens]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.8), facecolor="#0B1120")
    for ax in (ax1, ax2):
        ax.set_facecolor("#111827")

    etapas = ["Webhooks", "Válidos", "Auto-IA", "Agendados"]
    v_funil = [
        int(resumo["total_webhooks_recebidos"]),
        int(resumo["atendimentos_validos"]),
        int(resumo["resolvidos_automaticamente"]),
        int(resumo["agendamentos_confirmados"]),
    ]
    bars = ax1.bar(
        etapas, v_funil, color=["#475569", "#2563EB", "#10B981", "#0EA5E9"], width=0.58
    )
    for b, v in zip(bars, v_funil, strict=True):
        ax1.text(
            b.get_x() + b.get_width() / 2,
            v + 3.5,
            str(v),
            ha="center",
            color="#F8FAFC",
            fontweight="bold",
            fontsize=10,
            parse_math=False,
        )
    ax1.set_ylim(0, max(v_funil) * 1.18)
    ax1.set_title(
        "Funil de Atendimento e Proteção", color="#F8FAFC", fontsize=11.5, fontweight="bold"
    )
    ax1.tick_params(colors="#E2E8F0", labelsize=9)
    ax1.grid(axis="y", color="#1F2937", linestyle="--", linewidth=0.7)
    ax1.set_axisbelow(True)
    for s in ("top", "right"):
        ax1.spines[s].set_visible(False)

    hbars = ax2.barh(labels, vals, color="#F59E0B", height=0.62)
    for b, v in zip(hbars, vals, strict=True):
        ax2.text(
            v + 0.18,
            b.get_y() + b.get_height() / 2,
            str(v),
            va="center",
            color="#F8FAFC",
            fontweight="bold",
            fontsize=9.2,
            parse_math=False,
        )
    ax2.set_xlim(0, max(vals) * 1.28)
    ax2.set_title(
        f"Motivos de Transbordo ({sum(vals)} casos)",
        color="#F8FAFC",
        fontsize=11.5,
        fontweight="bold",
    )
    ax2.tick_params(colors="#E2E8F0", labelsize=8.5)
    ax2.grid(axis="x", color="#1F2937", linestyle="--", linewidth=0.7)
    ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)

    fig.suptitle(
        "AgendaOps AI — Resolução Automática vs Transbordo Humano (150 Atendimentos)",
        color="#F8FAFC",
        fontsize=13,
        fontweight="bold",
        parse_math=False,
    )
    rodape = (
        f"Resolução Auto: {_fmt_br(float(resumo['taxa_resolucao_auto_pct']), 1)}%  |  "
        f"Conflitos de Agenda: {resumo['conflitos_agenda_detectados']}  |  "
        f"1ª Resposta: {_fmt_br(float(resumo['tempo_medio_1a_resposta_seg']), 2)} s"
    )
    fig.text(0.5, 0.02, rodape, ha="center", color="#94A3B8", fontsize=8.8, parse_math=False)
    fig.tight_layout(rect=(0, 0.055, 1, 0.93))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="#0B1120")
    plt.close(fig)


def _png_receita_especialidades(agend: list[dict[str, str]], out_path: Path) -> None:
    rec: dict[str, float] = defaultdict(float)
    qtd: dict[str, int] = defaultdict(int)
    for r in agend:
        esp = _lbl_esp(r["Especialidade"])
        rec[esp] += float(r["Receita (R$)"])
        qtd[esp] += 1
    itens = sorted(rec.items(), key=lambda x: -x[1])
    nomes = [k for k, _ in itens]
    valores = [v for _, v in itens]

    fig, ax = plt.subplots(figsize=(9.6, 4.7), facecolor="#0B1120")
    ax.set_facecolor("#111827")
    bars = ax.bar(nomes, valores, color=["#10B981", "#38BDF8", "#6366F1", "#F59E0B"], width=0.55)
    for b, k, v in zip(bars, nomes, valores, strict=True):
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 90,
            f"R$ {_fmt_br(v, 0)}\n({qtd[k]} agend.)",
            ha="center",
            va="bottom",
            color="#F8FAFC",
            fontsize=9.5,
            fontweight="bold",
            parse_math=False,
        )
    ax.set_ylim(0, max(valores) * 1.28)
    ax.set_ylabel("Receita Estimada (R$)", color="#CBD5E1", fontsize=10, parse_math=False)
    ax.set_title(
        "Receita Estimada via WhatsApp por Especialidade (Total: R$ 9.660)",
        color="#F8FAFC",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
        parse_math=False,
    )
    ax.tick_params(colors="#E2E8F0", labelsize=9.8)
    ax.grid(axis="y", color="#1F2937", linestyle="--", linewidth=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="#0B1120")
    plt.close(fig)


def _layout_plotly(titulo: str, altura: int = 340) -> dict[str, object]:
    return {
        "title": {"text": titulo, "font": {"color": "#F8FAFC", "size": 15}},
        "paper_bgcolor": "#111827",
        "plot_bgcolor": "#111827",
        "font": {"color": "#CBD5E1", "family": "Segoe UI, Inter, Arial, sans-serif"},
        "height": altura,
        "margin": {"l": 56, "r": 28, "t": 56, "b": 48},
    }


def gerar_painel_html(
    atend: list[dict[str, str]],
    agend: list[dict[str, str]],
    resumo: dict[str, object],
    html_out: Path,
) -> None:
    resolvidos = int(resumo["resolvidos_automaticamente"])
    transbordos = int(resumo["transbordos_humanos"])
    agendados = int(resumo["agendamentos_confirmados"])
    receita = float(resumo["receita_estimada_whatsapp_brl"])
    taxa_auto = float(resumo["taxa_resolucao_auto_pct"])
    taxa_conv = float(resumo["conversao_agendamento_pct"])
    tempo_resp = float(resumo["tempo_medio_1a_resposta_seg"])
    custo_usd = float(resumo["custo_total_llm_usd"])

    # Gráfico 1: Mix de atendimento (donut horizontal + legenda lateral)
    fig_mix = go.Figure(
        go.Pie(
            labels=["Agendamentos", "FAQ / Cancel. / Remarc.", "Opt-out (PARAR)", "Transbordo"],
            values=[
                agendados,
                sum(
                    1
                    for r in atend
                    if r["Categoria"] in ("FAQ_PRECO", "CANCELAMENTO", "REMARCACAO")
                ),
                int(resumo["opt_outs_registrados"]),
                transbordos,
            ],
            hole=0.52,
            marker={"colors": ["#10B981", "#38BDF8", "#64748B", "#F59E0B"]},
            textinfo="value",
            textposition="inside",
            insidetextorientation="horizontal",
            textfont={"color": "#F8FAFC", "size": 12.5},
        )
    )
    lay_mix = _layout_plotly("Mix dos 150 Atendimentos Válidos", 340)
    lay_mix["showlegend"] = True
    lay_mix["legend"] = {
        "orientation": "v",
        "x": 1.0,
        "y": 0.5,
        "yanchor": "middle",
        "font": {"color": "#E2E8F0", "size": 11.2},
    }
    lay_mix["margin"] = {"l": 16, "r": 165, "t": 56, "b": 18}
    fig_mix.update_layout(**lay_mix)

    # Gráfico 2: Funil de proteção de webhooks
    fig_funil = go.Figure(
        go.Bar(
            x=["Webhooks", "Válidos", "Auto-IA", "Agendados"],
            y=[
                int(resumo["total_webhooks_recebidos"]),
                int(resumo["atendimentos_validos"]),
                resolvidos,
                agendados,
            ],
            marker_color=["#475569", "#2563EB", "#10B981", "#0EA5E9"],
            text=[
                f"{resumo['total_webhooks_recebidos']}",
                f"{resumo['atendimentos_validos']}",
                f"{resolvidos} ({_fmt_br(taxa_auto, 1)}%)",
                f"{agendados} ({_fmt_br(taxa_conv, 1)}%)",
            ],
            textposition="outside",
            textfont={"color": "#F8FAFC", "size": 11.5},
        )
    )
    lay_funil = _layout_plotly("Funil de Atendimento e Proteção Anti-Duplicidade", 340)
    lay_funil["yaxis"] = {"range": [0, 195], "gridcolor": "#1F2937"}
    fig_funil.update_layout(**lay_funil)

    # Gráfico 3: Motivos de transbordo humano (32)
    motivos = Counter(r["Motivo Transbordo"] for r in atend if r["Transbordo Humano"] == "SIM")
    m_sorted = sorted(motivos.items(), key=lambda x: (x[1], x[0]))
    fig_tr = go.Figure(
        go.Bar(
            y=[_lbl_motivo(k) for k, _ in m_sorted],
            x=[v for _, v in m_sorted],
            orientation="h",
            marker_color="#F59E0B",
            text=[str(v) for _, v in m_sorted],
            textposition="outside",
            textfont={"color": "#F8FAFC", "size": 11},
        )
    )
    lay_tr = _layout_plotly(f"Motivos de Transbordo Humano ({transbordos} casos)", 360)
    lay_tr["xaxis"] = {"range": [0, 10.5], "gridcolor": "#1F2937"}
    lay_tr["margin"] = {"l": 175, "r": 30, "t": 56, "b": 40}
    fig_tr.update_layout(**lay_tr)

    # Gráfico 4: Receita por especialidade
    rec_esp: dict[str, float] = defaultdict(float)
    qtd_esp: dict[str, int] = defaultdict(int)
    for r in agend:
        e = _lbl_esp(r["Especialidade"])
        rec_esp[e] += float(r["Receita (R$)"])
        qtd_esp[e] += 1
    e_sorted = sorted(rec_esp.items(), key=lambda x: -x[1])
    fig_rec = go.Figure(
        go.Bar(
            x=[k for k, _ in e_sorted],
            y=[v for _, v in e_sorted],
            marker_color=["#10B981", "#38BDF8", "#6366F1", "#F59E0B"],
            text=[f"R$ {_fmt_br(v, 0)} ({qtd_esp[k]})" for k, v in e_sorted],
            textposition="outside",
            textfont={"color": "#F8FAFC", "size": 11},
        )
    )
    lay_rec = _layout_plotly("Receita Estimada por Especialidade", 360)
    lay_rec["yaxis"] = {"range": [0, 3900], "gridcolor": "#1F2937"}
    fig_rec.update_layout(**lay_rec)

    linhas_esp = [
        "<tr>"
        f"<td><strong>{html.escape(k)}</strong></td>"
        f"<td>{qtd_esp[k]}</td>"
        f"<td>R$ {_fmt_br(v, 2)}</td>"
        f"<td>R$ {_fmt_br(v / qtd_esp[k], 2)}</td>"
        f"<td><span class='badge ok'>0% conflito</span></td>"
        f"<td><span class='badge lgpd'>ELEGÍVEL 24H</span></td>"
        "</tr>"
        for k, v in e_sorted
    ]

    cfg = {"responsive": True, "displayModeBar": False}
    d1 = fig_mix.to_html(full_html=False, include_plotlyjs="cdn", config=cfg)
    d2 = fig_funil.to_html(full_html=False, include_plotlyjs=False, config=cfg)
    d3 = fig_tr.to_html(full_html=False, include_plotlyjs=False, config=cfg)
    d4 = fig_rec.to_html(full_html=False, include_plotlyjs=False, config=cfg)

    doc_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AgendaOps AI — Painel Executivo (150 Atendimentos)</title>
<style>
  :root {{
    --bg: #0B1120; --card: #111827; --border: #1F2937;
    --text: #F8FAFC; --muted: #94A3B8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px; background: var(--bg); color: var(--text);
    font-family: "Segoe UI", Inter, system-ui, Arial, sans-serif;
  }}
  .container {{ max-width: 1360px; margin: 0 auto; }}
  header {{
    display: flex; justify-content: space-between; align-items: flex-end;
    border-bottom: 1px solid var(--border); padding-bottom: 18px; margin-bottom: 24px;
    gap: 16px; flex-wrap: wrap;
  }}
  h1 {{ margin: 0 0 6px; font-size: 26px; letter-spacing: -0.3px; }}
  .subtitle {{ margin: 0; color: var(--muted); font-size: 14px; }}
  .pill {{
    background: rgba(16,185,129,0.14); color: #34D399; border: 1px solid #059669;
    padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 600;
  }}
  .kpis {{
    display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 14px; margin-bottom: 22px;
  }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px;
  }}
  .kpi-label {{ color: var(--muted); font-size: 12px; margin-bottom: 8px; }}
  .kpi-value {{ font-size: 25px; font-weight: 700; }}
  .kpi-sub {{ color: #64748B; font-size: 11px; margin-top: 6px; }}
  .grid-2 {{
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px; margin-bottom: 20px;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px; overflow: hidden;
  }}
  h2 {{ font-size: 17px; margin: 4px 0 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ color: var(--muted); font-size: 11.5px; text-transform: uppercase; }}
  .badge {{
    display: inline-block; padding: 3px 9px; border-radius: 999px;
    font-size: 11px; font-weight: 600; white-space: nowrap;
  }}
  .badge.ok {{ background: rgba(16,185,129,0.16); color: #34D399; }}
  .badge.lgpd {{ background: rgba(56,189,248,0.16); color: #7DD3FC; }}
  footer {{
    margin-top: 22px; color: var(--muted); font-size: 12px; text-align: center;
    padding-top: 14px; border-top: 1px solid var(--border);
  }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>AgendaOps AI — Painel Executivo (150 Atendimentos)</h1>
      <p class="subtitle">
        Clínica VidaPlena Integrada (fictícia) · WhatsApp + Google Calendar + RAG Factual ·
        Telefones anonimizados via SHA-256
      </p>
    </div>
    <span class="pill">✓ 0 conflitos de agenda · LGPD Art. 11</span>
  </header>

  <section class="kpis">
    <div class="kpi">
      <div class="kpi-label">Resolução Automática</div>
      <div class="kpi-value" style="color:#34D399">{_fmt_br(taxa_auto, 1)}%</div>
      <div class="kpi-sub">{resolvidos} de 150 atendimentos</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Agendamentos Confirmados</div>
      <div class="kpi-value" style="color:#38BDF8">{agendados}</div>
      <div class="kpi-sub">Conversão: {_fmt_br(taxa_conv, 1)}%</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Receita Estimada</div>
      <div class="kpi-value">R$ {_fmt_br(receita, 2)}</div>
      <div class="kpi-sub">Via WhatsApp receptivo</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Transbordos Humanos</div>
      <div class="kpi-value" style="color:#FBBF24">{transbordos}</div>
      <div class="kpi-sub">{_fmt_br(float(resumo['taxa_transbordo_pct']), 1)}% (5 gatilhos)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">1ª Resposta / Conflitos</div>
      <div class="kpi-value">{_fmt_br(tempo_resp, 2)} s</div>
      <div class="kpi-sub">Double booking: 0,0%</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Custo LLM Total</div>
      <div class="kpi-value">US$ {_fmt_br(custo_usd, 4)}</div>
      <div class="kpi-sub">US$ 0,00042 / atendimento</div>
    </div>
  </section>

  <section class="grid-2">
    <div class="card">{d1}</div>
    <div class="card">{d2}</div>
  </section>

  <section class="grid-2">
    <div class="card">{d3}</div>
    <div class="card">{d4}</div>
  </section>

  <section class="card">
    <h2>Resumo Financeiro e Operacional por Especialidade</h2>
    <table>
      <thead>
        <tr>
          <th>Especialidade</th>
          <th>Agendamentos</th>
          <th>Receita Estimada</th>
          <th>Ticket Médio</th>
          <th>Agenda</th>
          <th>Lembrete 24h</th>
        </tr>
      </thead>
      <tbody>
        {"".join(linhas_esp)}
      </tbody>
    </table>
  </section>

  <footer>
    AgendaOps AI · Portfólio técnico de Wendell Barbosa Costa
    (Tecnólogo em Ciência de Dados e Inteligência Artificial — Instituto Infnet) ·
    {resumo['total_webhooks_recebidos']} webhooks ({resumo['webhooks_duplicados_ignorados']}
    duplicados ignorados · {resumo['silencio_ia_pausada']} silenciados ia_pausada) ·
    {resumo['registros_pii_removida']} redação PII LGPD · SHA-256.
  </footer>
</div>
</body>
</html>
"""
    html_out.parent.mkdir(parents=True, exist_ok=True)
    html_out.write_text(doc_html, encoding="utf-8")


def gerar_tudo(
    atend_csv: Path = DEFAULT_ATEND_CSV,
    agend_csv: Path = DEFAULT_AGEND_CSV,
    resumo_json: Path = DEFAULT_RESUMO_JSON,
    html_out: Path = DEFAULT_HTML_OUT,
    charts_dir: Path = DEFAULT_CHARTS_DIR,
) -> None:
    atend, agend, resumo = _carregar(atend_csv, agend_csv, resumo_json)
    gerar_painel_html(atend, agend, resumo, html_out)
    _png_resolucao_transbordo(atend, resumo, charts_dir / "01_resolucao_transbordo.png")
    _png_receita_especialidades(agend, charts_dir / "02_receita_especialidades.png")


def main() -> None:
    gerar_tudo()
    print(f"Painel e gráficos gerados em {DEFAULT_HTML_OUT} e {DEFAULT_CHARTS_DIR}/")


if __name__ == "__main__":
    main()
