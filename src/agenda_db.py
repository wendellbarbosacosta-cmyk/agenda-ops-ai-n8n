"""Banco relacional SQLite com idempotência, mute humano e trava UNIQUE anti-choque."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from src.models import SlotAgenda

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS mensagens_processadas (
    message_id TEXT PRIMARY KEY,
    telefone_hash TEXT NOT NULL,
    processado_em_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contatos_estado (
    telefone_hash TEXT PRIMARY KEY,
    ia_pausada INTEGER NOT NULL DEFAULT 0,
    opt_out INTEGER NOT NULL DEFAULT 0,
    motivo_pausa TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS slots_agenda (
    slot_id TEXT PRIMARY KEY,
    profissional_id TEXT NOT NULL,
    especialidade TEXT NOT NULL,
    data_hora_inicio TEXT NOT NULL,
    duracao_min INTEGER NOT NULL,
    valor_brl REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'DISPONIVEL',
    paciente_hash TEXT DEFAULT '',
    UNIQUE(profissional_id, data_hora_inicio)
);
"""

_ESPECIALIDADES_SEED = (
    ("PROF-F1", "fisioterapia", 50, 160.0),
    ("PROF-N1", "nutricao", 60, 220.0),
    ("PROF-P1", "psicologia", 50, 190.0),
    ("PROF-L1", "pilates", 50, 120.0),
)


class AgendaDB:
    """Persistência transacional determinística impedindo 100% de choque de agenda."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA_SQL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def seed_slots(self, data_inicial: datetime | None = None, dias: int = 10) -> int:
        base = data_inicial or datetime(2027, 1, 4, 8, 0)
        inseridos = 0
        horarios = (8, 9, 10, 11, 14, 15, 16, 17)
        for d in range(dias):
            dia = base + timedelta(days=d)
            if dia.weekday() == 6:  # domingo fechado
                continue
            horas_dia = (8, 9, 10, 11) if dia.weekday() == 5 else horarios
            for h in horas_dia:
                dt_iso = f"{dia.strftime('%Y-%m-%d')}T{h:02d}:00:00-03:00"
                for prof_id, esp, dur, val in _ESPECIALIDADES_SEED:
                    slot_id = f"SL-{dia.strftime('%Y%m%d')}-{h:02d}00-{prof_id[-2:]}"
                    cur = self.conn.execute(
                        "INSERT OR IGNORE INTO slots_agenda "
                        "(slot_id, profissional_id, especialidade, data_hora_inicio, "
                        "duracao_min, valor_brl, status) VALUES (?, ?, ?, ?, ?, ?, 'DISPONIVEL')",
                        (slot_id, prof_id, esp, dt_iso, dur, val),
                    )
                    inseridos += cur.rowcount
        self.conn.commit()
        return inseridos

    def registrar_mensagem_se_nova(
        self, message_id: str, telefone_hash: str, timestamp_utc: str
    ) -> bool:
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO mensagens_processadas "
            "(message_id, telefone_hash, processado_em_utc) VALUES (?, ?, ?)",
            (message_id, telefone_hash, timestamp_utc),
        )
        self.conn.commit()
        return cur.rowcount == 1

    def obter_estado_contato(self, telefone_hash: str) -> tuple[bool, bool]:
        row = self.conn.execute(
            "SELECT ia_pausada, opt_out FROM contatos_estado WHERE telefone_hash = ?",
            (telefone_hash,),
        ).fetchone()
        if not row:
            return False, False
        return bool(row["ia_pausada"]), bool(row["opt_out"])

    def pausar_ia(self, telefone_hash: str, motivo: str) -> None:
        self.conn.execute(
            "INSERT INTO contatos_estado (telefone_hash, ia_pausada, opt_out, motivo_pausa) "
            "VALUES (?, 1, 0, ?) "
            "ON CONFLICT(telefone_hash) DO UPDATE SET "
            "ia_pausada = 1, motivo_pausa = excluded.motivo_pausa",
            (telefone_hash, motivo),
        )
        self.conn.commit()

    def registrar_opt_out(self, telefone_hash: str) -> None:
        self.conn.execute(
            "INSERT INTO contatos_estado (telefone_hash, ia_pausada, opt_out, motivo_pausa) "
            "VALUES (?, 1, 1, 'OPT_OUT_PARAR') "
            "ON CONFLICT(telefone_hash) DO UPDATE SET ia_pausada = 1, opt_out = 1, "
            "motivo_pausa = 'OPT_OUT_PARAR'",
            (telefone_hash,),
        )
        self.conn.commit()

    def buscar_slot_livre(
        self, especialidade: str, slot_preferido: str | None = None
    ) -> SlotAgenda | None:
        if slot_preferido:
            row = self.conn.execute(
                "SELECT * FROM slots_agenda WHERE slot_id = ? AND status = 'DISPONIVEL'",
                (slot_preferido,),
            ).fetchone()
            if row:
                return SlotAgenda.model_validate(dict(row))
            return None
        row = self.conn.execute(
            "SELECT * FROM slots_agenda WHERE especialidade = ? AND status = 'DISPONIVEL' "
            "ORDER BY data_hora_inicio ASC LIMIT 1",
            (especialidade.lower(),),
        ).fetchone()
        return SlotAgenda.model_validate(dict(row)) if row else None

    def reservar_slot_atomico(self, slot_id: str, telefone_hash: str) -> SlotAgenda | None:
        cur = self.conn.execute(
            "UPDATE slots_agenda SET status = 'RESERVADO', paciente_hash = ? "
            "WHERE slot_id = ? AND status = 'DISPONIVEL'",
            (telefone_hash, slot_id),
        )
        self.conn.commit()
        if cur.rowcount != 1:
            return None
        row = self.conn.execute(
            "SELECT * FROM slots_agenda WHERE slot_id = ?", (slot_id,)
        ).fetchone()
        return SlotAgenda.model_validate(dict(row)) if row else None

    def contar_conflitos_agenda(self) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS dup FROM ("
            "  SELECT profissional_id, data_hora_inicio FROM slots_agenda "
            "  WHERE status = 'RESERVADO' "
            "  GROUP BY profissional_id, data_hora_inicio HAVING COUNT(*) > 1"
            ")"
        ).fetchone()
        return int(row["dup"]) if row else 0
