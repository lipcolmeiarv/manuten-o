"""Testes para o Ticket #105 — Nova modalidade DRONE_URBANO e OCP."""

import json
import pytest

from sgl.domain.calculadores import CalculadoraOrcamento
from sgl.domain.estrategias_frete import (
    EstrategiaFrete,
    RegistroEstrategiasFrete,
)
from sgl.domain.excecoes import (
    EntradaInvalidaError,
    LimiteModalidadeExcedidoError,
)
from sgl.domain.modelos import Carga
from tests.conftest import criar_solicitacao_padrao


def test_drone_urbano_calculo_e_limites_exatos(sistema):
    # Peso exatamente 15 kg e distância exatamente 30 km
    # Frete base: 45 + 1.80 * 30 = 99.00
    # Imposto SP->SP (7%) = 6.93; Total = 105.93
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-501",
            peso_kg=15.0,
            distancia_km=30.0,
            estado_origem="SP",
            estado_destino="SP",
            modalidade="DRONE_URBANO",
        )
    )
    assert pedido["valor_frete"] == 99.00
    assert pedido["imposto"] == 6.93
    assert pedido["total"] == 105.93
    assert pedido["prazo_dias_uteis"] == 1


def test_drone_urbano_integracao_cotacao_rapida(sistema):
    resposta = json.loads(
        sistema.simular_cotacao_rapida(
            peso_kg=5.0,
            distancia_km=10.0,
            estado_origem="SP",
            estado_destino="SP",
            modalidade="DRONE_URBANO",
        )
    )
    # Frete base 45 + 18 = 63.00; + 7% imposto = 67.41
    assert resposta == {
        "modalidade": "DRONE_URBANO",
        "valor": 67.41,
        "prazo_dias_uteis": 1,
    }


def test_drone_urbano_preserva_seguro_e_desconto_vip(sistema):
    # Distância 20 km -> frete base = 45 + 36 = 81.00
    # SP -> MG (12%): imposto = 9.72
    # Seguro PERECIVEIS (valor 1000 * 0.025 * 1.3) = 32.50
    # Subtotal = 123.22; VIP 5% = 6.161 -> Total = 117.059 -> 117.06
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-502",
            vip=True,
            peso_kg=8.0,
            distancia_km=20.0,
            estado_origem="SP",
            estado_destino="MG",
            tipo_carga="PERECIVEIS",
            modalidade="DRONE_URBANO",
            valor_declarado=1000.0,
        )
    )
    assert pedido["valor_frete"] == 81.00
    assert pedido["imposto"] == 9.72
    assert pedido["seguro"] == 32.50
    assert pedido["desconto"] == 6.16
    assert pedido["total"] == 117.06


def test_drone_urbano_rejeita_peso_acima_de_15kg(sistema):
    with pytest.raises(LimiteModalidadeExcedidoError):
        sistema.processar_pedido_entrega(
            criar_solicitacao_padrao(
                id_pedido="P-503",
                peso_kg=15.01,
                distancia_km=10.0,
                modalidade="DRONE_URBANO",
            )
        )


def test_drone_urbano_rejeita_distancia_acima_de_30km(sistema):
    with pytest.raises(LimiteModalidadeExcedidoError):
        sistema.processar_pedido_entrega(
            criar_solicitacao_padrao(
                id_pedido="P-504",
                peso_kg=5.0,
                distancia_km=30.01,
                modalidade="DRONE_URBANO",
            )
        )


@pytest.mark.parametrize(
    "peso,distancia",
    [
        (-1, 10),
        (0, 10),
        (5, -2),
        (5, 0),
        (True, 10),
        ("5", 10),
        (float("nan"), 10),
    ],
)
def test_rejeita_entradas_invalidas_ou_negativas(sistema, peso, distancia):
    with pytest.raises(EntradaInvalidaError):
        sistema.processar_pedido_entrega(
            criar_solicitacao_padrao(
                id_pedido="P-505",
                peso_kg=peso,
                distancia_km=distancia,
                modalidade="DRONE_URBANO",
            )
        )


def test_extensibilidade_ocp_nova_modalidade_sem_alterar_calculadora():
    class FreteBicicletaEletrica(EstrategiaFrete):
        codigo = "BIKE_CARGO"

        def calcular_frete_base(self, peso_kg, distancia_km):
            return 20.0 + distancia_km * 1.2

        def estimar_prazo_dias_uteis(self, distancia_km):
            return 1

    registro = RegistroEstrategiasFrete()
    registro.registrar(FreteBicicletaEletrica())
    calc = CalculadoraOrcamento(registro_frete=registro)

    orcamento = calc.calcular(
        carga=Carga(5.0, 10.0, "GERAL", "BIKE_CARGO"),
        estado_origem="SP",
        estado_destino="SP",
    )
    assert orcamento.modalidade == "BIKE_CARGO"
    assert orcamento.valor_frete == 32.0
    assert orcamento.total == 50.0  # Piso mínimo preservado
