# Etapa 2 — Engenharia Reversa e Compreensão de Programas (AS-IS)

Esta etapa foi executada integralmente sobre a cópia preservada do código original em [sgl_legado.py](../legacy/sgl_legado.py), **antes de qualquer refatoração**.

---

## 1. Análise Estática Inicial (`sgl_legado.py`)

### 1.1. Estrutura encontrada
- **Variáveis globais compartilhadas (linhas 5–7):**
  - `DB_ENTREGAS = []`: armazenamento volátil em memória para dicionários de pedidos.
  - `LOGS_SISTEMA = []`: lista global de logs em texto puro.
  - `TAXA_BASE_SEGURO = 0.025`: constante global utilizada no cálculo de seguro.
- **Classe única (`SistemaGestaoLogistica`, linhas 10–185):**
  - `__init__` (linhas 14–16): inicializa `self.total_faturado = 0.0` e `self.erros = 0`.
  - `processar_pedido_entrega` (linhas 19–126): método monolítico de 108 linhas com 18 parâmetros que valida peso/distância, calcula frete por modalidade, calcula imposto, calcula seguro, calcula desconto VIP, formata e grava pedido em `DB_ENTREGAS`, soma `self.total_faturado`, grava log com CPF/e-mail e executa `print` simulando envio de e-mail.
  - `simular_cotacao_rapida` (linhas 129–160): duplica o cálculo de frete por modalidade e o cálculo de imposto estadual; retorna `-1` em caso de entrada/modalidade inválida ou `round(base + imp, 2)`. Não considera seguro, desconto VIP, piso mínimo nem prazo de entrega.
  - `atualizar_status_entrega` (linhas 162–171): percorre `DB_ENTREGAS` e sobrescreve `item["status"] = novo_status` sem validar máquina de estados e sem atualizar `self.total_faturado` ao cancelar.
  - `gerar_relatorio_financeiro_texto` (linhas 173–181): formata relatório com CPF completo do cliente e exibe `self.total_faturado`.
  - `exportar_dados_json` (linhas 183–184): serializa `DB_ENTREGAS` em JSON expondo `cpf` e `email` completos.
- **Função global órfã (`calcular_rota_antiga_v1`, linhas 188–192):** código morto sem nenhuma chamada no módulo.

### 1.2. Problemas identificados
- **Responsabilidades e Acoplamento:** `SistemaGestaoLogistica` concentra domínio, formatação, persistência global (`DB_ENTREGAS`), logging global (`LOGS_SISTEMA`) e saída em console (`print`).
- **Segurança e LGPD:** CPF e e-mail completos aparecem em `LOGS_SISTEMA` (linhas 43, 65, 122, 168), em `print` (linha 125), em `gerar_relatorio_financeiro_texto` (linha 177) e em `exportar_dados_json` (linhas 101–102 e 184).
- **Persistência:** ausência de banco durável; qualquer reinício zera `DB_ENTREGAS`, `LOGS_SISTEMA` e `self.total_faturado`.
- **Integridade financeira e de estados:** `atualizar_status_entrega` permite `ENTREGUE -> CANCELADO` e não abate pedidos cancelados de `self.total_faturado`.
- **Code Smells catalogados:**
  1. *God Class:* `SistemaGestaoLogistica` (linhas 10–185).
  2. *Long Method / Long Parameter List:* `processar_pedido_entrega` (108 linhas, 18 parâmetros).
  3. *Data Clumps:* blocos repetidos de endereço origem/destino (`rua`, `cidade`, `estado`, `cep`) e dados do cliente (`nome`, `cpf`, `email`, `vip`).
  4. *Duplicated Code:* regras de frete e imposto repetidas entre `processar_pedido_entrega` (linhas 48–77) e `simular_cotacao_rapida` (linhas 133–158).
  5. *Dead Code:* função `calcular_rota_antiga_v1` (linhas 188–192) e atributo `self.erros` (incrementado na linha 41, mas nunca consultado).
  6. *Switch/If-Else gigante (violação de OCP):* cadeia `if/elif/else` para modalidades nas linhas 49–67 e 134–149.

### 1.3. Métricas Estáticas Originais (Evidências Coletadas)
As saídas integrais das ferramentas executadas sobre `legacy/sgl_legado.py` estão salvas em:
- [radon_cc_antes.txt](../evidencias/radon_cc_antes.txt)
- [radon_mi_antes.txt](../evidencias/radon_mi_antes.txt)
- [radon_raw_antes.txt](../evidencias/radon_raw_antes.txt)
- [radon_hal_antes.txt](../evidencias/radon_hal_antes.txt)
- [flake8_antes.txt](../evidencias/flake8_antes.txt)

