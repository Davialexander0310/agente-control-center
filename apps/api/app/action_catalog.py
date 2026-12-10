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
    "open_calculator": {
        "id": "open_calculator",
        "title": "Abrir a Calculadora",
        "description": "Abre a Calculadora do Windows.",
        "category": "Aplicativos",
        "platforms": ["windows"],
        "risk": "low",
        "requires_approval": True,
        "enabled": True,
    },
    "open_browser": {
        "id": "open_browser",
        "title": "Abrir o Navegador",
        "description": "Abre o navegador padrão em uma página pública reservada para testes (example.com).",
        "category": "Aplicativos",
        "platforms": ["windows"],
        "risk": "low",
        "requires_approval": True,
        "enabled": True,
    },
    "get_system_info": {
        "id": "get_system_info",
        "title": "Consultar informações do sistema",
        "description": "Retorna sistema operacional, versão, arquitetura e versão do Python.",
        "category": "Sistema",
        "platforms": ["windows"],
        "risk": "low",
        "requires_approval": True,
        "enabled": True,
    },
    "get_running_processes": {
        "id": "get_running_processes",
        "title": "Listar processos em execução",
        "description": "Retorna nomes e identificadores dos primeiros 20 processos, sem argumentos ou caminhos.",
        "category": "Sistema",
        "platforms": ["windows"],
        "risk": "medium",
        "requires_approval": True,
        "enabled": True,
    },
    "get_resource_usage": {
        "id": "get_resource_usage",
        "title": "Consultar uso de CPU e memória",
        "description": "Retorna carga média da CPU e uso total/livre de memória RAM.",
        "category": "Sistema",
        "platforms": ["windows"],
        "risk": "medium",
        "requires_approval": True,
        "enabled": True,
    },
    "capture_screen": {
        "id": "capture_screen",
        "title": "Capturar tela principal",
        "description": "Salva uma captura PNG local da tela principal; a imagem não é enviada ao ACC.",
        "category": "Diagnóstico",
        "platforms": ["windows"],
        "risk": "high",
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
