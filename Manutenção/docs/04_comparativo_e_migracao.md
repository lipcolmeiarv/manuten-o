# Etapa 4 — Comparativo Final ("Depois") e Estratégia de Migração

---

## 1. Quadro Comparativo (Antes vs. Depois)

Todos os números abaixo foram obtidos diretamente a partir das execuções reais das ferramentas e salvos em [evidencias/](../evidencias).

| Dimensão / Métrica | Antes (`legacy/sgl_legado.py`) | Depois (`src/sgl/`) | Evolução Observada |
| :--- | :--- | :--- | :--- |
| **Complexidade Ciclomática Média (Radon CC)** | `B (5.50)` (8 blocos) | `A (2.12)` (`2.118`, 110 blocos) | **-61,5%** na complexidade média |
| **Maior Complexidade Ciclomática por Bloco** | `C (16)` em `processar_pedido_entrega`<br>`C (12)` em `simular_cotacao_rapida` | `B (8)` em `mascarar_email`<br>`A (5)` máx. em serviços/repositório | Pico reduzido de **16 para 8** (-50%); 0 blocos em faixa C/D/E/F |
| **Índice de Manutenibilidade (Radon MI)** | `A (43.36)` (arquivo único) | Todos os 14 módulos em faixa **A** (`30.08` a `100.00`; ex.: `lgpd.py` `81.77`, `fachada.py` `53.11`, `servicos.py` `45.26`, `calculadores.py` `44.93`) | Modularização mantém todos os módulos na classificação máxima (**A**) |
| **Tamanho de Código (Radon Raw)** | `LOC: 192` / `SLOC: 157` em 1 God Class | `LOC: 1199` / `SLOC: 902` distribuídos em 14 arquivos coesos | Separação clara entre `domain`, `application` e `infrastructure` |
| **Apontamentos de Linter (Flake8)** | **14** erros (`2 C901`, `11 E501`, `1 W292`) | **0** erros (`FLAKE8_EXIT=0`, com `max-complexity=10` e `max-line-length=79`) | **-100%** de violações de estilo e complexidade |
| **Cobertura de Testes (`pytest-cov`)** | `0%` (sem testes) | **97%** (`73 passed` em `0.85s`, `461` statements) | Meta de `70%` superada em **+27 p.p.** |
| **Persistência** | Lista global volátil (`DB_ENTREGAS`) | SQLite durável (`sqlite3`), transações e queries parametrizadas | Dados preservados após reinicialização |
| **Conformidade LGPD (logs/relatórios)** | CPF e e-mail em texto puro | Mascaramento centralizado (`***.456.789-**` / `u***@dominio`) | Zero exposição em logs, relatórios e JSON |

> [!NOTE]
> **Nota técnica sobre o Índice de Manutenibilidade (Radon MI):** o algoritmo do Radon penaliza arquivos que concentram múltiplas classes no mesmo módulo devido ao maior volume de Halstead por arquivo (caso de `modelos.py`, com `30.08`, que reúne 7 entidades/value objects coesos). Ainda assim, **100% dos arquivos refatorados permanecem na faixa A (`>= 20`)**, enquanto a complexidade ciclomática — principal preditor de risco em alterações — caiu de pico `16 (C)` para `8 (B)` (e `<= 5` em toda a camada de aplicação).

Evidências pós-refatoração:
- [radon_cc_depois.txt](../evidencias/radon_cc_depois.txt)
- [radon_mi_depois.txt](../evidencias/radon_mi_depois.txt)
- [radon_raw_depois.txt](../evidencias/radon_raw_depois.txt)
- [flake8_depois.txt](../evidencias/flake8_depois.txt)
- [pytest_cov_depois.txt](../evidencias/pytest_cov_depois.txt)

---

## 2. Estratégia de Migração com Padrão Estrangulador (*Strangler Fig Pattern*)

O objetivo é migrar gradualmente o módulo de cotações (`simular_cotacao_rapida`) do monólito SGL para um **Microsserviço de Cotações** independente em produção, sem indisponibilidade (*zero downtime*) e com reversão segura.

