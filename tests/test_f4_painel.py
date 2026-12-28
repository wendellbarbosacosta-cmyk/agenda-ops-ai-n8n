"""Testes de integridade do painel HTML, gráficos 300 DPI e capa (F4/F5)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from src.gerar_painel import gerar_tudo

ROOT = Path(__file__).resolve().parent.parent


def test_gerar_painel_e_graficos(tmp_path: Path) -> None:
    html_out = tmp_path / "painel_agenda_ops.html"
    charts_dir = tmp_path / "graficos"
    gerar_tudo(
        atend_csv=ROOT / "outputs/atendimentos_150.csv",
        agend_csv=ROOT / "outputs/agendamentos_confirmados.csv",
        resumo_json=ROOT / "outputs/resumo_kpis.json",
        html_out=html_out,
        charts_dir=charts_dir,
    )
    txt = html_out.read_text(encoding="utf-8")
    assert len(txt) > 5000
    assert "78,7%" in txt
    assert "9.660,00" in txt
    assert "2,64" in txt
    assert "0,0%" in txt
    assert "55610000" not in txt  # zero raw phones!

    for png in ("01_resolucao_transbordo.png", "02_receita_especialidades.png"):
        p = charts_dir / png
        assert p.exists()
        with Image.open(p) as img:
            w, h = img.size
            assert w >= 1800 and h >= 900


def test_capa_portfolio_dimensoes_exatas() -> None:
    capa = ROOT / "outputs/capa_agenda_ops_1280x769.png"
    assert capa.exists()
    assert capa.stat().st_size > 20_000
    with Image.open(capa) as img:
        assert img.size == (1280, 769)
        assert img.mode == "RGB"
