"""Adaptadores de log seguro (LGPD) e notificação do SGL."""

from datetime import datetime
from typing import List

from sgl.domain.repositorios import LoggerPort, NotificadorPort


class LoggerMemoria(LoggerPort):
    """Logger em memória para auditoria segura sem dados pessoais expostos."""

    def __init__(self) -> None:
        self._registros: List[str] = []

    def registrar(self, nivel: str, mensagem: str) -> None:
        timestamp = datetime.now().isoformat(timespec="seconds")
        entrada = f"[{nivel.upper()}] {timestamp} - {mensagem}"
        self._registros.append(entrada)

    @property
    def registros(self) -> List[str]:
        """Retorna cópia imutável dos registros acumulados."""
        return list(self._registros)


class NotificadorConsole(NotificadorPort):
    """Notificador que registra envio usando e-mail mascarado."""

    def __init__(self, logger: LoggerPort | None = None) -> None:
        self._logger = logger

    def notificar_pedido_registrado(
        self, id_pedido: object, email_mascarado: str
    ) -> None:
        mensagem = (
            f"Notificação enviada para {email_mascarado}: "
            f"Pedido {id_pedido} registrado."
        )
        if self._logger is not None:
            self._logger.registrar("NOTIFICACAO", mensagem)
        else:
            print(mensagem)
