# Etapa 3 — Refatoração, Arquitetura TO-BE e Evolução Prática

Este documento detalha a decomposição arquitetural do SGL, o tratamento dos Code Smells e a implementação dos Tickets **#101 a #108**.

---

## 1. Arquitetura TO-BE em Camadas

O sistema foi separado em três camadas com fluxo de dependências unidirecional voltado para o domínio (Inversão de Dependências — **DIP**):

```mermaid
flowchart TB
    subgraph Aplicacao [Camada de Aplicação - src/sgl/application]
        FAC[SistemaGestaoLogistica - Fachada]
        SP[ServicoPedidos]
        SC[ServicoCotacao]
        SR[ServicoRelatorios]
        FAC --> SP
        FAC --> SC
        FAC --> SR
    end

    subgraph Dominio [Camada de Domínio - src/sgl/domain]
        MOD[Pedido, Cliente, Endereco, Carga, StatusPedido]
        ME[MaquinaEstadosPedido]
        CALC[CalculadoraOrcamento, Imposto, Seguro, Desconto]
        EST[EstrategiaFrete + RegistroEstrategiasFrete + FreteDroneUrbano]
        LGPD[mascarar_cpf / mascarar_email]
        PORTS[PedidoRepository, LoggerPort, NotificadorPort]
        CALC --> EST
        MOD --> ME
        MOD --> LGPD
    end

    subgraph Infraestrutura [Camada de Infraestrutura - src/sgl/infrastructure]
        SQL[SqlitePedidoRepository]
        LOG[LoggerMemoria]
        NOT[NotificadorConsole]
    end

    SP --> MOD
    SP --> CALC
    SP --> PORTS
    SC --> CALC
    SR --> PORTS
    SQL -.->|implementa| PORTS
    LOG -.->|implementa| PORTS
    NOT -.->|implementa| PORTS
```

- **Regra de isolamento:** o domínio (`src/sgl/domain/`) não importa `sqlite3`, `os` ou qualquer detalhe de infraestrutura — validado automaticamente pelo teste `test_camada_dominio_nao_depende_de_sqlite`.

---

## 2. Mapeamento e Tratamento de Code Smells (Tickets #104 e #108)

| Code Smell | Localização Original (`sgl_legado.py`) | Solução Aplicada | Benefício Obtido |
| :--- | :--- | :--- | :--- |
| **God Class** | `SistemaGestaoLogistica` (linhas 10–185) | Decomposição em `Pedido`, `CalculadoraOrcamento`, `MaquinaEstadosPedido`, `ServicoPedidos`, `ServicoCotacao`, `ServicoRelatorios`, `SqlitePedidoRepository` e `LoggerMemoria`. A classe `SistemaGestaoLogistica` foi mantida apenas como fachada enxuta de composição. | Alta coesão (SRP), baixo acoplamento e testabilidade isolada. |
| **Long Method** | `processar_pedido_entrega` (linhas 19–126, 108 linhas, CC=16) | Separação em etapas especializadas: validação nos Value Objects, cálculo em `CalculadoraOrcamento`, persistência em `PedidoRepository`, log e notificação via portas. | Complexidade do processamento reduzida para CC=1 no serviço orquestrador. |
| **Data Clumps** | Parâmetros repetidos de endereço origem/destino, cliente e carga (linhas 19–39) | Extração dos Value Objects imutáveis `Endereco`, `Cliente`, `Carga` e do DTO `SolicitacaoPedido` em `modelos.py` e `servicos.py`. | Assinaturas limpas, validação única na construção e reutilização semântica. |
| **Duplicated Code** | Cálculo de frete e imposto duplicado entre `processar_pedido_entrega` (48–77) e `simular_cotacao_rapida` (133–158) | Centralização em `CalculadoraOrcamento` + `RegistroEstrategiasFrete` + `CalculadoraImposto`, consumidos tanto por `ServicoPedidos` quanto por `ServicoCotacao`. | Fonte única de verdade (DRY) garantindo consistência absoluta entre pedido e cotação. |
| **Dead Code** | Função `calcular_rota_antiga_v1` (linhas 188–192) e atributo `self.erros` não lido (linhas 16, 41) | Remoção definitiva de `calcular_rota_antiga_v1` e eliminação do contador órfão `self.erros` (substituído por exceções de domínio explícitas e logging estruturado). | Redução de ruído cognitivo e eliminação de manutenção em código inativo. |
| **Switch/If-Else gigante** | Cadeias `if/elif/else` de modalidades (linhas 49–67 e 134–149) | Padrão **Strategy** (`EstrategiaFrete`) com `RegistroEstrategiasFrete` (`dict[str, EstrategiaFrete]`). | Aderência ao **OCP**: novas modalidades entram sem alterar código existente. |

