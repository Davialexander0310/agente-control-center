"""Single source of truth for actions exposed by the Windows Executor.

Every action remains explicitly allowlisted in the executor implementation.
The catalog is descriptive metadata, not executable code.
"""

from __future__ import annotations

from typing import Any


_ACTIONS: dict[str, dict[str, Any]] = {
    "open_notepad": {
        "id": "open_notepad",
        "title": "Abrir o Bloco de Notas",
        "description": "Abre o Bloco de Notas do Windows.",
        "category": "Aplicativos",
        "platforms": ["windows"],
        "risk": "low",
        "requires_approval": True,
        "enabled": True,
    },
}


def get_action_definition(action_id: str) -> dict[str, Any] | None:
    """Return a copy of a registered action, or None for unknown IDs."""
    action = _ACTIONS.get(action_id)
    return dict(action) if action else None


def list_available_actions() -> list[dict[str, Any]]:
    """Return only enabled actions and only public catalog metadata."""
    public_fields = (
        "id",
        "title",
        "description",
        "category",
        "platforms",
        "risk",
        "requires_approval",
    )
    return [
        {field: action[field] for field in public_fields}
        for action in _ACTIONS.values()
        if action.get("enabled") is True
    ]
