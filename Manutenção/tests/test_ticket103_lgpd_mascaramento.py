"""Testes para o Ticket #103 — Compliance, LGPD e mascaramento."""

import pytest

from sgl.domain.lgpd import mascarar_cpf, mascarar_email
from tests.conftest import criar_solicitacao_padrao


@pytest.mark.parametrize(
    "entrada,esperado",
    [
        ("123.456.789-00", "***.456.789-**"),
        ("12345678900", "***.456.789-**"),
        ("000.111.222-33", "***.111.222-**"),
        ("", "***.***.***-**"),
        ("12345", "***.***.***-**"),
        ("abc.def.ghi-jk", "***.***.***-**"),
        (None, "***.***.***-**"),
        (12345678900, "***.***.***-**"),
    ],
)
def test_mascarar_cpf_formatos_validos_e_invalidos(entrada, esperado):
    assert mascarar_cpf(entrada) == esperado


@pytest.mark.parametrize(
    "entrada,esperado",
    [
        ("usuario.teste@exemplo.test", "u***@exemplo.test"),
        ("a@empresa.com.br", "a***@empresa.com.br"),
        ("", "***@***"),
        ("sem_arroba.com", "***@***"),
        ("@dominio.com", "***@***"),
        ("usuario@semponto", "***@***"),
        ("com espaco@exemplo.com", "***@***"),
        (None, "***@***"),
        (999, "***@***"),
    ],
)
def test_mascarar_email_formatos_validos_e_invalidos(entrada, esperado):
    assert mascarar_email(entrada) == esperado


def test_logs_relatorios_e_exportacao_nao_expoem_cpf_ou_email_completos(
    sistema, logger_memoria
):
    cpf_completo = "987.654.321-10"
    email_completo = "maria.ficticia@exemplo.test"
    sistema.processar_pedido_entrega(
        criar_solicitacao_padrao(
            id_pedido="P-301",
            nome="Maria Fictícia",
            cpf=cpf_completo,
            email=email_completo,
        )
    )
    sistema.atualizar_status_entrega("P-301", "ENTREGUE")

    logs_texto = "\n".join(logger_memoria.registros)
    relatorio = sistema.gerar_relatorio_financeiro_texto()
    export_json = sistema.exportar_dados_json()

    for artefato in (logs_texto, relatorio, export_json):
        assert cpf_completo not in artefato
        assert "98765432110" not in artefato
        assert email_completo not in artefato

    assert "***.654.321-**" in logs_texto
    assert "m***@exemplo.test" in logs_texto
    assert "***.654.321-**" in relatorio
    assert "***.654.321-**" in export_json
    assert "m***@exemplo.test" in export_json
