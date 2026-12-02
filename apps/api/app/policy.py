import json
from pathlib import Path
from typing import Any

DEFAULT_POLICY: dict[str, Any] = {
    "max_auto_approve_brl": 100.0,
    "require_human_on_unknown": False,
    "trusted_agents": [],
    "critical_keywords": [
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
    ],
}

POLICY_FILE = Path(__file__).resolve().parents[3] / "policies.json"


def load_policy() -> dict[str, Any]:
    if POLICY_FILE.exists():
        try:
            data = json.loads(POLICY_FILE.read_text(encoding="utf-8-sig"))
            merged = dict(DEFAULT_POLICY)
            merged.update(data)
            return merged
        except Exception:
            return dict(DEFAULT_POLICY)
    return dict(DEFAULT_POLICY)


def save_policy(new_policy: dict[str, Any]) -> dict[str, Any]:
    current = load_policy()
    if "max_auto_approve_brl" in new_policy:
        current["max_auto_approve_brl"] = float(new_policy["max_auto_approve_brl"])
    if "require_human_on_unknown" in new_policy:
        current["require_human_on_unknown"] = bool(new_policy["require_human_on_unknown"])
    if "trusted_agents" in new_policy and isinstance(new_policy["trusted_agents"], list):
        current["trusted_agents"] = [str(x).strip() for x in new_policy["trusted_agents"] if str(x).strip()]
    if "critical_keywords" in new_policy and isinstance(new_policy["critical_keywords"], list):
        current["critical_keywords"] = [str(x).strip().lower() for x in new_policy["critical_keywords"] if str(x).strip()]
    POLICY_FILE.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    return current


def evaluate_action_policy(
    title: str,
    description: str | None,
    severity: str,
    payload: dict[str, Any] | None,
    agent_id: str | None = None,
) -> tuple[bool, str]:
    policy = load_policy()
    data = payload or {}

    if data.get("requires_human") is True:
        return True, "Agente sinalizou explicitamente supervisão humana."

    if severity in ("high", "critical"):
        return True, f"Severidade classificada como '{severity}'."

    risk_tag = str(data.get("risk", "")).lower().strip()
    if risk_tag in ("high", "critical", "alto", "critico"):
        return True, f"Nível de risco declarado: '{risk_tag}'."

    limit = float(policy.get("max_auto_approve_brl", 100.0))
    for amount_key in ("valor", "amount", "value", "total"):
        raw_val = data.get(amount_key)
        if isinstance(raw_val, (int, float)) and raw_val > limit:
            return True, f"Valor R$ {raw_val:.2f} excede o limite autônomo de R$ {limit:.2f}."

    combined_text = f"{title} {description or ''}".lower()
    keywords = policy.get("critical_keywords", [])
    matched = [kw for kw in keywords if kw.lower() in combined_text]
    if matched:
        return True, f"Ação sensível detectada pelo filtro: '{matched[0]}'."

    if data.get("auto_approve") is True:
        return False, "Ação marcada como rotina segura pelo ecossistema."

    trusted = policy.get("trusted_agents", [])
    if agent_id and agent_id in trusted:
        return False, f"Agente '{agent_id}' está na lista de confiança para rotinas."

    if policy.get("require_human_on_unknown") is True:
        return True, "Modo restrito ativo: ações não mapeadas exigem aprovação."

    return False, "Rotina segura dentro da política (auto-aprovada)."
