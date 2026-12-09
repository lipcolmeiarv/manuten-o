"""Regras centralizadas de imposto, seguro, desconto e piso operacional."""

from sgl.domain.estrategias_frete import RegistroEstrategiasFrete
from sgl.domain.modelos import Carga, OrcamentoFrete


TAXA_BASE_SEGURO = 0.025
PISO_MINIMO_OPERACIONAL = 50.0
ESTADOS_SUL_SUDESTE = frozenset({"SP", "RJ", "MG", "PR", "SC", "RS"})


class CalculadoraImposto:
    """Calcula imposto estadual sobre o valor do frete base."""

    @staticmethod
    def calcular(
        valor_frete: float, estado_origem: str, estado_destino: str
    ) -> float:
        origem = estado_origem.strip().upper()
        destino = estado_destino.strip().upper()
        if origem == destino:
            return valor_frete * 0.07
        if destino in ESTADOS_SUL_SUDESTE:
            return valor_frete * 0.12
        return valor_frete * 0.18


class CalculadoraSeguro:
    """Calcula o seguro da carga de acordo com o tipo e valor declarado."""

    _FATORES_POR_TIPO = {
        "ELETRONICOS": 1.5,
        "PERECIVEIS": 1.3,
    }

    @classmethod
    def calcular(cls, valor_declarado: float, tipo_carga: str) -> float:
        base = valor_declarado * TAXA_BASE_SEGURO
        fator = cls._FATORES_POR_TIPO.get(tipo_carga.strip().upper(), 1.0)
        return base * fator


class CalculadoraDesconto:
    """Calcula desconto progressivo para clientes VIP."""

    @staticmethod
    def calcular(subtotal: float, cliente_vip: bool) -> float:
        if not cliente_vip:
            return 0.0
        if subtotal > 1000.0:
            return subtotal * 0.15
        return subtotal * 0.05


class CalculadoraOrcamento:
    """Orquestra o cálculo único de pedidos e cotações (DRY e Ticket #102)."""

    def __init__(
        self, registro_frete: RegistroEstrategiasFrete | None = None
    ) -> None:
        self._registro_frete = registro_frete or RegistroEstrategiasFrete()

    def calcular(
        self,
        carga: Carga,
        estado_origem: str,
        estado_destino: str,
        cliente_vip: bool = False,
    ) -> OrcamentoFrete:
        """Calcula frete, impostos, seguro, desconto e aplica piso mínimo."""
        estrategia = self._registro_frete.obter(carga.modalidade)
        valor_frete = estrategia.calcular_frete_base(
            carga.peso_kg, carga.distancia_km
        )
        imposto = CalculadoraImposto.calcular(
            valor_frete, estado_origem, estado_destino
        )
        seguro = CalculadoraSeguro.calcular(
            carga.valor_declarado, carga.tipo_carga
        )
        subtotal = valor_frete + imposto + seguro
        desconto = CalculadoraDesconto.calcular(subtotal, cliente_vip)
        total_com_desconto = subtotal - desconto
        total_final = max(PISO_MINIMO_OPERACIONAL, total_com_desconto)
        prazo = estrategia.estimar_prazo_dias_uteis(carga.distancia_km)

        return OrcamentoFrete(
            modalidade=estrategia.codigo,
            valor_frete=round(valor_frete, 2),
            imposto=round(imposto, 2),
            seguro=round(seguro, 2),
            desconto=round(desconto, 2),
            total=round(total_final, 2),
            prazo_dias_uteis=prazo,
        )
