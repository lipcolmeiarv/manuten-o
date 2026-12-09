"""Estratégias extensíveis de frete e prazo por modalidade (OCP / Strategy)."""

from abc import ABC, abstractmethod
from typing import Dict

from sgl.domain.excecoes import (
    LimiteModalidadeExcedidoError,
    ModalidadeDesconhecidaError,
)


class EstrategiaFrete(ABC):
    """Contrato base para cálculo de frete base e prazo por modalidade."""

    codigo: str

    @abstractmethod
    def calcular_frete_base(
        self, peso_kg: float, distancia_km: float
    ) -> float:
        """Calcula o valor do frete base antes de impostos e descontos."""

    @abstractmethod
    def estimar_prazo_dias_uteis(self, distancia_km: float) -> int:
        """Estima o prazo de entrega em dias úteis conforme premissas."""


class FreteRodoviarioPadrao(EstrategiaFrete):
    """Modalidade RODOVIARIO_PADRAO (regra preservada do código legado)."""

    codigo = "RODOVIARIO_PADRAO"

    def calcular_frete_base(
        self, peso_kg: float, distancia_km: float
    ) -> float:
        valor = (peso_kg * 1.8) + (distancia_km * 0.95)
        if peso_kg > 500:
            valor += 120.0
        return valor

    def estimar_prazo_dias_uteis(self, distancia_km: float) -> int:
        if distancia_km <= 300:
            return 3
        if distancia_km <= 1000:
            return 5
        return 7


class FreteExpressoAereo(EstrategiaFrete):
    """Modalidade EXPRESSO_AEREO (regra preservada do código legado)."""

    codigo = "EXPRESSO_AEREO"

    def calcular_frete_base(
        self, peso_kg: float, distancia_km: float
    ) -> float:
        valor = (peso_kg * 5.4) + (distancia_km * 2.10) + 85.0
        if peso_kg > 100:
            valor += 300.0
        return valor

    def estimar_prazo_dias_uteis(self, distancia_km: float) -> int:
        return 1 if distancia_km <= 500 else 2


class FreteRefrigerado(EstrategiaFrete):
    """Modalidade REFRIGERADO (regra preservada do código legado)."""

    codigo = "REFRIGERADO"

    def calcular_frete_base(
        self, peso_kg: float, distancia_km: float
    ) -> float:
        valor = (peso_kg * 3.2) + (distancia_km * 1.65)
        if distancia_km > 300:
            valor += 210.0
        return valor

    def estimar_prazo_dias_uteis(self, distancia_km: float) -> int:
        return 2 if distancia_km <= 400 else 3


class FreteCargaPerigosa(EstrategiaFrete):
    """Modalidade CARGA_PERIGOSA (regra preservada do código legado)."""

    codigo = "CARGA_PERIGOSA"

    def calcular_frete_base(
        self, peso_kg: float, distancia_km: float
    ) -> float:
        return (peso_kg * 4.5) + (distancia_km * 2.50) + 400.0

    def estimar_prazo_dias_uteis(self, distancia_km: float) -> int:
        if distancia_km <= 300:
            return 4
        if distancia_km <= 1000:
            return 6
        return 8


class FreteDroneUrbano(EstrategiaFrete):
    """Modalidade DRONE_URBANO (Ticket #105): até 15 kg e até 30 km."""

    codigo = "DRONE_URBANO"
    PESO_MAXIMO_KG = 15.0
    DISTANCIA_MAXIMA_KM = 30.0
    TARIFA_FIXA = 45.0
    TARIFA_POR_KM = 1.80

    def calcular_frete_base(
        self, peso_kg: float, distancia_km: float
    ) -> float:
        if peso_kg > self.PESO_MAXIMO_KG:
            raise LimiteModalidadeExcedidoError(
                f"DRONE_URBANO suporta no máximo {self.PESO_MAXIMO_KG:.0f} kg."
            )
        if distancia_km > self.DISTANCIA_MAXIMA_KM:
            raise LimiteModalidadeExcedidoError(
                "DRONE_URBANO suporta no máximo "
                f"{self.DISTANCIA_MAXIMA_KM:.0f} km."
            )
        return self.TARIFA_FIXA + (self.TARIFA_POR_KM * distancia_km)

    def estimar_prazo_dias_uteis(self, distancia_km: float) -> int:
        return 1


class RegistroEstrategiasFrete:
    """Registro extensível de estratégias de transporte (Open/Closed)."""

    def __init__(
        self, estrategias: Dict[str, EstrategiaFrete] | None = None
    ) -> None:
        if estrategias is not None:
            self._estrategias = dict(estrategias)
        else:
            padrao = [
                FreteRodoviarioPadrao(),
                FreteExpressoAereo(),
                FreteRefrigerado(),
                FreteCargaPerigosa(),
                FreteDroneUrbano(),
            ]
            self._estrategias = {item.codigo: item for item in padrao}

    def registrar(self, estrategia: EstrategiaFrete) -> None:
        """Permite adicionar novas modalidades sem alterar código existente."""
        self._estrategias[estrategia.codigo.upper()] = estrategia

    def obter(self, modalidade: str) -> EstrategiaFrete:
        """Obtém a estratégia correspondente ou levanta erro de domínio."""
        chave = modalidade.strip().upper()
        if chave not in self._estrategias:
            raise ModalidadeDesconhecidaError(
                f"Modalidade '{modalidade}' inválida."
            )
        return self._estrategias[chave]
