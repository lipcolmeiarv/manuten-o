"""Testes para o Ticket #106 — Contrato JSON de simular_cotacao_rapida."""

import json
import pytest


@pytest.mark.parametrize(
    "modalidade,peso,distancia,prazo_esperado",
    [
        ("DRONE_URBANO", 5.0, 10.0, 1),
        ("EXPRESSO_AEREO", 10.0, 400.0, 1),
        ("EXPRESSO_AEREO", 10.0, 600.0, 2),
        ("REFRIGERADO", 20.0, 300.0, 2),
        ("REFRIGERADO", 20.0, 500.0, 3),
        ("RODOVIARIO_PADRAO", 50.0, 200.0, 3),
        ("RODOVIARIO_PADRAO", 50.0, 500.0, 5),
        ("RODOVIARIO_PADRAO", 50.0, 1200.0, 7),
        ("CARGA_PERIGOSA", 30.0, 250.0, 4),
        ("CARGA_PERIGOSA", 30.0, 700.0, 6),
        ("CARGA_PERIGOSA", 30.0, 1500.0, 8),
    ],
)
def test_cotacao_json_campos_tipos_e_prazos(
    sistema, modalidade, peso, distancia, prazo_esperado
):
    bruto = sistema.simular_cotacao_rapida(
        peso_kg=peso,
        distancia_km=distancia,
        estado_origem="SP",
        estado_destino="RJ",
        modalidade=modalidade,
    )
    assert isinstance(bruto, str)
    dados = json.loads(bruto)

    assert set(dados.keys()) == {"modalidade", "valor", "prazo_dias_uteis"}
    assert isinstance(dados["modalidade"], str)
    assert isinstance(dados["valor"], float)
    assert isinstance(dados["prazo_dias_uteis"], int)
    assert dados["modalidade"] == modalidade
    assert dados["prazo_dias_uteis"] == prazo_esperado
    assert dados["valor"] >= 50.0


@pytest.mark.parametrize(
    "peso,distancia,modalidade,codigo_esperado",
    [
        (-5, 10, "RODOVIARIO_PADRAO", "EntradaInvalidaError"),
        (10, 0, "RODOVIARIO_PADRAO", "EntradaInvalidaError"),
        (10, 10, "TELETRANSPORTE", "ModalidadeDesconhecidaError"),
        (20, 10, "DRONE_URBANO", "LimiteModalidadeExcedidoError"),
        (10, 40, "DRONE_URBANO", "LimiteModalidadeExcedidoError"),
    ],
)
def test_cotacao_json_retorna_erro_estruturado(
    sistema, peso, distancia, modalidade, codigo_esperado
):
    dados = json.loads(
        sistema.simular_cotacao_rapida(
            peso_kg=peso,
            distancia_km=distancia,
            estado_origem="SP",
            estado_destino="SP",
            modalidade=modalidade,
        )
    )
    assert dados["codigo"] == codigo_esperado
    assert "erro" in dados and isinstance(dados["erro"], str)
