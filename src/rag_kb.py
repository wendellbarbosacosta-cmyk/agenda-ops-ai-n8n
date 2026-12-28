"""Buscador RAG factual determinístico sobre data/kb_clinica.json (exige doc_id)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from src.models import DocumentoKB

DEFAULT_KB_PATH = Path("data/kb_clinica.json")
CONF_THRESHOLD = 0.70


def normalizar_texto(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", (texto or "").lower())
    sem_acento = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9\s]", " ", sem_acento)


class BaseConhecimentoRAG:
    """Recupera documentos oficiais citando doc_id e calcula confiança determinística."""

    def __init__(self, kb_path: Path = DEFAULT_KB_PATH) -> None:
        raw = json.loads(kb_path.read_text(encoding="utf-8"))
        self.docs: list[DocumentoKB] = [DocumentoKB.model_validate(item) for item in raw]

    def por_especialidade(self, especialidade: str) -> DocumentoKB | None:
        esp = normalizar_texto(especialidade).strip()
        for doc in self.docs:
            if doc.especialidade and normalizar_texto(doc.especialidade).strip() == esp:
                return doc
        return None

    def buscar(self, pergunta: str, top_k: int = 2) -> tuple[list[DocumentoKB], float]:
        norm = normalizar_texto(pergunta)
        tokens = set(norm.split())
        if not tokens:
            return [], 0.0

        pontuados: list[tuple[float, DocumentoKB]] = []
        for doc in self.docs:
            hits = 0
            for kw in doc.palavras_chave:
                kw_n = normalizar_texto(kw).strip()
                if kw_n and (kw_n in tokens or kw_n in norm):
                    hits += 1
            if hits > 0:
                score = min(1.0, 0.55 + (hits * 0.18))
                if doc.especialidade and normalizar_texto(doc.especialidade) in norm:
                    score = min(1.0, score + 0.18)
                pontuados.append((round(score, 2), doc))

        if not pontuados:
            return [], 0.0

        pontuados.sort(key=lambda item: (-item[0], item[1].doc_id))
        melhor_conf = pontuados[0][0]
        selecionados = [doc for _, doc in pontuados[:top_k]]
        return selecionados, melhor_conf
