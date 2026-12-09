"""Exceções de domínio do Sistema de Gestão Logística."""


class ErroDominioSGL(Exception):
    """Exceção base para violações de regras de negócio no domínio."""


class EntradaInvalidaError(ErroDominioSGL):
    """Levantada quando parâmetros de entrada violam invariantes básicos."""


class ModalidadeDesconhecidaError(ErroDominioSGL):
    """Levantada quando a modalidade de transporte informada não existe."""


class LimiteModalidadeExcedidoError(ErroDominioSGL):
    """Levantada quando peso ou distância excedem o limite da modalidade."""


class TransicaoStatusInvalidaError(ErroDominioSGL):
    """Levantada ao tentar realizar transição de status não permitida."""


class PedidoNaoEncontradoError(ErroDominioSGL):
    """Levantada quando um pedido solicitado não existe no repositório."""


class PedidoDuplicadoError(ErroDominioSGL):
    """Levantada ao tentar registrar pedido com identificador já existente."""
