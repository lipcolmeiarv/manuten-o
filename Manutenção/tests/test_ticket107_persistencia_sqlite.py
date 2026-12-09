"""Testes de persistência e integração em SQLite (Ticket #107)."""

import inspect
import pytest

from sgl.application.fachada import SistemaGestaoLogistica
from sgl.domain import calculadores, estrategias_frete, modelos, repositorios
from sgl.domain.excecoes import PedidoDuplicadoError
from sgl.domain.modelos import StatusPedido
from sgl.infrastructure.sqlite_repositorio import SqlitePedidoRepository
from tests.conftest import criar_solicitacao_padrao


def test_persistencia_e_recuperacao_apos_reinicializacao(tmp_path):
    db_file = tmp_path / "dados" / "logitrack.db"

    repo1 = SqlitePedidoRepository(db_file)
    sgl1 = SistemaGestaoLogistica(repositorio=repo1)
    pedido = sgl1.processar_pedido_entrega(
        criar_solicitacao_padrao(id_pedido="PED-900", peso_kg=40.0)
    )
    sgl1.atualizar_status_entrega("PED-900", "EM_TRANSITO")

    # Simula reinicialização completa apontando para o mesmo SQLite
    repo2 = SqlitePedidoRepository(db_file)
    sgl2 = SistemaGestaoLogistica(repositorio=repo2)

    recuperado = repo2.buscar_por_id("PED-900")
    assert recuperado is not None
    assert recuperado.status == StatusPedido.EM_TRANSITO
    assert recuperado.orcamento.total == pedido["total"]
    assert sgl2.total_faturado == pedido["total"]
    assert len(repo2.listar_todos()) == 1


def test_pedido_duplicado_levanta_erro_sem_corromper_banco(tmp_path):
    db_file = tmp_path / "dup.db"
    sgl = SistemaGestaoLogistica(repositorio=SqlitePedidoRepository(db_file))
    sgl.processar_pedido_entrega(criar_solicitacao_padrao(id_pedido="PED-DUP"))

    with pytest.raises(PedidoDuplicadoError):
        sgl.processar_pedido_entrega(
            criar_solicitacao_padrao(id_pedido="PED-DUP")
        )

    assert len(sgl.repositorio.listar_todos()) == 1


def test_consulta_parametrizada_resiste_a_sql_injection(tmp_path):
    db_file = tmp_path / "sec.db"
    repo = SqlitePedidoRepository(db_file)
    sgl = SistemaGestaoLogistica(repositorio=repo)
    sgl.processar_pedido_entrega(criar_solicitacao_padrao(id_pedido="SAFE-1"))

    resultado = repo.buscar_por_id("SAFE-1' OR '1'='1")
    assert resultado is None
    assert len(repo.listar_todos()) == 1


def test_variavel_ambiente_sgl_db_path(tmp_path, monkeypatch):
    destino = tmp_path / "env_sgl.db"
    monkeypatch.setenv("SGL_DB_PATH", str(destino))
    repo = SqlitePedidoRepository()
    assert destino.exists()
    assert repo.listar_todos() == []


def test_camada_dominio_nao_depende_de_sqlite():
    for modulo in (modelos, calculadores, estrategias_frete, repositorios):
        codigo = inspect.getsource(modulo)
        assert "sqlite3" not in codigo