---

## 3. Detalhamento Técnico dos Tickets

### 3.1. Ticket #101 — Máquina de Estados e Consistência Financeira
- Implementado em `StatusPedido` e `MaquinaEstadosPedido` ([modelos.py](../src/sgl/domain/modelos.py)).
- Transições permitidas:
  - `PENDENTE_COLETA` → `EM_TRANSITO`, `ENTREGUE` ou `CANCELADO`.
  - `EM_TRANSITO` → `ENTREGUE` ou `CANCELADO`.
  - `ENTREGUE` → `{}` (estado terminal; `ENTREGUE -> CANCELADO` levanta `TransicaoStatusInvalidaError`).
  - `CANCELADO` → `{}` (estado terminal).
- **Consistência financeira:** antes de gravar no banco, `ServicoPedidos.atualizar_status` valida a transição no domínio. Se inválida, nenhuma alteração é persistida e tanto o status quanto `total_faturado` permanecem intactos. Quando ocorre um cancelamento válido (`PENDENTE_COLETA -> CANCELADO` ou `EM_TRANSITO -> CANCELADO`), `calcular_total_faturado()` no repositório SQLite soma exclusivamente pedidos com `status != 'CANCELADO'`, garantindo abatimento automático e consistente inclusive após reinicializações.

### 3.2. Ticket #102 — Piso Operacional Mínimo de R$ 50,00
- Implementado em `CalculadoraOrcamento.calcular` ([calculadores.py](../src/sgl/domain/calculadores.py)) com `PISO_MINIMO_OPERACIONAL = 50.0`.
- O piso é aplicado **após** o cálculo de frete base, imposto estadual, seguro e desconto VIP: `total_final = max(50.0, subtotal - desconto)`.
- Por usar o mesmo `CalculadoraOrcamento`, tanto `processar_pedido_entrega` quanto `simular_cotacao_rapida` aplicam exatamente o mesmo piso e as mesmas regras tributárias/promocionais.

### 3.3. Ticket #103 — Compliance, LGPD e Mascaramento
- Funções reutilizáveis em [lgpd.py](../src/sgl/domain/lgpd.py):
  - `mascarar_cpf(cpf)`: extrai os 11 dígitos e retorna `***.456.789-**`; entradas nulas, não textuais ou com quantidade de dígitos diferente de 11 retornam `***.***.***-**` com segurança.
  - `mascarar_email(email)`: preserva apenas o 1º caractere do usuário local (`u***@dominio.com`); entradas malformadas ou vazias retornam `***@***` sem expor o valor original.
- Aplicado em todos os logs (`LoggerMemoria`), notificações (`NotificadorConsole`), relatório financeiro textual (`gerar_relatorio_financeiro_texto`) e exportação JSON (`exportar_dados_json`).
- **Relação com a LGPD (Lei nº 13.709/2018):** o mascaramento apoia os princípios da **necessidade/minimização** (limitação da exposição ao estritamente necessário em logs e relatórios operacionais) e da **segurança/prevenção** (redução de risco em caso de acesso indevido a arquivos de log ou relatórios impressos, alinhado à adoção de medidas técnicas de proteção). **Importante:** o mascaramento isoladamente **não** garante conformidade integral com a LGPD, a qual exige um conjunto amplo de medidas organizacionais e técnicas (mapeamento de bases legais, controle de acesso/autenticação, criptografia em repouso e trânsito, política de retenção e descarte, atendimento a direitos dos titulares e governança).

### 3.4. Ticket #104 — Princípios SOLID e Padrões Aplicados
- **SRP:** cada classe possui uma única razão para mudar (cálculo tributário, cálculo de seguro, estratégia por modal, persistência, logging, relatórios).
- **OCP:** `RegistroEstrategiasFrete` permite registrar novas modalidades sem modificar `CalculadoraOrcamento`.
- **DIP e Injeção de Dependências:** `ServicoPedidos` e `ServicoRelatorios` dependem apenas das abstrações `PedidoRepository`, `LoggerPort` e `NotificadorPort`, recebidas no construtor.
- **Uso criterioso de padrões:** foram adotados **Strategy** (múltiplos algoritmos de frete/prazo) e **Repository** (abstração da persistência em SQLite), evitando padrões complexos desnecessários (como Event Sourcing, CQRS ou Abstract Factories multicamadas).

