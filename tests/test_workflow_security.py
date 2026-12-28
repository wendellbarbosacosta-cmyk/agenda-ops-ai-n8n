"""Testes de segurança, zero segredos e integridade estrutural dos workflows n8n/Make."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
N8N_FILE = ROOT / "workflows/n8n/agenda_ops_whatsapp_n8n.json"
MAKE_FILE = ROOT / "workflows/make/agenda_ops_whatsapp_make_blueprint.json"
ENV_EXAMPLE = ROOT / ".env.example"

FORBIDDEN_NODE_KEYWORDS = (
    "sendemail",
    "emailsend",
    "gmail",
    "smtp",
    "mailgun",
    "sendgrid",
    "telegram",
    "twilio",
    "slack",
    "linkedin",
    "discord",
    "broadcast",
    "bulk",
)

SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"EAAG[0-9A-Za-z]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),
)


def _modulos_make(flow: list[dict[str, object]]) -> list[str]:
    mods: list[str] = []
    for n in flow:
        if "module" in n:
            mods.append(str(n["module"]).lower())
        if isinstance(n.get("routes"), list):
            for r in n["routes"]:  # type: ignore[union-attr]
                if isinstance(r, dict) and isinstance(r.get("flow"), list):
                    mods.extend(_modulos_make(r["flow"]))
    return mods


def test_n8n_estrutura_e_conexoes() -> None:
    wf = json.loads(N8N_FILE.read_text(encoding="utf-8"))
    assert wf["active"] is False
    nodes = wf["nodes"]
    assert len({n["id"] for n in nodes}) == len(nodes)
    assert len({n["name"] for n in nodes}) == len(nodes)
    nomes = {n["name"] for n in nodes}
    for orig, out in wf["connections"].items():
        assert orig in nomes
        for br in out.get("main", []):
            for edge in br:
                assert edge["node"] in nomes


def test_n8n_e_make_zero_nos_spam_ou_email() -> None:
    wf = json.loads(N8N_FILE.read_text(encoding="utf-8"))
    for node in wf["nodes"]:
        tipo = str(node.get("type", "")).lower()
        for forb in FORBIDDEN_NODE_KEYWORDS:
            assert forb not in tipo, f"Nó proibido [{tipo}] no n8n"

    bp = json.loads(MAKE_FILE.read_text(encoding="utf-8"))
    assert bp["active"] is False
    mods = _modulos_make(bp["flow"])
    assert len(mods) >= 7
    for mod in mods:
        for forb in FORBIDDEN_NODE_KEYWORDS:
            assert forb not in mod, f"Módulo proibido [{mod}] no Make"


def test_invariantes_e_paridade_env_example() -> None:
    raw = N8N_FILE.read_text(encoding="utf-8")
    for inv in (
        "message_id",
        "ia_pausada",
        "PARAR",
        "CLINICO_URGENCIA",
        "DESCONTO_NEGOCIACAO",
        "[REMOVIDO_LGPD]",
        "HASH_SALT_BI",
        "KB_CONFIDENCE_THRESHOLD",
    ):
        assert inv in raw, f"Invariante obrigatória ausente: {inv}"

    env_decl = {
        line.split("=", 1)[0].strip()
        for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#") and "=" in line
    }
    env_used = set(re.findall(r"\$env\.([A-Z0-9_]+)", raw))
    assert env_used == env_decl, (
        f"Diferença .env.example vs n8n: usadas-decl={env_used - env_decl} "
        f"decl-usadas={env_decl - env_used}"
    )


def test_zero_segredos_em_todo_repositorio() -> None:
    exts = {".json", ".md", ".py", ".yml", ".yaml", ".example", ".toml", ".csv", ".html"}
    for arq in ROOT.rglob("*"):
        if ".git" in arq.parts or ".pytest_cache" in arq.parts or ".ruff_cache" in arq.parts:
            continue
        if arq.is_file() and arq.suffix in exts and arq.name != "test_workflow_security.py":
            txt = arq.read_text(encoding="utf-8", errors="ignore")
            for pat in SECRET_PATTERNS:
                assert not pat.search(txt), f"Possível chave secreta em {arq}"
