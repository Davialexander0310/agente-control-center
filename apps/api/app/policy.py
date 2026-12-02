from typing import Any

CRITICAL_KEYWORDS = (
    "produção",
    "producao",
    "deploy",
    "publicar",
    "pagamento",
    "pix",
    "transferência",
    "transferencia",
    "boleto",
    "fatura",
    "deletar",
    "excluir",
    "apagar",
    "drop",
    "truncate",
    "e-mail",
    "email",
    "disparo",
    "whatsapp",
    "mensagem externa",
    "senha",
    "credencial",
    "token",
    "chave",
)


def evaluate_action_policy(
    title: str,
    description: str | None,
    severity: str,
    payload: dict[str, Any] | None,
) -> tuple[bool, str]:
    data = payload or {}

    if data.get("requires_human") is True:
        return True, "Agente sinalizou explicitamente supervisão humana."

    if data.get("auto_approve") is True and severity not in ("high", "critical"):
        return False, "Ação marcada como rotina segura pelo ecossistema."

    if severity in ("high", "critical"):
        return True, f"Severidade classificada como '{severity}'."

    risk_tag = str(data.get("risk", "")).lower().strip()
    if risk_tag in ("high", "critical", "alto", "critico"):
        return True, f"Nível de risco declarado: '{risk_tag}'."

    combined_text = f"{title} {description or ''}".lower()
    matched = [kw for kw in CRITICAL_KEYWORDS if kw in combined_text]
    if matched:
        return True, f"Ação sensível detectada pelo filtro: '{matched[0]}'."

    return False, "Rotina segura dentro da política (auto-aprovada)."
