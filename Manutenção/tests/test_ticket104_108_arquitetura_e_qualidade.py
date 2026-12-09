"""Testes para os Tickets #104 e #108 — Arquitetura, DRY e qualidade."""

import json
import pytest

import sgl
from sgl.application.servicos import ServicoCotacao, ServicoPedidos
from sgl.domain.modelos import StatusPedido
from sgl.domain.repositorios import (
    LoggerPort,
    NotificadorPort,
    PedidoRepository,
)
from tests.conftest import criar_solicitacao_padrao


class _RepoFake(PedidoRepository):
    def __init__(self):
        self.itens = {}

    def salvar(self, pedido):
        self.itens[pedido.id_pedido] = pedido

    def buscar_por_id(self, id_pedido):
        return self.itens.get(id_pedido)

    def listar_todos(self):
        return list(self.itens.values())

    def atualizar_status(self, id_pedido, novo_status):
        self.itens[id_pedido].status = novo_status

    def calcular_total_faturado(self):
        return sum(
            p.orcamento.total
            for p in self.itens.values()
            if p.status != StatusPedido.CANCELADO
        )


class _LoggerFake(LoggerPort):
    def __init__(self):
        self.eventos = []

    def registrar(self, nivel, mensagem):
        self.eventos.append((nivel, mensagem))


class _NotificadorFake(NotificadorPort):
    def __init__(self):
        self.enviados = []

    def notificar_pedido_registrado(self, id_pedido, email_mascarado):
        self.enviados.append((id_pedido, email_mascarado))


@pytest.mark.parametrize(
    "modalidade,peso,distancia,origem,destino",
    [
        ("RODOVIARIO_PADRAO", 600.0, 200.0, "SP", "SP"),
        ("EXPRESSO_AEREO", 150.0, 400.0, "SP", "RJ"),
        ("REFRIGERADO", 80.0, 350.0, "SP", "BA"),
        ("CARGA_PERIGOSA", 50.0, 120.0, "MG", "MG"),
    ],
)
def test_dry_consistencia_entre_pedido_e_cotacao_para_todas_modalidades(
    sistema, modalidade, peso, distancia, origem, destino
):
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido=f"DRY-{modalidade}",
            peso_kg=peso,
            distancia_km=distancia,
            estado_origem=origem,
            estado_destino=destino,
            modalidade=modalidade,
        )
    )
    cotacao = json.loads(
        sistema.simular_cotacao_rapida(
            peso_kg=peso,
            distancia_km=distancia,
            estado_origem=origem,
            estado_destino=destino,
            modalidade=modalidade,
        )
    )
    assert pedido["total"] == cotacao["valor"]


def test_codigo_morto_calcular_rota_antiga_v1_removido():
    assert not hasattr(sgl, "calcular_rota_antiga_v1")
    assert not hasattr(ServicoCotacao, "calcular_rota_antiga_v1")
    assert not hasattr(ServicoPedidos, "calcular_rota_antiga_v1")


def test_injecao_de_dependencias_com_implementacoes_substituiveis():
    repo = _RepoFake()
    logger = _LoggerFake()
    notificador = _NotificadorFake()
    servico = ServicoPedidos(repo, logger, notificador)

    servico.processar_pedido(criar_solicitacao_padrao(id_pedido="DIP-1"))
    assert "DIP-1" in repo.itens
    assert len(logger.eventos) == 1
    assert notificador.enviados == [("DIP-1", "c***@exemplo.test")]
