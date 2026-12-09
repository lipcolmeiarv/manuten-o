"""Testes para o Ticket #102 — Piso operacional mínimo de R$ 50,00."""

import json

from tests.conftest import criar_solicitacao_padrao


def test_vip_abaixo_do_piso_recebe_valor_minimo_de_50(sistema):
    # RODOVIARIO_PADRAO: 1*1.8 + 5*0.95 = 6.55; +7% = 7.0085 -> VIP 5% -> 50
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-201",
            vip=True,
            peso_kg=1.0,
            distancia_km=5.0,
        )
    )
    assert pedido["total"] == 50.00


def test_nao_vip_abaixo_do_piso_recebe_valor_minimo_de_50(sistema):
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-202",
            vip=False,
            peso_kg=1.0,
            distancia_km=5.0,
        )
    )
    assert pedido["total"] == 50.00


def test_valor_reduzido_pelo_desconto_vip_respeita_piso_de_50(sistema):
    # RODOVIARIO: 10*1.8 + 30*0.95 = 18 + 28.5 = 46.50
    # Imposto 7% = 3.255 -> subtotal = 49.755
    # Mesmo com subtotal próximo a 50 e desconto 5% (47.27), piso garante 50.00
    # Teste também com valor logo acima de 50 antes do desconto:
    # 10*1.8 + 32*0.95 = 18 + 30.4 = 48.4; +7% = 51.788
    # Desconto VIP 5% = 2.5894 -> 49.1986 < 50 -> piso 50.00
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-203",
            vip=True,
            peso_kg=10.0,
            distancia_km=32.0,
        )
    )
    assert pedido["total"] == 50.00

    nao_vip = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-204",
            vip=False,
            peso_kg=10.0,
            distancia_km=32.0,
        )
    )
    assert nao_vip["total"] == 51.79


def test_valor_exatamente_igual_e_superior_ao_minimo(sistema):
    # DRONE_URBANO (10kg, 1km): 45 + 1.8 = 46.80; +7% = 50.076 -> 50.08
    # VIP com subtotal 50.076 e 5% desconto -> 47.57 -> piso 50.00
    cot_nao_vip = json.loads(
        sistema.simular_cotacao_rapida(10.0, 1.0, "SP", "SP", "DRONE_URBANO")
    )
    cot_vip = json.loads(
        sistema.simular_cotacao_rapida(
            10.0, 1.0, "SP", "SP", "DRONE_URBANO", cliente_vip=True
        )
    )
    assert cot_nao_vip["valor"] == 50.08
    assert cot_vip["valor"] == 50.00


def test_consistencia_entre_pedido_e_simulacao_de_cotacao(sistema):
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-205",
            vip=True,
            peso_kg=1.0,
            distancia_km=5.0,
            modalidade="RODOVIARIO_PADRAO",
        )
    )
    cotacao = json.loads(
        sistema.simular_cotacao_rapida(
            peso_kg=1.0,
            distancia_km=5.0,
            estado_origem="SP",
            estado_destino="SP",
            modalidade="RODOVIARIO_PADRAO",
            cliente_vip=True,
        )
    )
    assert pedido["total"] == cotacao["valor"] == 50.00


def test_preserva_desconto_vip_15_por_cento_acima_de_1000(sistema):
    # CARGA_PERIGOSA: 100*4.5 + 300*2.5 + 400 = 1600.0
    # Imposto SP->BA (18%) = 288.0; Seguro ELETRONICOS (2000*0.025*1.5) = 75.0
    # Subtotal = 1963.0; Desconto 15% = 294.45 -> Total = 1668.55
    pedido = sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-206",
            vip=True,
            estado_origem="SP",
            estado_destino="BA",
            peso_kg=100.0,
            distancia_km=300.0,
            tipo_carga="ELETRONICOS",
            modalidade="CARGA_PERIGOSA",
            valor_declarado=2000.0,
        )
    )
    assert pedido["valor_frete"] == 1600.0
    assert pedido["imposto"] == 288.0
    assert pedido["seguro"] == 75.0
    assert pedido["desconto"] == 294.45
    assert pedido["total"] == 1668.55
