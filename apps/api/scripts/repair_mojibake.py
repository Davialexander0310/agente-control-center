"""Safely repair legacy CP437-decoded UTF-8 text in COSMOS SQLite records.

Run from apps/api:
    python -m scripts.repair_mojibake          # preview only
    python -m scripts.repair_mojibake --apply  # write changes
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass

from app import models
from app.database import SessionLocal


@dataclass(frozen=True)
class Change:
    table: str
    record_id: str
    field: str
    before: str
    after: str


def repair_cp437_mojibake(value: str | None) -> str | None:
    """Reverse UTF-8 bytes that were mistakenly decoded as CP437.

    Only attempt conversion when known CP437 mojibake markers are present,
    the byte round-trip is valid UTF-8, and the result removes those markers.
    """
    if value is None or not any(marker in value for marker in ("├", "┬")):
        return value
    try:
        candidate = value.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
    if candidate == value:
        return value
    if any(marker in candidate for marker in ("├", "┬", "�")):
        return value
    return candidate


def collect_changes(db) -> list[Change]:
    changes: list[Change] = []
    for event in db.query(models.Event).all():
        repaired = repair_cp437_mojibake(event.title)
        if repaired != event.title:
            changes.append(Change("events", event.event_id, "title", event.title, repaired))
    for session in db.query(models.AgentSession).filter(
        models.AgentSession.provider == "opencode"
    ).all():
        repaired = repair_cp437_mojibake(session.display_name)
        if repaired != session.display_name:
            changes.append(Change("agent_sessions", session.id, "display_name",
                                  session.display_name, repaired))
        if session.display_name in (
            "OpenCode concluiu uma execução",
            "Ciclo de execução OpenCode concluído",
            "OpenCode iniciou uma execução",
            "Ciclo de execução OpenCode iniciado",
        ):
            changes.append(Change("agent_sessions", session.id, "display_name",
                                  session.display_name, "Sessão OpenCode"))
    return changes


def apply_changes(db, changes: list[Change]) -> int:
    updated = 0
    for change in changes:
        if change.table == "events":
            record = db.get(models.Event, change.record_id)
        else:
            record = db.get(models.AgentSession, change.record_id)
        if record is None or getattr(record, change.field) != change.before:
            continue
        setattr(record, change.field, change.after)
        updated += 1
    db.commit()
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description="Reparar textos antigos do COSMOS.")
    parser.add_argument("--apply", action="store_true", help="Gravar as correções no banco.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        changes = collect_changes(db)
        if not changes:
            print("Nenhum texto elegível para correção foi encontrado.")
            return 0

        print(f"{len(changes)} correção(ões) encontrada(s).")
        for change in changes:
            print(f"[{change.table}:{change.record_id}] {change.field}")
            print(f"  ANTES: {change.before}")
            print(f"  DEPOIS: {change.after}")

        if not args.apply:
            print("\nPrévia בלבד: nenhum dado foi alterado. Use --apply para confirmar.")
            return 0

        updated = apply_changes(db, changes)
        print(f"\nCorreções gravadas: {updated}.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
