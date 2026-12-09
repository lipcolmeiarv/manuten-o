# Etapa 1 — Governança, Suporte e Processo (LogiTrack Brasil)

> [!NOTE]
> **Escopo normativo:** Este documento utiliza como referências conceituais as normas **IEEE Std. 14764-2006 / ISO/IEC/IEEE 14764** (processos e categorias de manutenção de software) e o framework **ITIL 4** (práticas de gerenciamento de incidentes, problemas, mudanças e níveis de serviço). Os parâmetros numéricos (prazos de SLA/SLO, papéis internos, percentuais de capacidade e metas) são **práticas e metas propostas pela Squad** para a empresa fictícia LogiTrack Brasil, e não requisitos literais impostos pelas normas.

---

## 1. Plano de Manutenção da Squad

### 1.1. Objetivos da manutenção
- Estabilizar a operação do SGL (Sistema de Gestão Logística), eliminando falhas críticas de integridade financeira e de conformidade com a LGPD.
- Reduzir o acoplamento e a complexidade estrutural do código monolítico acumulado ao longo de 11 anos.
- Criar rede de segurança com testes automatizados e análise estática contínua para viabilizar evoluções seguras.
- Preparar o sistema para execução em ambientes Linux/contêineres com persistência durável em SQLite e futura extração modular.

