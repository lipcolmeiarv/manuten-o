"""Fachada de composição (Composition Root) do SGL refatorado."""

from typing import Dict

from sgl.application.servicos import (
    ServicoCotacao,
    ServicoPedidos,
    ServicoRelatorios,
    SolicitacaoPedido,
)
from sgl.domain.calculadores import CalculadoraOrcamento
from sgl.domain.modelos import StatusPedido
from sgl.domain.repositorios import (
    LoggerPort,
    NotificadorPort,
    PedidoRepository,
)
from sgl.infrastructure.notificacoes import LoggerMemoria, NotificadorConsole
from sgl.infrastructure.sqlite_repositorio import SqlitePedidoRepository


class SistemaGestaoLogistica:
    """Fachada enxuta que delega operações aos serviços especializados."""

    def __init__(
        self,
        repositorio: PedidoRepository | None = None,
        logger: LoggerPort | None = None,
        notificador: NotificadorPort | None = None,
        calculadora: CalculadoraOrcamento | None = None,
    ) -> None:
        self.repositorio = repositorio or SqlitePedidoRepository()
        self.logger = logger or LoggerMemoria()
        self.notificador = notificador or NotificadorConsole(self.logger)
        self._calculadora = calculadora or CalculadoraOrcamento()

        self.pedidos = ServicoPedidos(
            repositorio=self.repositorio,
            logger=self.logger,
            notificador=self.notificador,
            calculadora=self._calculadora,
        )
        self.cotacao = ServicoCotacao(calculadora=self._calculadora)
        self.relatorios = ServicoRelatorios(repositorio=self.repositorio)

    @property
    def total_faturado(self) -> float:
        """Retorna faturamento consistente calculado pelo repositório."""
        return self.pedidos.obter_total_faturado()

    def processar_pedido_entrega(
        self, solicitacao: SolicitacaoPedido
    ) -> Dict[str, object]:
        """Delega o processamento de pedido para o serviço especializado."""
        return self.pedidos.processar_pedido(solicitacao)

    def simular_cotacao_rapida(
        self,
        peso_kg: float,
        distancia_km: float,
        estado_origem: str,
        estado_destino: str,
        modalidade: str,
        cliente_vip: bool = False,
        tipo_carga: str = "GERAL",
        valor_declarado: float = 0.0,
    ) -> str:
        """Delega a cotação rápida padronizada em JSON."""
        return self.cotacao.simular_cotacao_rapida(
            peso_kg=peso_kg,
            distancia_km=distancia_km,
            estado_origem=estado_origem,
            estado_destino=estado_destino,
            modalidade=modalidade,
            cliente_vip=cliente_vip,
            tipo_carga=tipo_carga,
            valor_declarado=valor_declarado,
        )

    def atualizar_status_entrega(
        self, id_pedido: object, novo_status: object
    ) -> StatusPedido:
        """Delega atualização validada de status."""
        return self.pedidos.atualizar_status(id_pedido, novo_status)

    def gerar_relatorio_financeiro_texto(self) -> str:
        """Delega geração de relatório financeiro com dados mascarados."""
        return self.relatorios.gerar_relatorio_financeiro_texto()

    def exportar_dados_json(self) -> str:
        """Delega exportação JSON com proteção LGPD."""
        return self.relatorios.exportar_dados_json()
