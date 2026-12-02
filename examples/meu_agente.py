import sys
from functools import wraps
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from acc_client import ACCClient

jarvis = ACCClient(
    agent_id="bot-operacional-01",
    agent_name="Bot Operacional",
    base_url="http://127.0.0.1:8000",
)


def governanca_jarvis(acao: str, severity: str = "info"):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            payload = {"funcao": func.__name__}
            if "valor" in kwargs:
                payload["valor"] = kwargs["valor"]

            autorizado = jarvis.request_approval(
                title=acao,
                description=f"Chamada de {func.__name__}",
                severity=severity,
                payload=payload,
            )
            if not autorizado:
                raise PermissionError(f"Bloqueado pelo operador no Jarvis: {acao}")

            try:
                resultado = func(*args, **kwargs)
                jarvis.send_event("task.completed", f"Concluido: {acao}")
                return resultado
            except Exception as erro:
                jarvis.send_event(
                    "error.raised",
                    f"Erro em {acao}: {erro}",
                    severity="critical",
                )
                raise

        return wrapper
    return decorator


@governanca_jarvis("Atualizar planilha interna de leads")
def atualizar_planilha():
    print("Planilha atualizada sem interromper o operador.")


@governanca_jarvis("Enviar transferencia PIX para fornecedor", severity="high")
def pagar_fornecedor(chave_pix: str, valor: float):
    print(f"PIX de R$ {valor:.2f} enviado para {chave_pix}!")


if __name__ == "__main__":
    atualizar_planilha()
    pagar_fornecedor(chave_pix="financeiro@empresa.com", valor=850.00)
