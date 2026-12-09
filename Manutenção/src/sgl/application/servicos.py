"""Casos de uso e serviços de aplicação do Sistema de Gestão Logística."""

from dataclasses import dataclass
import json
from typing import Dict

from sgl.domain.calculadores import CalculadoraOrcamento
from sgl.domain.excecoes import (
    ErroDominioSGL,
    PedidoNaoEncontradoError,
)
from sgl.domain.modelos import (
    Carga,
    Cliente,
    Endereco,
    OrcamentoFrete,
    Pedido,
    StatusPedido,
)
from sgl.domain.repositorios import (
    LoggerPort,
    NotificadorPort,
    PedidoRepository,
)


@dataclass(frozen=True)
class SolicitacaoPedido:
    """DTO de entrada que agrupa os dados para criação de um pedido."""

    id_pedido: object
    cliente: Cliente
    origem: Endereco
    destino: Endereco
    carga: Carga


class ServicoCotacao:
    """Serviço de simulação de cotação rápida padronizada (Ticket #106)."""

    def __init__(
        self, calculadora: CalculadoraOrcamento | None = None
    ) -> None:
        self._calculadora = calculadora or CalculadoraOrcamento()

    def calcular_orcamento(
        self,
        peso_kg: float,
        distancia_km: float,
        estado_origem: str,
        estado_destino: str,
        modalidade: str,
        cliente_vip: bool = False,
        tipo_carga: str = "GERAL",
        valor_declarado: float = 0.0,
    ) -> OrcamentoFrete:
        """Executa o cálculo compartilhado sem duplicação de regras."""
        origem = Endereco("", "", estado_origem, "")
        destino = Endereco("", "", estado_destino, "")
        carga = Carga(
            peso_kg=peso_kg,
            distancia_km=distancia_km,
            tipo_carga=tipo_carga,
            modalidade=modalidade,
            valor_declarado=valor_declarado,
        )
        return self._calculadora.calcular(
            carga=carga,
            estado_origem=origem.estado,
            estado_destino=destino.estado,
            cliente_vip=cliente_vip,
        )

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
        """Retorna cotação padronizada em JSON (valor e dias úteis)."""
        try:
            orcamento = self.calcular_orcamento(
                peso_kg=peso_kg,
                distancia_km=distancia_km,
                estado_origem=estado_origem,
                estado_destino=estado_destino,
                modalidade=modalidade,
                cliente_vip=cliente_vip,
                tipo_carga=tipo_carga,
                valor_declarado=valor_declarado,
            )
            payload: Dict[str, object] = {
                "modalidade": orcamento.modalidade,
                "valor": orcamento.total,
                "prazo_dias_uteis": orcamento.prazo_dias_uteis,
            }
        except ErroDominioSGL as erro:
            payload = {
                "erro": str(erro),
                "codigo": erro.__class__.__name__,
            }
        return json.dumps(payload, ensure_ascii=False)


class ServicoPedidos:
    """Caso de uso para processamento e ciclo de vida de pedidos."""

    def __init__(
        self,
        repositorio: PedidoRepository,
        logger: LoggerPort,
        notificador: NotificadorPort,
        calculadora: CalculadoraOrcamento | None = None,
    ) -> None:
        self._repositorio = repositorio
        self._logger = logger
        self._notificador = notificador
        self._calculadora = calculadora or CalculadoraOrcamento()

    def processar_pedido(
        self, solicitacao: SolicitacaoPedido
    ) -> Dict[str, object]:
        """Calcula orçamento, cria pedido, persiste e registra evento."""
        orcamento = self._calculadora.calcular(
            carga=solicitacao.carga,
            estado_origem=solicitacao.origem.estado,
            estado_destino=solicitacao.destino.estado,
            cliente_vip=solicitacao.cliente.vip,
        )
        pedido = Pedido(
            id_pedido=solicitacao.id_pedido,
            cliente=solicitacao.cliente,
            origem=solicitacao.origem,
            destino=solicitacao.destino,
            carga=solicitacao.carga,
            orcamento=orcamento,
        )
        self._repositorio.salvar(pedido)

        self._logger.registrar(
            "INFO",
            (
                f"Pedido {pedido.id_pedido} criado para "
                f"{pedido.cliente.nome} (CPF: {pedido.cliente.cpf_mascarado} "
                f"| Email: {pedido.cliente.email_mascarado}). "
                f"Total: R$ {pedido.orcamento.total:.2f}"
            ),
        )
        self._notificador.notificar_pedido_registrado(
            pedido.id_pedido, pedido.cliente.email_mascarado
        )
        return pedido.para_dicionario_mascarado()

    def atualizar_status(
        self, id_pedido: object, novo_status: object
    ) -> StatusPedido:
        """Valida transição, atualiza repositório e registra log."""
        pedido = self._repositorio.buscar_por_id(id_pedido)
        if pedido is None:
            self._logger.registrar(
                "ERRO",
                f"Pedido {id_pedido} não encontrado para atualização.",
            )
            raise PedidoNaoEncontradoError(
                f"Pedido '{id_pedido}' não encontrado."
            )

        status_anterior = pedido.status
        status_novo = pedido.alterar_status(novo_status)
        self._repositorio.atualizar_status(id_pedido, status_novo)

        self._logger.registrar(
            "STATUS",
            (
                f"Pedido {id_pedido} (CPF {pedido.cliente.cpf_mascarado}) "
                f"alterado de {status_anterior.value} para {status_novo.value}"
            ),
        )
        return status_novo

    def obter_total_faturado(self) -> float:
        """Retorna faturamento acumulado dos pedidos não cancelados."""
        return self._repositorio.calcular_total_faturado()


class ServicoRelatorios:
    """Serviço dedicado à geração de relatórios com proteção LGPD."""

    def __init__(self, repositorio: PedidoRepository) -> None:
        self._repositorio = repositorio

    def gerar_relatorio_financeiro_texto(self) -> str:
        """Gera relatório financeiro textual sem exposição de CPF/e-mail."""
        pedidos = self._repositorio.listar_todos()
        total_faturado = self._repositorio.calcular_total_faturado()
        linhas = ["=== RELATÓRIO FINANCEIRO SGL ==="]
        for pedido in pedidos:
            linhas.append(
                f"ID: {pedido.id_pedido} | Cliente: {pedido.cliente.nome} "
                f"({pedido.cliente.cpf_mascarado}) | "
                f"Status: {pedido.status.value} | "
                f"Total: R$ {pedido.orcamento.total:.2f}"
            )
        linhas.append(f"FATURAMENTO ACUMULADO: R$ {total_faturado:.2f}")
        return "\n".join(linhas)

    def exportar_dados_json(self) -> str:
        """Exporta pedidos em JSON com dados pessoais mascarados."""
        dados = [
            pedido.para_dicionario_mascarado()
            for pedido in self._repositorio.listar_todos()
        ]
        return json.dumps(dados, indent=2, ensure_ascii=False)
