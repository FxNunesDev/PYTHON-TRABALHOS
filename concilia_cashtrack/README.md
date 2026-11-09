# Cashtrack Finance Automation

Automacao em Python para importar, limpar, classificar e reconciliar transacoes OFX no Cashtrack com regras YAML, validacao antes do salvamento e trilha de diagnostico operacional.

> Projeto de portfolio profissional voltado a automacao financeira, reducao de retrabalho e aumento de confiabilidade em rotinas de conciliacao.

## Problema

Rotinas financeiras com grande volume de transacoes bancarias costumam depender de trabalho manual para:

- importar arquivos OFX no sistema financeiro;
- limpar descricoes bancarias poluidas por textos tecnicos, documentos e sufixos de Pix;
- identificar fornecedor, categoria, forma de pagamento e centro de custo;
- evitar que lancamentos sejam salvos com classificacao incompleta ou incorreta;
- revisar excecoes e ajustar regras de classificacao ao longo do tempo.

Esse processo consome tempo da area financeira, aumenta a chance de erro humano e dificulta a padronizacao das analises gerenciais.

## Solucao

O projeto automatiza o fluxo de conciliacao no Cashtrack a partir de arquivos OFX. Ele trata as descricoes bancarias, aplica regras de classificacao em YAML, preenche os campos da tela via automacao de navegador e bloqueia o salvamento quando algum campo critico nao foi confirmado.

Quando uma linha sem regra e validada manualmente, a regra gerada entra na base aprendida e na base principal da execucao, para servir imediatamente nos proximos lancamentos.

Principais capacidades:

- leitura do OFX mais recente em uma pasta de entrada;
- limpeza de descricoes de Pix, boletos e historicos bancarios;
- classificacao por regras declarativas em YAML;
- automacao de login, importacao e revisao de lancamentos no Cashtrack;
- preenchimento dos campos Tipo, Categoria, Fornecedor, Forma de pagamento e Centro de custo;
- validacao pre-salvar para reduzir lancamentos incorretos;
- captura de logs, evidencias e diagnosticos quando a interface muda ou algum dropdown falha;
- coleta de casos sem regra para melhoria continua da base de classificacao.

## Impacto de negocio

Este projeto foi construido para resolver uma dor real de backoffice financeiro: transformar uma rotina repetitiva e sujeita a erro em um fluxo controlado, rastreavel e evolutivo.

Beneficios esperados:

- reducao do tempo gasto em classificacao manual de transacoes;
- menor risco de erro em centro de custo, fornecedor e categoria;
- padronizacao de criterios financeiros entre meses;
- criacao de uma base de conhecimento operacional em YAML;
- maior velocidade para fechamento, revisao e analise financeira;
- rastreabilidade de falhas por logs e evidencias tecnicas.

## Como funciona

```mermaid
flowchart LR
    A[Arquivo OFX] --> B[Tratamento de descricoes]
    B --> C[Importacao no Cashtrack]
    C --> D[Leitura linha a linha]
    D --> E[Match com regras YAML]
    E --> F[Preenchimento automatico]
    F --> G[Validacao pre-salvar]
    G -->|OK| H[Lancamento salvo]
    G -->|Falha| I[Pendencia + diagnostico]
    I --> J[Aprendizado para novas regras]
```

## Stack

| Area | Tecnologias |
| --- | --- |
| Linguagem | Python |
| Automacao web | Playwright, Selenium-compatible API |
| Dados e regras | YAML, CSV, OFX |
| Processamento | pandas, openpyxl |
| Configuracao | python-dotenv |
| Diagnostico | logs, screenshots, HTML snapshots, JSON/JSONL |

## Estrutura do projeto