Resumo exato obtido:
- **Radon Cyclomatic Complexity (8 blocos analisados):**
  - `SistemaGestaoLogistica.processar_pedido_entrega`: **C (16)**
  - `SistemaGestaoLogistica.simular_cotacao_rapida`: **C (12)**
  - `SistemaGestaoLogistica` (classe): **B (7)**
  - `SistemaGestaoLogistica.atualizar_status_entrega`: **A (3)**
  - `calcular_rota_antiga_v1`: **A (2)**
  - `SistemaGestaoLogistica.gerar_relatorio_financeiro_texto`: **A (2)**
  - `SistemaGestaoLogistica.__init__`: **A (1)**
  - `SistemaGestaoLogistica.exportar_dados_json`: **A (1)**
  - **Média de complexidade:** **B (5.5)**
- **Radon Maintainability Index:** **A (43.36)**
- **Radon Raw Metrics:** `LOC: 192` | `LLOC: 113` | `SLOC: 157` | `Comments: 10` | `Multi: 2` | `Blank: 23`
- **Radon Halstead:** Volume `1759.41`, Dificuldade `6.57`, Esforço `11566.22`, Bugs estimados `0.59`
- **Flake8:** **14 apontamentos** (`2 C901 too complex` — `processar_pedido_entrega` [15] e `simular_cotacao_rapida` [11], `11 E501 line too long > 79 chars`, `1 W292 no newline at end of file`).
- **Cobertura de testes inicial:** `0%` (nenhum teste automatizado existente no legado).

---

## 2. Diagramas da Arquitetura Atual — AS-IS

### 2.1. Diagrama de Componentes e Arquitetura (AS-IS)

```mermaid
flowchart TB
    Chamador[Operador / Chamador Python] --> SGL[SistemaGestaoLogistica - God Class]
    SGL -->|Leitura e escrita direta| DB[(DB_ENTREGAS - Lista Global em Memória)]
    SGL -->|Append de CPF e Email em texto puro| LOGS[(LOGS_SISTEMA - Lista Global em Memória)]
    SGL -->|Lê taxa fixa| TAXA[TAXA_BASE_SEGURO = 0.025]
    SGL -->|print em texto puro| STDOUT[Console / E-mail Simulado]
    MORTO[calcular_rota_antiga_v1 - Dead Code] -.->|Sem referência| SGL
```

### 2.2. Diagrama de Sequência de `processar_pedido_entrega` (AS-IS)

```mermaid
sequenceDiagram
    actor C as Chamador
    participant SGL as SistemaGestaoLogistica
    participant LOG as LOGS_SISTEMA (Global)
    participant DB as DB_ENTREGAS (Global)
    participant OUT as stdout (print)

    C->>SGL: processar_pedido_entrega(18 parâmetros)
    alt peso_kg <= 0 ou distancia_km <= 0
        SGL->>SGL: self.erros += 1
        SGL->>LOG: append("[ERRO] ... CPF completo ...")
        SGL-->>C: {"status": "erro", "mensagem": "Peso ou distância inválidos"}
    else entradas numéricas válidas
        SGL->>SGL: if/elif modalidade -> valor_frete
        alt modalidade desconhecida
            SGL->>LOG: append("[ERRO] Modalidade ... CPF completo")
            SGL-->>C: {"status": "erro", "mensagem": "Modalidade inválida"}
        else modalidade válida
            SGL->>SGL: calcula imposto (7% / 12% / 18%)
            SGL->>SGL: calcula seguro (0.025 * fator)
            SGL->>SGL: subtotal = frete + imposto + seguro
            SGL->>SGL: aplica desconto VIP (sem piso de R$ 50,00)
            SGL->>DB: append(registro com CPF e email)
            SGL->>SGL: self.total_faturado += total_final
            SGL->>LOG: append("[INFO] ... CPF e Email completos ...")
            SGL->>OUT: print("Enviando e-mail para email_cliente...")
            SGL-->>C: retorna registro
        end
    end
```

### 2.3. Diagrama de Classes Atual (AS-IS)

```mermaid
classDiagram
    class ModuloLegado {
        +list DB_ENTREGAS
        +list LOGS_SISTEMA
        +float TAXA_BASE_SEGURO = 0.025
        +calcular_rota_antiga_v1(x, y, z)
    }

    class SistemaGestaoLogistica {
        +float total_faturado
        +int erros
        +processar_pedido_entrega(18 args) dict
        +simular_cotacao_rapida(peso_kg, distancia_km, estado_origem, estado_destino, modalidade) float
        +atualizar_status_entrega(id_pedido, novo_status) bool
        +gerar_relatorio_financeiro_texto() str
        +exportar_dados_json() str
    }

    ModuloLegado ..> SistemaGestaoLogistica : contém e compartilha globais
```

---

## 3. Extração das Regras de Negócio e Tabela de Decisão

### 3.1. Regras identificadas no código original
1. **Validação inicial:** `peso_kg <= 0` ou `distancia_km <= 0` resulta em rejeição.
2. **Frete base por modalidade:**
   - `RODOVIARIO_PADRAO`: `(peso_kg * 1.8) + (distancia_km * 0.95)`, com adicional de `+ 120.00` se `peso_kg > 500`.
   - `EXPRESSO_AEREO`: `(peso_kg * 5.4) + (distancia_km * 2.10) + 85.00`, com adicional de `+ 300.00` se `peso_kg > 100`.
   - `REFRIGERADO`: `(peso_kg * 3.2) + (distancia_km * 1.65)`, com adicional de `+ 210.00` se `distancia_km > 300`.
   - `CARGA_PERIGOSA`: `(peso_kg * 4.5) + (distancia_km * 2.50) + 400.00`.
