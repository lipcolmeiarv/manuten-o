"""Entidades, objetos de valor e máquina de estados do domínio SGL."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import math
from typing import Dict, Set

from sgl.domain.excecoes import (
    EntradaInvalidaError,
    TransicaoStatusInvalidaError,
)
from sgl.domain.lgpd import mascarar_cpf, mascarar_email


class StatusPedido(str, Enum):
    """Estados válidos do ciclo de vida de um pedido de entrega."""

    PENDENTE_COLETA = "PENDENTE_COLETA"
    EM_TRANSITO = "EM_TRANSITO"
    ENTREGUE = "ENTREGUE"
    CANCELADO = "CANCELADO"


def _validar_numero_positivo(valor: object, nome_campo: str) -> float:
    """Valida que um campo numérico é finito e estritamente positivo."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise EntradaInvalidaError(f"{nome_campo} deve ser um número válido.")
    numero = float(valor)
    if math.isnan(numero) or math.isinf(numero) or numero <= 0:
        raise EntradaInvalidaError(f"{nome_campo} deve ser maior que zero.")
    return numero


def _validar_numero_nao_negativo(valor: object, nome_campo: str) -> float:
    """Valida que um campo numérico é finito e maior ou igual a zero."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise EntradaInvalidaError(f"{nome_campo} deve ser um número válido.")
    numero = float(valor)
    if math.isnan(numero) or math.isinf(numero) or numero < 0:
        raise EntradaInvalidaError(
            f"{nome_campo} não pode ser negativo."
        )
    return numero


@dataclass(frozen=True)
class Endereco:
    """Objeto de valor para endereço de origem ou destino (sem Data Clump)."""

    rua: str
    cidade: str
    estado: str
    cep: str

    def __post_init__(self) -> None:
        if not self.estado or not isinstance(self.estado, str):
            raise EntradaInvalidaError("Estado do endereço é obrigatório.")
        object.__setattr__(self, "estado", self.estado.strip().upper())

    def formatar(self) -> str:
        """Retorna representação textual compatível com o formato legado."""
        return f"{self.rua}, {self.cidade}-{self.estado} ({self.cep})"


@dataclass(frozen=True)
class Cliente:
    """Objeto de valor representando dados do cliente do pedido."""

    nome: str
    cpf: str
    email: str
    vip: bool = False

    def __post_init__(self) -> None:
        if not self.nome or not isinstance(self.nome, str):
            raise EntradaInvalidaError("Nome do cliente é obrigatório.")

    @property
    def cpf_mascarado(self) -> str:
        """Retorna o CPF mascarado conforme diretriz LGPD."""
        return mascarar_cpf(self.cpf)

    @property
    def email_mascarado(self) -> str:
        """Retorna o e-mail mascarado conforme diretriz LGPD."""
        return mascarar_email(self.email)


@dataclass(frozen=True)
class Carga:
    """Objeto de valor para características físicas e fiscais da carga."""

    peso_kg: float
    distancia_km: float
    tipo_carga: str
    modalidade: str
    valor_declarado: float = 0.0

    def __post_init__(self) -> None:
        peso = _validar_numero_positivo(self.peso_kg, "peso_kg")
        distancia = _validar_numero_positivo(
            self.distancia_km, "distancia_km"
        )
        valor = _validar_numero_nao_negativo(
            self.valor_declarado, "valor_declarado"
        )
        if not self.modalidade or not isinstance(self.modalidade, str):
            raise EntradaInvalidaError("Modalidade é obrigatória.")
        object.__setattr__(self, "peso_kg", peso)
        object.__setattr__(self, "distancia_km", distancia)
        object.__setattr__(self, "valor_declarado", valor)
        object.__setattr__(
            self, "modalidade", self.modalidade.strip().upper()
        )
        tipo_norm = (
            self.tipo_carga.strip().upper()
            if isinstance(self.tipo_carga, str)
            else ""
        )
        object.__setattr__(self, "tipo_carga", tipo_norm)


@dataclass(frozen=True)
class OrcamentoFrete:
    """Resultado consolidado de cálculo de frete, tributos e prazo."""

    modalidade: str
    valor_frete: float
    imposto: float
    seguro: float
    desconto: float
    total: float
    prazo_dias_uteis: int


class MaquinaEstadosPedido:
    """Centraliza as transições de status permitidas (Ticket #101)."""

    _TRANSICOES_PERMITIDAS: Dict[StatusPedido, Set[StatusPedido]] = {
        StatusPedido.PENDENTE_COLETA: {
            StatusPedido.EM_TRANSITO,
            StatusPedido.ENTREGUE,
            StatusPedido.CANCELADO,
        },
        StatusPedido.EM_TRANSITO: {
            StatusPedido.ENTREGUE,
            StatusPedido.CANCELADO,
        },
        StatusPedido.ENTREGUE: set(),
        StatusPedido.CANCELADO: set(),
    }

    @classmethod
    def converter_status(cls, status: object) -> StatusPedido:
        """Converte string ou Enum para StatusPedido validado."""
        if isinstance(status, StatusPedido):
            return status
        if isinstance(status, str):
            normalizado = status.strip().upper()
            try:
                return StatusPedido(normalizado)
            except ValueError as exc:
                raise TransicaoStatusInvalidaError(
                    f"Status '{status}' é desconhecido."
                ) from exc
        raise TransicaoStatusInvalidaError("Status informado é inválido.")

    @classmethod
    def validar_transicao(
        cls, atual: StatusPedido, novo: object
    ) -> StatusPedido:
        """Valida se a transição de estado é permitida pelo domínio."""
        destino = cls.converter_status(novo)
        permitidos = cls._TRANSICOES_PERMITIDAS.get(atual, set())
        if destino not in permitidos:
            raise TransicaoStatusInvalidaError(
                f"Transição inválida de {atual.value} para {destino.value}."
            )
        return destino


@dataclass
class Pedido:
    """Entidade de pedido de entrega com invariantes e ciclo de vida."""

    id_pedido: object
    cliente: Cliente
    origem: Endereco
    destino: Endereco
    carga: Carga
    orcamento: OrcamentoFrete
    status: StatusPedido = StatusPedido.PENDENTE_COLETA
    data_criacao: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    def alterar_status(self, novo_status: object) -> StatusPedido:
        """Aplica uma transição validada de status no pedido."""
        destino = MaquinaEstadosPedido.validar_transicao(
            self.status, novo_status
        )
        self.status = destino
        return self.status

    def contribui_faturamento(self) -> bool:
        """Pedidos cancelados não compõem o total faturado."""
        return self.status != StatusPedido.CANCELADO

    def para_dicionario_mascarado(self) -> Dict[str, object]:
        """Serializa o pedido protegendo dados pessoais (CPF e e-mail)."""
        return {
            "id": self.id_pedido,
            "cliente": self.cliente.nome,
            "cpf": self.cliente.cpf_mascarado,
            "email": self.cliente.email_mascarado,
            "origem": self.origem.formatar(),
            "destino": self.destino.formatar(),
            "peso": self.carga.peso_kg,
            "distancia": self.carga.distancia_km,
            "modalidade": self.carga.modalidade,
            "valor_frete": self.orcamento.valor_frete,
            "imposto": self.orcamento.imposto,
            "seguro": self.orcamento.seguro,
            "desconto": self.orcamento.desconto,
            "total": self.orcamento.total,
            "prazo_dias_uteis": self.orcamento.prazo_dias_uteis,
            "status": self.status.value,
            "data_criacao": self.data_criacao,
        }