```text
concilia_cashtrack/
|-- engine_regras/              # Motor de limpeza, normalizacao, matching e aprendizado
|-- rpa/                        # Automacao do fluxo web no Cashtrack
|-- Regras/                     # Politica e regras de classificacao YAML
|-- cashtrack_ai_operacional/   # Specs, prompts e skills para evolucao assistida por IA
|-- requirements.txt            # Dependencias Python
`-- README.md                   # Documentacao principal
```

Pastas operacionais como `01_EntradaOFX/`, `02_Processado/`, `03_Saidas/`, `aprendizado/` e `diagnostics/` devem existir apenas no ambiente local ou em um ambiente privado, pois podem conter dados bancarios, logs e evidencias sensiveis.

## Principais modulos

| Modulo | Responsabilidade |
| --- | --- |
| `engine_regras/tratador_ofx.py` | Le OFX, limpa `NAME`/`MEMO` e gera arquivo tratado para importacao |
| `engine_regras/normalizacao.py` | Normaliza textos, remove documentos e sugere tokens para regras |
| `engine_regras/matcher_regras.py` | Carrega YAML e identifica a melhor regra aplicavel |
| `engine_regras/coletor_aprendizado.py` | Registra historico, itens sem regra e casos confirmados manualmente |
| `rpa/playwright_cashtrack.py` | Entrada principal da automacao |
| `rpa/selenium_cashtrack_v5.py` | Fluxo completo de login, importacao, classificacao e salvamento |

## Como executar

### 1. Criar ambiente virtual

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
playwright install
```

### 3. Configurar variaveis de ambiente

Crie um arquivo `rpa/.env` com as credenciais e preferencias locais.

```env
CASH_EMAIL=seu_email
CASH_SENHA=sua_senha
CASH_DO_IMPORT_OFX=true
CASH_BANCO=NOME_DO_BANCO
CASH_USE_YAML_RULES=true
CASH_RULES_YAML=C:\caminho\para\Regras\regras_auto.yaml
CASH_MAX_LINHAS=20
CASH_AUTO_SALVAR=true
CASH_KEEP_BROWSER_OPEN=true
CASH_AUTO_APRENDER_PENDENTES=true
CASH_AUTO_APRENDER_PENDENTES_TIMEOUT=90
CASH_RULES_APRENDIDAS_YAML=C:\caminho\para\Regras\regras_aprendidas_auto.yaml
CASH_FAST_MODE=true
CASH_FIELD_SELECT_TIMEOUT=6
CASH_FIELD_SELECT_RETRIES=1
CASH_POST_SAVE_PAUSE=0.25
```

Se o preenchimento estiver lento, o atalho mais simples e seguro e ativar `CASH_FAST_MODE=true`. Isso reduz os tempos de espera e corta retries longos no preenchimento de campos.

### Aprendizado manual com timeout

Quando `CASH_AUTO_APRENDER_PENDENTES=true`, o fluxo aguarda voce classificar as linhas sem regra.

- se voce apenas deixar a automacao rodando, ela espera por ate `CASH_AUTO_APRENDER_PENDENTES_TIMEOUT` segundos e segue;
- para aprender uma regra nova, **preencha os campos na tela e clique em Salvar no Cashtrack** — o sistema detecta o Salvar sozinho (via estado Livewire), sem precisar de ENTER no terminal;
- ele recupera os IDs da classificacao (do formulario aberto ou do estado Livewire persistido apos o Salvar), valida os 5 campos obrigatorios e grava a regra em `Regras/regras_aprendidas_auto.yaml` e tambem em `Regras/regras_auto.yaml`;
- a regra validada tambem entra em memoria na mesma execucao, entao ja pode ser usada nas proximas linhas do mesmo OFX;
- se digitar `SKIP` no terminal, a linha fica pendente e a regra nao e criada.

Fluxo da captura manual:

```text
Linha sem regra → preenche na tela → Salvar no navegador
   → RPA detecta o Salvar (sem ENTER) → captura IDs (formulário ou Livewire)
   → valida → grava nos 2 YAMLs → ativa em memória
```

> Nao e preciso pressionar ENTER: enquanto voce preenche e salva no navegador,
> o terminal perde o foco, entao o ENTER nao chegaria no `input()`. O RPA monitora
> o navegador e detecta a linha salva automaticamente.

### 4. Executar automacao

```bash
python rpa/playwright_cashtrack.py
```

## Auditoria e logs

Cada execucao gera uma pasta `diagnostics/session_<data_hora>/` com a trilha completa:

| Arquivo | Conteudo |
| --- | --- |
| `audit.jsonl` | **Trilha de auditoria** — linhas sem regra, regras aprendidas/rejeitadas, origem da captura dos IDs |
| `timeline.jsonl` | Linha do tempo tecnica dos eventos e tempos |
| `summary.json` | Resumo do lote (linhas salvas, status, medias, regras que mais falharam) |
| `replay_cases.jsonl` | Casos para reproduzir falhas |
| `artifacts/` | Screenshots, HTML e JSON de diagnostico |