### 2.1. Arquitetura de Transição (Mermaid)

```mermaid
flowchart LR
    Portal[Portal Web / Clientes] --> GW[API Gateway / Proxy Estrangulador]

    GW -->|"/api/v1/cotacoes (Roteamento Canário 0% -> 10% -> 50% -> 100%)"| MS[Microsserviço de Cotações - Novo]
    GW -->|"/api/v1/cotacoes (Fallback / Tráfego remanescente)"| MONO[Monólito SGL Refatorado]
    GW -->|"/api/v1/pedidos e Relatórios"| MONO

    GW -.->|"Shadow Traffic (espelhamento assíncrono para comparar JSON)"| MS
    MS --> CACHE[(Configurações / Regras de Frete)]
    MONO --> SQLITE[(SQLite / Banco de Pedidos)]
```

### 2.2. Etapas da Migração Gradual e Roteamento

1. **Fase 1 — Camada de Interceptação (API Gateway / Facade Proxy):**
   - Posiciona-se um API Gateway (ex.: Nginx, Envoy ou Kong) à frente do monólito SGL.
   - Todas as requisições continuam indo para o monólito (`100%` tráfego), enquanto a rota de cotação rápida (`/api/v1/cotacoes`) passa a ser gerenciada pelo proxy usando o contrato JSON padronizado no Ticket #106 (`modalidade`, `valor`, `prazo_dias_uteis`).

2. **Fase 2 — Extração e *Shadow Traffic* (*Dark Launch*):**
   - O pacote de domínio puro (`CalculadoraOrcamento`, `RegistroEstrategiasFrete`, `CalculadoraImposto`, `CalculadoraSeguro`, `CalculadoraDesconto`) é empacotado no novo Microsserviço de Cotações (stateless, escalável horizontalmente em contêineres Linux).
   - O Gateway envia **100% das respostas do monólito** ao cliente, mas **espelha assincronamente** uma cópia das requisições para o microsserviço (*Shadow Traffic*).
   - Um comparador automatizado valida a paridade de `modalidade`, `valor` e `prazo_dias_uteis` entre ambos.

3. **Fase 3 — *Canary Release* (Roteamento Progressivo):**
   - Com paridade de 100% confirmada em *shadow*, o Gateway inicia roteamento ponderado para o microsserviço:
     - **Etapa 3a:** 5% a 10% das requisições (ou apenas clientes internos/piloto via header `X-Canary: true`).
     - **Etapa 3b:** 50% das requisições após janela estável de monitoramento dos SLIs (latência p95 e taxa de erro 5xx/4xx).
     - **Etapa 3c:** 100% do tráfego de cotações atendido pelo microsserviço.

4. **Fase 4 — Descomissionamento no Monólito:**
   - Após período de estabilização (ex.: 14 dias em 100% sem acionamento de rollback), remove-se a rota antiga de cotação do monólito (ou mantém-se cliente HTTP caso outro fluxo interno precise consultar o novo serviço).
   - Como o módulo de cotações é *stateless* (não grava pedidos), **não há risco de split-brain de dados transacionais** durante a virada.

### 2.3. Plano de Rollback
- **Gatilhos objetivos de rollback automático/imediato (SLIs):**
  - Taxa de erros HTTP 5xx > `0,5%` por 2 minutos consecutivos.
  - Latência p99 acima do SLO definido (ex.: > `300 ms`) ou divergência de contrato JSON detectada por *health checks* sintéticos.
- **Procedimento de reversão:**
  1. Alterar o peso de roteamento no API Gateway para **0% no microsserviço e 100% no monólito** (reversão instantânea por configuração/feature flag sem redeploy de código).
  2. Preservar os logs e métricas do microsserviço para diagnóstico offline pela Squad L3.
  3. Somente após correção e nova rodada de validação em *Shadow Traffic*, reiniciar o avanço canário.