### 1.2. Escopo do projeto
- **Incluído:** governança de sustentação, engenharia reversa do arquivo `sgl_legado.py`, refatoração arquitetural em camadas (`domain`, `application`, `infrastructure`), atendimento aos 8 tickets obrigatórios (#101 a #108), suíte de testes com `pytest`/`pytest-cov`, métricas com Radon/Flake8 e plano de migração gradual.
- **Excluído:** construção de interface gráfica/web completa, exposição de API HTTP completa (não exigida pelo enunciado), migração real de infraestrutura em nuvem ou alteração de regras de negócio legadas fora do escopo explicitado nos tickets.

### 1.3. Papéis e responsabilidades
| Papel | Responsabilidades principais |
| :--- | :--- |
| **Product Owner / Operações** | Priorizar backlog com base em risco financeiro, regulatório e valor de negócio; validar critérios de aceite. |
| **Tech Lead / Arquiteto** | Definir diretrizes arquiteturais (SOLID, camadas, contratos), revisar decisões críticas e conduzir o plano de migração. |
| **Desenvolvedor(a) Backend** | Executar engenharia reversa, refatorar módulos, implementar tickets, escrever testes unitários e de integração. |
| **QA / Engenharia de Qualidade** | Garantir cobertura mínima (>= 70%), validar cenários de regressão, borda e segurança/LGPD. |
| **Suporte N1 / N2 / N3** | Receber, classificar, mitigar incidentes em produção e escalonar correções estruturais à squad. |

### 1.4. Fluxo Kanban/Scrum (Scrumban)
A squad adota um modelo **Scrumban**:
- **Cadência Scrum (Sprints de 2 semanas):** planejamento, revisão de entregas com stakeholders e retrospectiva.
- **Fluxo contínuo Kanban para chamados:** colunas `Backlog` → `Refinado (DoR)` → `Em Desenvolvimento` → `Em Revisão (Code Review)` → `Em Testes/Homologação` → `Pronto para Implantação` → `Concluído`.
- **Limites de WIP (Work in Progress):** máximo de 2 itens simultâneos por desenvolvedor em `Em Desenvolvimento` para evitar troca excessiva de contexto em código legado.

### 1.5. Gestão do backlog e priorização de chamados
- Todo chamado entra como item único no backlog após triagem técnica e de negócio.
- A priorização combina **Impacto × Urgência** (ITIL 4) com a **categoria de manutenção** (ISO/IEC/IEEE 14764): incidentes P1 e violações regulatórias precedem melhorias perfectivas e novas funcionalidades, salvo quando há dependência estrutural necessária para entregar com segurança.

### 1.6. Gestão de débito técnico
- **Inventário contínuo:** code smells, violações de linter, alta complexidade ciclomática e trechos sem cobertura são registrados como itens explícitos no backlog.
- **Regra de alocação:** reserva fixa de **20% da capacidade de cada sprint** para pagamento de débito técnico, além da aplicação contínua da *Regra do Escoteiro* nos arquivos tocados por tickets.

### 1.7. Definition of Ready (DoR)
Um ticket só inicia desenvolvimento quando possuir:
1. Descrição clara do problema ou necessidade de negócio.
2. Impacto, urgência e categoria de manutenção definidos.
3. Regras de negócio verificadas no código legado (`sgl_legado.py`) ou premissas documentadas.
4. Critérios de aceite objetivos e testáveis definidos.
5. Dependências técnicas e riscos mapeados.

### 1.8. Critérios de aceite e Definition of Done (DoD)
Um item só é considerado concluído (DoD) quando:
1. O código atende a todos os critérios de aceite específicos do ticket.
2. Os princípios de design definidos (SRP, OCP, DIP, DRY) foram respeitados.
3. Os testes automatizados (`pytest`) passam integralmente, incluindo cenários de regressão e borda.
4. A cobertura de código permanece igual ou superior a **70%**.
5. O linter (`flake8`) executa sem apontamentos (`exit code 0`) e a complexidade ciclomática por função/método é monitorada via Radon.
6. Nenhum dado pessoal (CPF/e-mail completos) é registrado em logs ou relatórios.
7. A revisão por pares (Code Review) e a documentação correspondente foram atualizadas.

### 1.9. Padrões de código e revisão (Code Review)
- Conformidade com PEP 8, verificada automaticamente por `flake8` (`max-line-length = 79`, `max-complexity = 10`).
- Nomenclatura de domínio clara em português consistente (`Pedido`, `Cliente`, `Carga`, `CalculadoraOrcamento`), docstrings concisas em classes e métodos públicos e proibição de código morto ou lógica duplicada.
- **Processo de Code Review:** todo Pull Request exige ao menos 1 aprovação de par verificando: preservação de regras legadas, ausência de vazamento de PII, aderência ao escopo do ticket e testes suficientes.

### 1.10. Estratégia de branches no Git
Modelo baseado em **GitHub Flow / GitFlow simplificado**:
- `main`: sempre estável e refletindo produção; protegida contra push direto.
- `feature/ticket-<id>-<resumo>`: branches curtas criadas a partir de `main` para tickets adaptativos, perfectivos e preventivos.
- `hotfix/ticket-<id>-<resumo>`: branches urgentes para incidentes P1 (corretiva imediata), com merge prioritário em `main` e geração de tag de versão (`vX.Y.Z`).

### 1.11. Processo de testes
- **Testes unitários:** validam entidades, máquina de estados, estratégias de frete, impostos, seguros, descontos e mascaramento LGPD de forma isolada.
- **Testes de integração/persistência:** validam o `SqlitePedidoRepository` em disco temporário (`tmp_path`), transações, reinicialização e resistência a SQL Injection.
- **Testes de regressão:** garantem que regras legadas preservadas continuem produzindo exatamente os resultados esperados.

### 1.12. Gestão de riscos
| Risco | Probabilidade | Impacto | Mitigação |
| :--- | :---: | :---: | :--- |
| Alteração involuntária de regra de negócio legada durante refatoração | Alta | Alto | Levantamento prévio (Tabela de Decisão) + testes de equivalência antes/depois. |
| Corrupção ou perda de pedidos na troca de memória para SQLite | Média | Alto | Repositório com transações explícitas (`commit`/`rollback`) e testes de reinicialização. |
| Exposição residual de dados pessoais em logs/exceções | Média | Alto | Funções centralizadas de mascaramento + testes automatizados de não exposição. |
| Quebra de contrato com portal web na evolução da cotação | Média | Médio | Contrato JSON versionado, validado em testes de estrutura e tipagem. |

### 1.13. Processo de implantação e rollback
- **Implantação:** validação da suíte completa + linter em pipeline CI → build de artefato/contêiner compatível com Linux → backup preventivo do arquivo SQLite (`sgl.db`) → deploy controlado.
- **Rollback:** caso os indicadores (SLIs) apontem aumento na taxa de erro ou falha de integridade após publicação, reverte-se imediatamente para a tag/imagem anterior e restaura-se o snapshot do banco SQLite anterior à mudança de esquema (se houver).

---

## 2. SLA, SLO e SLI

### 2.1. Diferenças conceituais (ITIL 4 / Engenharia de Confiabilidade)
- **SLA (*Service Level Agreement*):** compromisso formal acordado entre a área de TI/Squad e as áreas de negócio/clientes, estabelecendo metas de atendimento e resolução por criticidade.
- **SLO (*Service Level Objective*):** meta interna mais restrita adotada pela squad para garantir folga operacional e evitar violação do SLA acordado.
- **SLI (*Service Level Indicator*):** métrica objetiva e mensurável extraída de monitoramento/logs que comprova se o SLO e o SLA estão sendo cumpridos.

### 2.2. Tabela de Criticidade, Metas e Escalonamento *(Metas propostas pela Squad)*

| Criticidade | Impacto | Urgência | Tempo de Resposta (SLA / SLO) | Meta de Resolução (SLA / SLO) | Indicadores Mensuráveis (SLI) | Critérios de Escalonamento |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P1 — Crítica** | Alto (paralisação total, perda financeira direta ou incidente grave de segurança/LGPD) | Crítica | SLA: <= 15 min<br>SLO: <= 10 min | SLA: <= 4 h<br>SLO: <= 3 h | % de chamados P1 respondidos <= 15 min; MTTR P1; taxa de transações inválidas bloqueadas. | Se não houver diagnóstico em 30 min no L1/L2, escalar imediatamente para L3 + Tech Lead e comunicar PO/Diretoria. |
| **P2 — Alta** | Médio/Alto (degradação relevante de regra de cálculo, integração ou compliance sem parada total) | Alta | SLA: <= 1 h<br>SLO: <= 45 min | SLA: <= 24 h<br>SLO: <= 18 h | % de chamados P2 resolvidos dentro de 24 h; taxa de sucesso das cotações; incidência de dados não mascarados em logs. | Se ultrapassar 50% do SLA sem causa raiz identificada no L2, escalar para L3. |
| **P3 — Média** | Médio/Baixo (evolução de negócio planejada, melhoria funcional ou infraestrutura programada) | Média | SLA: <= 4 h<br>SLO: <= 2 h | SLA: <= 5 dias úteis<br>SLO: <= 4 dias úteis | Lead time da entrega; % de cobertura de testes dos módulos alterados; taxa de retrabalho pós-deploy. | Escalonar ao PO/Tech Lead se houver bloqueio de dependência técnica superior a 1 dia útil. |
| **P4 — Baixa** | Baixo (refatoração preventiva, limpeza de código morto, ajustes de linter sem impacto imediato) | Baixa | SLA: <= 1 dia útil<br>SLO: <= 4 h úteis | SLA: <= 1 sprint (10 dias úteis)<br>SLO: <= 8 dias úteis | Índice de Manutenibilidade (Radon MI); Complexidade Ciclomática média; nº de apontamentos do linter. | Escalonar na reunião de Sprint Planning caso falte capacidade técnica na reserva de débito técnico. |

---

## 3. Ciclo de Vida dos Chamados

### 3.1. Fluxograma Mermaid (Registro até Encerramento/Reabertura)

```mermaid
flowchart TD
    A[Registro do Chamado] --> B[Triagem Inicial]
    B --> C[Avaliação de Impacto e Urgência]
    C --> D[Classificação ISO/IEC/IEEE 14764]
    D --> E[Priorização P1 a P4]
    E --> F[Atendimento L1 - Service Desk]
    F -->|Resolvido por procedimento padrão| M[Validação com Solicitante]
    F -->|Requer análise técnica/logs| G[Atendimento L2 - Sustentação]
    G -->|Contorno ou ajuste operacional| M
    G -->|Exige alteração de código ou arquitetura| H[Atendimento L3 - Squad Engenharia]
    H --> I[Desenvolvimento da Solução]
    I --> J[Testes Automatizados e Linter]
    J -->|Falha nos testes| I
    J -->|Aprovado| K[Validação em Homologação]
    K -->|Reprovado| I
    K -->|Aprovado| L[Implantação em Produção]
    L --> M
    M -->|Aceito| N[Encerramento do Chamado]
    M -->|Problema persiste / Regressão| O[Reabertura do Chamado]
    O --> B
```

### 3.2. Responsabilidades dos níveis de atendimento (L1, L2 e L3)
- **Nível L1 (Service Desk / Operação):** realiza o registro completo do chamado, coleta evidências iniciais (ID do pedido, mensagens de erro, horário), aplica scripts/procedimentos conhecidos e direciona o ticket com classificação preliminar.
- **Nível L2 (Sustentação / Suporte Técnico):** investiga logs, consulta o banco SQLite em modo leitura, reproduz cenários em homologação, aplica soluções de contorno aprovadas e identifica se há defeito no código ou necessidade evolutiva.
- **Nível L3 (Squad de Manutenção e Evolução):** projeta e implementa correções definitivas no código-fonte, realiza refatorações estruturais, cria testes automatizados de regressão/unidade e coordena a implantação segura em produção.

---

## 4. Triagem dos 8 Tickets (ISO/IEC/IEEE 14764)

A classificação abaixo segue as categorias estabelecidas pela norma **ISO/IEC/IEEE 14764**:
- **Corretiva imediata:** correção emergencial de falha crítica em produção.
- **Corretiva adiada:** correção de defeito não impeditivo de parada total, mas que precisa de reparo planejado.
- **Adaptativa:** modificação para acomodar mudanças no ambiente técnico, regulatório ou de integração externa.
- **Perfectiva:** melhoria de atributos internos/externos (manutenibilidade, arquitetura, novas funcionalidades de negócio sem defeito prévio).
- **Preventiva:** modificação para detectar e corrigir falhas latentes antes que se tornem falhas operacionais, além de eliminar riscos futuros.

### 4.1. Tabela de Triagem e Estimativa

| ID | Descrição resumida | Categoria (ISO 14764) | Justificativa pela finalidade principal | Impacto | Urgência | Prioridade | Esforço estimado | Dependências | Riscos | Critérios de aceite |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| **#101** (#1) | Bloquear transição `ENTREGUE -> CANCELADO` e garantir consistência de `total_faturado` | **Corretiva imediata** | Corrige defeito ativo em produção que corrompe estado de pedidos entregues e gera inconsistência financeira direta. | Alto | Crítica | **P1** | 3 pts (~6 h) | Nenhuma | Quebrar fluxos legítimos de cancelamento antes da entrega | Transição `ENTREGUE -> CANCELADO` bloqueada; cancelamentos válidos abatem faturamento; estado/valor preservados em erro; testes de regressão passando. |
| **#103** (#3) | Mascarar CPF (`***.456.789-**`) e e-mail em logs e relatórios financeiros | **Adaptativa** *(com efeito preventivo)* | Adapta o sistema a requisitos legais e de conformidade externa (LGPD) sem alterar o cálculo logístico. | Alto | Alta | **P2** | 3 pts (~6 h) | Nenhuma | Exposição residual em mensagens de erro ou notificações | Funções reutilizáveis de mascaramento; entradas inválidas tratadas com segurança; zero CPF/e-mail completo em logs, relatórios e exportação; testes validando. |
| **#102** (#2) | Garantir piso operacional de R$ 50,00 após desconto VIP | **Corretiva adiada** | Corrige falha lógica no cálculo de frete que gera prejuízo em trajetos curtos VIP, sem paralisar o sistema como um todo. | Médio/Alto | Alta | **P2** | 2 pts (~4 h) | #108 (recomendada unificação do cálculo) | Divergência entre pedido e cotação rápida | Frete final mínimo R$ 50,00 após descontos; regras acima do piso preservadas; testes VIP/não VIP (<, =, > 50); consistência pedido vs. cotação. |
| **#104** (#4) | Decompor `SistemaGestaoLogistica` com SRP, OCP, DIP e testes >= 70% | **Preventiva** | Reduz complexidade ciclomática e acoplamento para prevenir falhas futuras em alterações e viabilizar evolução segura. | Alto | Média | **P3** | 8 pts (~16 h) | #101, #102, #103 (ou base inicial) | Regressão nas fórmulas existentes durante extração | Separação `domain`/`application`/`infrastructure`; Strategy e Repository avaliados e aplicados onde cabível; cobertura >= 70%. |
| **#108** (#8) | Remover `calcular_rota_antiga_v1`, eliminar duplicação (DRY), tratar Code Smells e configurar Flake8 | **Preventiva** | Elimina código morto, duplicações e smells estruturais que elevam o risco de bugs divergentes em futuras manutenções. | Médio | Média | **P3** | 5 pts (~10 h) | #104 | Divergência sutil ao unificar cotação e pedido | Código morto removido; cálculo único compartilhado; Flake8 configurado e sem erros; 6 Code Smells tratados e documentados. |
| **#107** (#7) | Substituir `DB_ENTREGAS` em memória por persistência SQLite via Repository | **Adaptativa** | Adapta a camada de persistência para suportar operação em contêineres Linux sem perda de dados após reinicialização. | Alto | Média | **P3** | 5 pts (~10 h) | #104 (interface de repositório) | Vazamento de dependência SQLite para o domínio; bloqueio de arquivo | Interface `PedidoRepository`; `SqlitePedidoRepository` com queries parametrizadas e transações; recuperação pós-reinício; domínio isolado. |
| **#105** (#5) | Implementar modalidade `DRONE_URBANO` (<=15 kg, <=30 km, R$ 45 + 1,80/km) | **Perfectiva** | Adiciona nova capacidade comercial de transporte de forma extensível (OCP), sem corrigir defeito prévio. | Médio | Média | **P3** | 3 pts (~6 h) | #104, #108 | Não validar limites exatos ou ignorar impostos/seguros/piso | Limites exatos aceitos e excessos rejeitados; cálculo correto; integração em pedido e cotação; regras gerais preservadas. |
| **#106** (#6) | Evoluir `simular_cotacao_rapida` para retornar valor e prazo em JSON padronizado | **Adaptativa** | Adapta o contrato de saída da cotação rápida às exigências de integração de um sistema externo (novo portal web). | Médio | Média | **P3** | 3 pts (~6 h) | #104, #105, #108 | Ambiguidade de prazo não definido no legado | Contrato JSON com `modalidade`, `valor` e `prazo_dias_uteis`; premissas de prazo documentadas; tratamento de erro estruturado e testado. |

### 4.2. Ordem recomendada de execução
1. **#101 (P1 — Corretiva imediata):** estanca imediatamente o prejuízo financeiro e a corrupção de estado em pedidos entregues.
2. **#103 (P2 — Adaptativa / Compliance):** elimina a exposição contínua de dados pessoais sensíveis em logs e relatórios.
3. **#102 (P2 — Corretiva adiada):** corrige o prejuízo operacional do piso mínimo abaixo de R$ 50,00.
4. **#104 e #108 (P3 — Preventivas):** reorganizam a arquitetura em camadas (SOLID/DRY), eliminam código morto e estabelecem a rede de testes (>= 70%) e linter, preparando terreno limpo para persistência e novas regras.
5. **#107 (P3 — Adaptativa):** substitui a persistência volátil por SQLite sobre a interface de repositório definida no #104.
6. **#105 (P3 — Perfectiva):** adiciona `DRONE_URBANO` plugando uma nova estratégia na arquitetura OCP já consolidada.
7. **#106 (P3 — Adaptativa):** publica o contrato JSON padronizado de `simular_cotacao_rapida` já contemplando todas as modalidades (incluindo `DRONE_URBANO`) e a lógica unificada.