Em `aprendizado/` ficam os CSVs: `aprendizado_ofx.csv`, `fila_sem_regra.csv`,
`fila_manual_confirmado.csv`.

Para auditar uma linha basta procurar o txid em `audit.jsonl` e cruzar com os CSVs
de `aprendizado/`.

## Para agentes de IA (evolucao assistida)

Este projeto tem documentacao propria para quem for alterar ou evoluir o codigo:

- `AGENTS.md` — instrucoes obrigatorias de trabalho (leitura antes de editar, regras, validacao);
- `cashtrack_ai_operacional/specs/` — especificacoes do fluxo e dos dropdowns;
- `cashtrack_ai_operacional/skills/` — metodos de execucao (classificacao YAML, insercao de regra,
  validacao pre-salvar, debug de dropdown, logs e diagnosticos);
- `cashtrack_ai_operacional/prompts/` — modelos de prompt para usar com IA;
- `cashtrack_ai_operacional/exemplos/` — exemplos praticos de uso.

Qualquer IA (ou pessoa) deve ler `AGENTS.md` e os arquivos indicados la antes de alterar qualquer arquivo.

## Exemplo de regra YAML

Use exemplos anonimizados para demonstracao publica. Um modelo foi criado em `Regras/regras_exemplo.yaml`:

```yaml
rules:
  - id: R001
    when_all:
      - FORNECEDOR_EXEMPLO
      - MANUTENCAO
    set:
      tipo_id: "1"
      categoria_id: "100001"
      fornecedor_id: "200001"
      centro_id: "300001"
      forma_pagamento: "1"
    stats:
      n: 12
```

## Resultados acompanhados

O projeto gera evidencias para medir ganho operacional e qualidade da automacao:

- quantidade de linhas avaliadas por lote;
- quantidade de linhas classificadas e salvas automaticamente;
- quantidade de linhas sem regra;
- tempo medio por linha;
- regras com maior taxa de falha;
- divergencias entre OFX tratado e linhas exibidas no Cashtrack;
- casos em que o salvamento foi bloqueado por falta de confirmacao.

Para um portfolio ainda mais forte, recomenda-se publicar indicadores reais anonimizados, por exemplo:

| Indicador | Antes | Depois |
| --- | ---: | ---: |
| Tempo medio por lote | preencher | preencher |
| Linhas classificadas automaticamente | preencher | preencher |
| Erros de classificacao revisados | preencher | preencher |
| Itens sem regra por fechamento | preencher | preencher |

## Prints

Inclua imagens anonimizadas na pasta `docs/prints/`.

Sugestoes de prints:

| Print | O que mostrar |
| --- | --- |
| `01_fluxo_ofx.png` | Arquivo OFX sendo tratado/importado, sem dados bancarios reais |
| `02_regras_yaml.png` | Exemplo de regra YAML anonimizada |
| `03_diagnostico.png` | Resumo de execucao ou evidencia tecnica sem informacao sensivel |
| `04_resultado.png` | Lancamento classificado com dados mascarados |

## Seguranca e privacidade

Nao publique:

- arquivos OFX reais;
- extratos bancarios;
- CSVs de aprendizado com descricao, valor, conta ou fornecedor real;
- `.env` com credenciais;
- screenshots do Cashtrack com dados de clientes, fornecedores, bancos ou valores;
- HTML de diagnostico capturado da aplicacao;
- regras YAML contendo nomes reais, IDs internos ou padroes financeiros sensiveis.

Para abrir o projeto no GitHub, publique somente codigo, documentacao e exemplos anonimizados.

## Roadmap

- adicionar testes automatizados para normalizacao e matching de regras;
- criar `Regras/regras_exemplo.yaml` com dados ficticios;
- separar a automacao em comandos CLI;
- gerar relatorio consolidado por lote;
- criar dashboard de metricas da conciliacao;
- documentar um fluxo de homologacao antes de rodar em producao.

## Autor

Projeto desenvolvido por um diretor financeiro com foco em automacoes, analises SQL, dashboards e integracoes para ganho operacional e financeiro.

## Aviso

Este projeto automatiza uma rotina operacional em sistema de terceiros. Use com credenciais, dados e regras apenas em ambientes autorizados. Antes de publicar, anonimize dados e remova qualquer evidencia sensivel.
