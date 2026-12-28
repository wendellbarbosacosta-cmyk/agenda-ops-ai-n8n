"""Guardrail LGPD (Saúde / Art. 11): hash SHA-256 para BI e redação de PII em logs."""

from __future__ import annotations

import hashlib
import os
import re

_PLACEHOLDER = "[REMOVIDO_LGPD]"
_DEFAULT_SALT = "agenda-ops-demo-salt-2026"

_PADRAO_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
_PADRAO_CELULAR_BR = re.compile(r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?\s?9\d{4}-?\d{4}(?!\d)")
_DOMINIOS_PESSOAIS = (
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.com",
    "yahoo.com.br",
    "icloud.com",
    "uol.com.br",
    "bol.com.br",
    "live.com",
)
_PADRAO_EMAIL_PESSOAL = re.compile(
    r"\b[\w.+-]+@(?:" + "|".join(re.escape(d) for d in _DOMINIOS_PESSOAIS) + r")\b",
    re.IGNORECASE,
)


def gerar_hash_telefone(telefone: str, salt: str | None = None) -> str:
    """Converte telefone em hash SHA-256 truncado (16 hex) para relatórios de BI."""
    digitos = re.sub(r"\D", "", telefone or "")
    efetivo = (salt if salt is not None else os.getenv("HASH_SALT_BI", _DEFAULT_SALT)).strip()
    return hashlib.sha256(f"{efetivo}:{digitos}".encode()).hexdigest()[:16]


def sanitizar_texto_lgpd(texto: str) -> tuple[str, str, list[str]]:
    """Mascara CPF, celulares BR e e-mails pessoais antes de gravar logs/BI."""
    if not texto:
        return "", "OK_ANONIMIZADO", []

    alertas: list[str] = []
    limpo = texto

    limpo, n_cpf = _PADRAO_CPF.subn(_PLACEHOLDER, limpo)
    if n_cpf:
        alertas.append(f"CPF:{n_cpf}")

    limpo, n_cel = _PADRAO_CELULAR_BR.subn(_PLACEHOLDER, limpo)
    if n_cel:
        alertas.append(f"CELULAR_PF:{n_cel}")

    limpo, n_email = _PADRAO_EMAIL_PESSOAL.subn(_PLACEHOLDER, limpo)
    if n_email:
        alertas.append(f"EMAIL_PESSOAL:{n_email}")

    status = "PII_REMOVIDA" if alertas else "OK_ANONIMIZADO"
    return limpo, status, alertas