### 3.5. Ticket #105 — Nova Modalidade `DRONE_URBANO`
- Implementada em `FreteDroneUrbano` ([estrategias_frete.py](../src/sgl/domain/estrategias_frete.py)):
  - Peso máximo: `15.0 kg` (limites exatos aceitos; > 15 kg levanta `LimiteModalidadeExcedidoError`).
  - Distância máxima: `30.0 km` (limites exatos aceitos; > 30 km levanta `LimiteModalidadeExcedidoError`).
  - Fórmula: `45.00 + (1.80 * distancia_km)`.
  - Preserva imposto estadual, seguro por tipo de carga, desconto VIP e piso mínimo operacional de R$ 50,00, integrando-se automaticamente a pedidos e cotações.

### 3.6. Ticket #106 — Contrato de Integração JSON (`simular_cotacao_rapida`)

#### Análise da lacuna do código legado
No arquivo `sgl_legado.py`, o método `simular_cotacao_rapida` retornava apenas um `float` (`round(base + imp, 2)`) ou `-1` em caso de erro, e **não possuía nenhuma regra de prazo de entrega**.

#### Premissas explícitas adotadas para `prazo_dias_uteis`
Para preencher essa lacuna de forma determinística e coerente com a natureza operacional de cada modal, adotaram-se as seguintes premissas:
- `DRONE_URBANO`: **1 dia útil** (operação urbana de curto alcance até 30 km).
- `EXPRESSO_AEREO`: **1 dia útil** para `distancia_km <= 500`; **2 dias úteis** acima de `500 km`.
- `REFRIGERADO`: **2 dias úteis** para `distancia_km <= 400`; **3 dias úteis** acima de `400 km`.
- `RODOVIARIO_PADRAO`: **3 dias úteis** (`<= 300 km`), **5 dias úteis** (`300 < km <= 1000`), **7 dias úteis** (`> 1000 km`).
- `CARGA_PERIGOSA`: **4 dias úteis** (`<= 300 km`), **6 dias úteis** (`300 < km <= 1000`), **8 dias úteis** (`> 1000 km`), devido a protocolos extras de segurança.

*Nota sobre o campo `valor`:* conforme o comportamento original de `simular_cotacao_rapida` no legado, o valor monetário retornado inclui o imposto estadual sobre o frete base (e respeita o piso de R$ 50,00 do Ticket #102). Assim, para `DRONE_URBANO` a `10 km` dentro do mesmo estado (`SP -> SP`), o frete base é `R$ 63,00` e com imposto de `7%` o valor final retornado é `67.41`.

#### Especificação do contrato JSON
- **Retorno de sucesso (campos obrigatórios):**
  - `modalidade` (`string`): código da modalidade em maiúsculas.
  - `valor` (`number / float`): valor total da cotação em reais, arredondado em 2 casas decimais (`>= 50.0`).
  - `prazo_dias_uteis` (`integer`): prazo estimado em dias úteis (`>= 1`).
- **Retorno de erro (campos obrigatórios):**
  - `erro` (`string`): descrição legível do motivo de rejeição (sem expor dados pessoais).
  - `codigo` (`string`): identificador da classe de erro de domínio (`EntradaInvalidaError`, `ModalidadeDesconhecidaError`, `LimiteModalidadeExcedidoError`).

#### Exemplos de utilização e respostas
```python
from sgl.application.fachada import SistemaGestaoLogistica
from sgl.infrastructure.sqlite_repositorio import SqlitePedidoRepository

sgl = SistemaGestaoLogistica(repositorio=SqlitePedidoRepository(":memory:"))
resposta_ok = sgl.simular_cotacao_rapida(5.0, 10.0, "SP", "SP", "DRONE_URBANO")
resposta_erro = sgl.simular_cotacao_rapida(20.0, 10.0, "SP", "SP", "DRONE_URBANO")
```
- **Resposta válida:**
```json
{
  "modalidade": "DRONE_URBANO",
  "valor": 67.41,
  "prazo_dias_uteis": 1
}
```
- **Resposta de erro:**
```json
{
  "erro": "DRONE_URBANO suporta no máximo 15 kg.",
  "codigo": "LimiteModalidadeExcedidoError"
}
```

### 3.7. Ticket #107 — Persistência Durável em SQLite
- Implementada em `SqlitePedidoRepository` ([sqlite_repositorio.py](../src/sgl/infrastructure/sqlite_repositorio.py)) usando `sqlite3` nativo.
- **Compatibilidade Linux/Contêineres:** caminho configurável via parâmetro `db_path` ou variável de ambiente `SGL_DB_PATH` utilizando `pathlib.Path` (independente de sistema operacional) e criação automática do diretório e da tabela `pedidos`.
- **Segurança e integridade:** todas as consultas SQL utilizam placeholders parametrizados (`?`) e gerenciador de contexto transacional (`commit()` / `rollback()`).
