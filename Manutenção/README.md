# SGL — Sistema de Gestão Logística (LogiTrack Brasil)

Projeto de Manutenção e Evolução de Software contendo a preservação integral do código legado, engenharia reversa, refatoração em camadas (SOLID/DRY), persistência em SQLite, conformidade com LGPD, suíte de testes automatizados e documentação técnica completa.

## Estrutura do Projeto

- [legacy/sgl_legado.py](legacy/sgl_legado.py) — Cópia integral e inalterada do sistema legado original.
- [.flake8](.flake8) — Configuração do linter Flake8 (`max-line-length = 79`, `max-complexity = 10`).
- `src/sgl/` — Sistema refatorado em arquitetura em camadas:
  - `domain/` — Entidades, Value Objects, máquina de estados, estratégias de frete (`DRONE_URBANO` inclusive), mascaramento LGPD, calculadores e portas (`PedidoRepository`, `LoggerPort`, `NotificadorPort`).
  - `application/` — Casos de uso (`ServicoPedidos`, `ServicoCotacao`, `ServicoRelatorios`) e fachada (`SistemaGestaoLogistica`).
  - `infrastructure/` — Persistência SQLite (`SqlitePedidoRepository`), logger seguro e notificador.
- `tests/` — Suíte `pytest` cobrindo todos os tickets (#101 a #108).
- `evidencias/` — Saídas reais de Radon, Flake8 e `pytest --cov` (Antes vs. Depois).
- `docs/`:
  - [Etapa 1 — Governança, Suporte e Processo](docs/01_governanca_e_processo.md)
  - [Etapa 2 — Engenharia Reversa (AS-IS)](docs/02_engenharia_reversa_as_is.md)
  - [Etapa 3 — Refatoração e Evolução](docs/03_refatoracao_e_evolucao.md)
  - [Etapa 4 — Comparativo Final e Estratégia de Migração](docs/04_comparativo_e_migracao.md)
  - [Documentação Consolidada em PDF (Etapas 1 a 4)](docs/Documentacao_SGL_LogiTrack_Etapas_1_a_4.pdf)

## Como Executar

```bash
# Instalar dependências de desenvolvimento (em ambiente virtual)
pip install -r requirements-dev.txt

# Executar testes e cobertura
pytest --cov=sgl --cov-report=term-missing

# Executar linter (Flake8)
flake8 src tests

# Executar métricas de complexidade e manutenibilidade (Radon)
radon cc src -a -s
radon mi src -s
```

## Autores

- Luiz Felipe Barboza
- João Vitor Medeiros
