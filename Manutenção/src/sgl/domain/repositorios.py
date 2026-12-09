"""Interfaces (Ports) do domínio para persistência, logs e notificações."""

from abc import ABC, abstractmethod
from typing import List, Optional

from sgl.domain.modelos import Pedido, StatusPedido


class PedidoRepository(ABC):
    """Contrato de persistência de pedidos (DIP / Repository Pattern)."""

    @abstractmethod
    def salvar(self, pedido: Pedido) -> None:
        """Persiste um novo pedido de entrega."""

    @abstractmethod
    def buscar_por_id(self, id_pedido: object) -> Optional[Pedido]:
        """Recupera um pedido pelo identificador ou retorna None."""

    @abstractmethod
    def listar_todos(self) -> List[Pedido]:
        """Retorna todos os pedidos persistidos em ordem de criação."""

    @abstractmethod
    def atualizar_status(
        self, id_pedido: object, novo_status: StatusPedido
    ) -> None:
        """Atualiza de forma transacional o status de um pedido existente."""

    @abstractmethod
    def calcular_total_faturado(self) -> float:
        """Calcula o faturamento total considerando apenas pedidos ativos."""


class LoggerPort(ABC):
    """Contrato para registro seguro de eventos do sistema."""

    @abstractmethod
    def registrar(self, nivel: str, mensagem: str) -> None:
        """Registra uma mensagem de log classificada por nível."""


class NotificadorPort(ABC):
    """Contrato para envio de notificações de pedidos."""

    @abstractmethod
    def notificar_pedido_registrado(
        self, id_pedido: object, email_mascarado: str
    ) -> None:
        """Notifica o registro do pedido sem expor dados sensíveis em log."""
