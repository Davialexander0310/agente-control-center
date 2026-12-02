"""
Template pronto para conectar qualquer agente Python, CrewAI, LangGraph ou script
ao Agent Control Center (Jarvis Governance).
"""
from functools import wraps
from acc_client import ACCClient

client = ACCClient(agent_id="automacao-real-01", agent_name="Agente Operacional")


def governanca_jarvis(acao_titulo: str, severity: str = "info"):
    """Decorator que submete uma funcao ao filtro de risco antes de executar."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            payload = {"args": str(args), "kwargs": str(kwargs)}
            if "valor" in kwargs:
                payload["valor"] = kwargs["valor"]

            autorizado = client.request_approval(
                title=acao_titulo,
                description=f"Execucao da funcao {func.__name__}",
                severity=severity,
                payload=payload,
            )
            if not autorizado:
                raise PermissionError(f"Acao bloqueada pelo operador: {acao_titulo}")

            try:
                resultado = func(*args, **kwargs)
                client.send_event("task.completed", f"Concluido: {acao_titulo}")
                return resultado
            except Exception as exc:
                client.send_event(
                    "error.raised",
                    f"Falha em {acao_titulo}: {exc}",
                    severity="critical",
                )
                raise
        return wrapper
    return decorator


@governanca_jarvis("Sincronizar base interna de clientes")
def sincronizar_rotina():
    print("Sincronizando registros internos...")


@governanca_jarvis("Disparar campanha de e-mail para 1.200 contatos", severity="high")
def disparar_campanha(valor: float = 0.0):
    print("Disparando e-mails externos autorizados!")


if __name__ == "__main__":
    sincronizar_rotina()
    disparar_campanha(valor=0.0)