3. **Imposto estadual (aplicado sobre `valor_frete`):**
   - Origem igual ao destino (`estado_origem == estado_destino`): `7%`.
   - Interestadual com destino em `{"SP", "RJ", "MG", "PR", "SC", "RS"}`: `12%`.
   - Demais destinos interestaduais: `18%`.
4. **Seguro da carga (sobre `valor_declarado`, base `2,5%`):**
   - `ELETRONICOS`: fator `1.5` (taxa efetiva `3,75%`).
   - `PERECIVEIS`: fator `1.3` (taxa efetiva `3,25%`).
   - Demais tipos de carga: fator `1.0` (taxa efetiva `2,5%`).
5. **Desconto VIP (sobre `subtotal = valor_frete + imposto + seguro`):**
   - `cliente_vip == True` e `subtotal > 1000`: `15%`.
   - `cliente_vip == True` e `subtotal <= 1000`: `5%`.
   - Não VIP: `0%`.
   - *Defeito legado (Ticket #102):* ausência de piso operacional de `R$ 50,00`.
6. **Status inicial e atualização:**
   - Pedido criado com status `PENDENTE_COLETA` e somado imediatamente a `total_faturado`.
   - *Defeito legado (Ticket #101):* qualquer transição (incluindo `ENTREGUE -> CANCELADO`) era aceita sem estorno de `total_faturado`.
7. **Lacuna identificada (Ticket #106):** não há nenhuma regra de **prazo estimado de entrega (dias úteis)** no arquivo `sgl_legado.py`.

### 3.2. Tabela de Decisão Consolidada

| Categoria | Condição | Ação / Fórmula Aplicada | Observação |
| :--- | :--- | :--- | :--- |
| **Entrada** | `peso_kg <= 0` OU `distancia_km <= 0` | Rejeita operação (erro) | Preservado |
| **Frete** | `RODOVIARIO_PADRAO` e `peso_kg <= 500` | `(peso * 1.8) + (dist * 0.95)` | Preservado |
| **Frete** | `RODOVIARIO_PADRAO` e `peso_kg > 500` | `(peso * 1.8) + (dist * 0.95) + 120.0` | Preservado |
| **Frete** | `EXPRESSO_AEREO` e `peso_kg <= 100` | `(peso * 5.4) + (dist * 2.10) + 85.0` | Preservado |
| **Frete** | `EXPRESSO_AEREO` e `peso_kg > 100` | `(peso * 5.4) + (dist * 2.10) + 385.0` | Preservado |
| **Frete** | `REFRIGERADO` e `distancia_km <= 300` | `(peso * 3.2) + (dist * 1.65)` | Preservado |
| **Frete** | `REFRIGERADO` e `distancia_km > 300` | `(peso * 3.2) + (dist * 1.65) + 210.0` | Preservado |
| **Frete** | `CARGA_PERIGOSA` | `(peso * 4.5) + (dist * 2.50) + 400.0` | Preservado |
| **Frete** | `DRONE_URBANO` (`peso <= 15` e `dist <= 30`) | `45.0 + (1.80 * dist)` | Ticket #105 |
| **Frete** | `DRONE_URBANO` (`peso > 15` ou `dist > 30`) | Rejeita por limite excedido | Ticket #105 |
| **Frete** | Modalidade não cadastrada | Rejeita operação (erro) | Preservado |
| **Imposto** | `estado_origem == estado_destino` | `valor_frete * 0.07` | Preservado |
| **Imposto** | Interestadual e destino em `{SP,RJ,MG,PR,SC,RS}` | `valor_frete * 0.12` | Preservado |
| **Imposto** | Interestadual para demais UFs | `valor_frete * 0.18` | Preservado |
| **Seguro** | `tipo_carga == "ELETRONICOS"` | `valor_declarado * 0.025 * 1.5` | Preservado |
| **Seguro** | `tipo_carga == "PERECIVEIS"` | `valor_declarado * 0.025 * 1.3` | Preservado |
| **Seguro** | Outros tipos de carga | `valor_declarado * 0.025` | Preservado |
| **Desconto** | `cliente_vip == True` e `subtotal > 1000` | `subtotal * 0.15` | Preservado |
| **Desconto** | `cliente_vip == True` e `subtotal <= 1000` | `subtotal * 0.05` | Preservado |
| **Desconto** | `cliente_vip == False` | `0.0` | Preservado |
| **Piso** | `(subtotal - desconto) < 50.0` | `total = 50.00` | Ticket #102 |
| **Piso** | `(subtotal - desconto) >= 50.0` | `total = round(subtotal - desconto, 2)` | Ticket #102 |
