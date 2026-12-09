"""Regressão para o Ticket #101 — Máquina de estados e faturamento."""

import pytest

from sgl.domain.excecoes import (
    PedidoNaoEncontradoError,
    TransicaoStatusInvalidaError,
)
from sgl.domain.modelos import StatusPedido
from tests.conftest import criar_solicitacao_padrao


def test_fluxo_entrega_permitido_preserva_faturamento(sistema):
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="P-101")
    )
    total_inicial = pedido["total"]

    assert sistema.atualizar_status_entrega("P-101", "EM_TRANSITO") == (
        StatusPedido.EM_TRANSITO
    )
    assert sistema.atualizar_status_entrega("P-101", "ENTREGUE") == (
        StatusPedido.ENTREGUE
    )
    assert sistema.total_faturado == total_inicial


def test_bloqueia_entregue_para_cancelado_e_preserva_estado_e_faturamento(
    sistema,
):
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="P-102")
    )
    sistema.atualizar_status_entrega("P-102", "ENTREGUE")
    faturamento_antes = sistema.total_faturado

    with pytest.raises(TransicaoStatusInvalidaError):
        sistema.atualizar_status_entrega("P-102", "CANCELADO")

    persistido = sistema.repositorio.buscar_por_id("P-102")
    assert persistido is not None
    assert persistido.status == StatusPedido.ENTREGUE
    assert sistema.total_faturado == faturamento_antes
    assert sistema.total_faturado == pedido["total"]


def test_cancelamento_valido_abate_faturamento(sistema):
    p1 = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="P-103", peso_kg=20.0)
    )
    p2 = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="P-104", peso_kg=30.0)
    )
    assert sistema.total_faturado == round(p1["total"] + p2["total"], 2)

    status = sistema.atualizar_status_entrega("P-103", "CANCELADO")
    assert status == StatusPedido.CANCELADO
    assert sistema.total_faturado == p2["total"]


def test_cancelamento_em_transito_permitido_e_abate_faturamento(sistema):
    sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="P-105")
    )
    sistema.atualizar_status_entrega("P-105", "EM_TRANSITO")
    sistema.atualizar_status_entrega("P-105", "CANCELADO")

    assert sistema.total_faturado == 0.0


@pytest.mark.parametrize(
    "status_destino",
    ["PENDENTE_COLETA", "EM_TRANSITO", "ENTREGUE", "DESCONHECIDO"],
)
def test_transicoes_proibidas_a_partir_de_cancelado(sistema, status_destino):
    sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="P-106")
    )
    sistema.atualizar_status_entrega("P-106", "CANCELADO")

    with pytest.raises(TransicaoStatusInvalidaError):
        sistema.atualizar_status_entrega("P-106", status_destino)


def test_atualizar_pedido_inexistente_levanta_erro(sistema):
    with pytest.raises(PedidoNaoEncontradoError):
        sistema.atualizar_status_entrega("INEXISTENTE", "ENTREGUE")
