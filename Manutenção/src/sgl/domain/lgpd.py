"""Funções reutilizáveis de mascaramento de dados pessoais (Ticket #103)."""

import re


_PADRAO_CPF_PADRAO = "***.***.***-**"
_PADRAO_EMAIL_PADRAO = "***@***"


def mascarar_cpf(cpf: object) -> str:
    """Mascara um CPF no formato '***.456.789-**', tratando entradas inválidas.

    Nunca expõe dígitos completos em casos de formato inesperado ou tipo
    inválido.
    """
    if not isinstance(cpf, str):
        return _PADRAO_CPF_PADRAO

    digitos = re.sub(r"\D", "", cpf)
    if len(digitos) != 11:
        return _PADRAO_CPF_PADRAO

    return f"***.{digitos[3:6]}.{digitos[6:9]}-**"


def mascarar_email(email: object) -> str:
    """Mascara um endereço de e-mail preservando apenas o 1º caractere local.

    Exemplo: 'joao.silva@logitrack.com.br' -> 'j***@logitrack.com.br'.
    Entradas inválidas retornam '***@***' com segurança.
    """
    if not isinstance(email, str):
        return _PADRAO_EMAIL_PADRAO

    texto = email.strip()
    if "@" not in texto or texto.count("@") != 1:
        return _PADRAO_EMAIL_PADRAO

    local, dominio = texto.split("@", 1)
    if not local or not dominio or "." not in dominio or " " in texto:
        return _PADRAO_EMAIL_PADRAO

    return f"{local[0]}***@{dominio}"
