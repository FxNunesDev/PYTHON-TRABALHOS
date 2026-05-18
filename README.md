# Portfólio de Automação Financeira com Python

## Visão geral

Este repositório reúne projetos reais de automação financeira, ETL, dashboards e apoio à decisão com Python. A proposta é apresentar, em um único portfólio, como rotinas operacionais podem ser transformadas em processos mais organizados, rastreáveis e produtivos.

O foco está em soluções aplicadas a contextos de finanças e operação, com uso de automação, tratamento de dados, regras de negócio, integração com bancos de dados e documentação técnica.

## Problemas de negócio resolvidos

Os projetos deste repositório foram criados para atacar dores recorrentes em times financeiros e operacionais:

- redução de retrabalho em tarefas manuais e repetitivas;
- padronização de critérios de classificação e conferência;
- tratamento e consolidação de arquivos OFX, Excel, PDFs e bases operacionais;
- apoio à geração de dashboards e relatórios gerenciais;
- rastreabilidade de processos e diagnósticos;
- apoio à decisão com dados mais organizados e consistentes;
- redução do esforço operacional em rotinas que exigem revisão frequente.

## Projetos em destaque

### Cashtrack Automation

Automação financeira para importação, tratamento e classificação de transações OFX no Cashtrack, com apoio de regras YAML e validação antes do salvamento.

- automação do fluxo de conciliação financeira;
- classificação baseada em regras declarativas;
- apoio à padronização de lançamentos;
- trilha de diagnóstico para falhas e exceções operacionais.

### Data7 Financial Dashboard

Painéis e rotinas analíticas para acompanhamento financeiro e gerencial, com foco em indicadores, análises operacionais e suporte à tomada de decisão.

- dashboards em Streamlit;
- integração com dados e bases analíticas;
- rotinas para acompanhamento de faturamento, risco e contas;
- organização de documentação técnica e funcional.

### ETL e tratamento de dados financeiros

Conjunto de rotinas para extração, transformação, limpeza e preparação de dados financeiros para uso operacional ou analítico.

- leitura e padronização de arquivos e bases;
- preparação de dados para relatórios e dashboards;
- organização de fluxos para reduzir inconsistências;
- suporte a processos recorrentes de negócio.

### Estudos e protótipos em Jupyter

Espaço para análises exploratórias, testes de abordagem, estudos de lógica e prototipação de rotinas.

- investigação de cenários e validações;
- apoio ao desenvolvimento de soluções futuras;
- experimentos com dados, regras e análises;
- base para evolução controlada dos projetos principais.

## Impacto estimado

Os ganhos deste portfólio devem ser lidos como impacto esperado ou potencial de melhoria, e não como resultado absoluto.

- potencial de redução de retrabalho em tarefas manuais;
- ganho esperado de produtividade em fluxos repetitivos;
- padronização de critérios e processos;
- rastreabilidade operacional com logs e documentação;
- apoio à decisão com dados mais organizados;
- redução de risco operacional em etapas críticas;
- melhor reutilização de conhecimento entre projetos e equipes.

## Como navegar pelo repositório

### `concilia_cashtrack/`

Automação de conciliação financeira para o Cashtrack, com regras de classificação, RPA, documentação operacional e material de apoio para evolução do fluxo.

### `cashtrack_etl/`

Rotinas de ETL e tratamento de dados financeiros, com foco em preparação de bases, limpeza de arquivos e apoio a processos analíticos.

### `data7_monitor/`

Projetos de dashboards, análises financeiras, consultas e rotinas ligadas a bases operacionais, com forte presença de Streamlit e documentação de evolução.

### `JUPYTER/`

Ambiente de estudos, experimentos, validações e protótipos que apoiam a evolução dos projetos principais.

### `docs/`

Documentação de apoio do repositório, com materiais técnicos e operacionais que ajudam a contextualizar as soluções sem expor dados sensíveis.

## Tecnologias utilizadas

| Área | Tecnologias |
| --- | --- |
| Linguagem principal | Python |
| Automação web | Selenium, Playwright |
| Dashboards | Streamlit |
| Tratamento de dados | pandas, NumPy |
| Arquivos e planilhas | openpyxl, xlrd, Excel |
| Bancos de dados | PostgreSQL, psycopg2, SQLAlchemy |
| Conciliação financeira | OFX, ofxparse |
| Regras e configuração | YAML, PyYAML, python-dotenv |
| Estudos e análise | Jupyter, notebooks, scripts utilitários |
| Documentação | Markdown, specs, prompts, logs |

## Demonstrações visuais

Espaço reservado para evidências visuais futuras, sempre com dados anonimizados.

- [ ] Dashboard Streamlit
- [ ] Automação Cashtrack
- [ ] Planilha tratada
- [ ] Fluxo OFX -> tratamento -> classificação -> dashboard

## Segurança e privacidade

Este repositório deve continuar seguro para publicação pública e uso como portfólio.

- credenciais devem ficar fora do versionamento;
- dados sensíveis não devem ser publicados;
- arquivos `.env`, tokens, planilhas reais e PDFs internos devem permanecer ignorados;
- capturas de tela, bases e relatórios com informação real devem ser anonimizados antes de qualquer publicação;
- exemplos públicos devem usar dados fictícios ou mascarados.

## Próximos passos

- adicionar prints anonimizados das principais soluções;
- incluir exemplos públicos e fictícios de entrada e saída;
- criar uma página de índice mais visual para cada projeto;
- consolidar descrições curtas para recrutadores e clientes;
- reforçar a apresentação dos projetos com foco em negócio e resultado esperado;
- expandir a documentação de demonstração sem expor informações internas.

Se quiser registrar esta atualização em um commit, uma mensagem adequada seria:

`docs: transformar README em vitrine profissional de automacao financeira`
