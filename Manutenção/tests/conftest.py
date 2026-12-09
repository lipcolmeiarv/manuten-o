"""Fixtures compartilhadas para os testes do SGL (apenas dados fictícios)."""

import pytest

from sgl.application.fachada import SistemaGestaoLogistica
from sgl.application.servicos import SolicitacaoPedido
from sgl.domain.modelos import Carga, Cliente, Endereco
from sgl.infrastructure.notificacoes import LoggerMemoria, NotificadorConsole
from sgl.infrastructure.sqlite_repositorio import SqlitePedidoRepository


@pytest.fixture
def repositorio_memoria():
    repo = SqlitePedidoRepository(":memory:")
    yield repo
    repo.fechar()


@pytest.fixture
def logger_memoria():
    return LoggerMemoria()


@pytest.fixture
def sistema(repositorio_memoria, logger_memoria):
    notificador = NotificadorConsole(logger_memoria)
    return SistemaGestaoLogistica(
        repositorio=repositorio_memoria,
        logger=logger_memoria,
        notificador=notificador,
    )


def criar_solicitacao_padrao(
    id_pedido="PED-001",
    nome="Cliente Fictício",
    cpf="123.456.789-00",
    email="cliente.ficticio@exemplo.test",
    vip=False,
    estado_origem="SP",
    estado_destino="SP",
    peso_kg=10.0,
    distancia_km=100.0,
    tipo_carga="GERAL",
    modalidade="RODOVIARIO_PADRAO",
    valor_declarado=0.0,
) -> SolicitacaoPedido:
    """Fábrica auxiliar de solicitação fictícia para testes."""
    return SolicitacaoPedido(
        id_pedido=id_pedido,
        cliente=Cliente(nome=nome, cpf=cpf, email=email, vip=vip),
        origem=Endereco("Rua A, 10", "São Paulo", estado_origem, "01000-000"),
        destino=Endereco(
            "Av B, 20", "Campinas", estado_destino, "13000-000"
        ),
        carga=Carga(
            peso_kg=peso_kg,
            distancia_km=distancia_km,
            tipo_carga=tipo_carga,
            modalidade=modalidade,
            valor_declarado=valor_declarado,
        ),
    )
