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
    B --> C[Importacao via API Numera]
    C --> D[Leitura das linhas pendentes]
    D --> E[Match com regras YAML]
    E --> F[Plano + validacao de IDs]
    F -->|OK| G[bulk-classify em lote]
    F -->|Falha| H[Pendencia + diagnostico]
    G --> I[Correcao de texto]
    I --> J[Casamento a pagar / retirada socios]
    H --> K[Revisao e nova regra YAML]
```

> O fluxo ativo e o **Numera OS** (Laravel/Inertia) via API JSON autenticada por
> sessao Playwright. O fluxo Selenium/Livewire em `_backup/legado_20261109/rpa/selenium_cashtrack_v5.py`
> e **legado** e nao e mais usado pela entrada principal.

## Stack

| Area | Tecnologias |
| --- | --- |
| Linguagem | Python 3.13 |
| Sessao e automacao | Playwright (perfil persistente + APIRequestContext) |
| Integracao | API JSON do Numera OS, Inertia props, CSRF |
| Dados e regras | YAML, CSV, OFX |
| Processamento | pandas, openpyxl |
| Configuracao | python-dotenv |
| Diagnostico | logs, JSON/JSONL, resumo de execucao |

## Estrutura do projeto

```text
concilia_cashtrack/
|-- engine_regras/              # Limpeza OFX, normalizacao e matching de regras
|-- src/numera/                 # Integracao ativa com o Numera (sessao, OFX, classificacao)
|-- src/cashtrack/              # CLI que orquestra o fluxo
|-- rpa/                        # Entradas do fluxo (Wagner/OFX e Nero/OpenFinance)
|-- scripts/                    # Rotinas auxiliares (a pagar, salarios, vales)
|-- tests/                      # Suite minima (unittest)
|-- Regras/                     # Politica e regras de classificacao YAML
|-- docs/                       # Documentacao tecnica e indice para IA
|-- cashtrack_ai_operacional/   # Metodologia spec+skill (historico da fase Livewire)
|-- _backup/legado_20261109/    # Fluxo Selenium/Livewire legado (nao usado)
|-- requirements.txt            # Dependencias Python
`-- README.md                   # Documentacao principal
```

Pastas operacionais como `01_EntradaOFX/`, `02_Processado/`, `03_Saidas/`, `aprendizado/`, `diagnostics/` e `.perfis_playwright/` devem existir apenas no ambiente local ou em um ambiente privado, pois podem conter dados bancarios, logs, cookies e evidencias sensiveis.

## Principais modulos

| Modulo | Responsabilidade |
| --- | --- |
| `engine_regras/tratador_ofx.py` | Le OFX, limpa `NAME`/`MEMO` e gera arquivo tratado para importacao |
| `engine_regras/normalizacao.py` | Normaliza textos, remove documentos e sugere tokens para regras |
| `engine_regras/matcher_regras.py` | Carrega YAML e identifica a melhor regra aplicavel |
| `src/numera/sessao_numera.py` | Login, sessao Playwright, CSRF e chamadas JSON ao Numera |
| `src/numera/importar_ofx.py` | Previa, importacao e acompanhamento do lote OFX |
| `src/numera/classificador_numera.py` | Pendentes, matching, plano e `bulk-classify` |
| `src/numera/a_pagar.py` | Casamento de titulos "a pagar" com o extrato |
| `src/numera/corrigir_texto.py` | Correcao do campo descricao dos lancamentos |
| `src/cashtrack/conciliar_ofx_numera.py` | CLI e ordem completa das etapas |
| `rpa/playwright_cashtrack.py` | Entrada principal (SICOOB WAGNER/OFX) |
| `rpa/playwright_cashtrack_nero.py` | Entrada para SICOOB NERO (OpenFinance) |

> Referencia detalhada, fluxo por fluxo: `docs/INDICE_PROJETO.md`.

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

Crie um arquivo `rpa/.env` (ou `.env` na raiz) com as credenciais e preferencias locais.

```env
# --- Numera OS (fluxo ativo) ---
NUMERA_URL=https://www.cashtrack.com.br
CASHTRACK_USUARIO=seu_email
CASHTRACK_SENHA=sua_senha
CASHTRACK_PERFIL_PLAYWRIGHT=.perfis_playwright/cashtrack
NUMERA_HEADLESS=true
NUMERA_BANCO_ID=
CASH_BANCO=NOME_DO_BANCO
CASH_RULES_YAML=C:\caminho\para\Regras\regras_auto.yaml
CASH_RULES_APRENDIDAS_YAML=C:\caminho\para\Regras\regras_aprendidas_auto.yaml
```

`CASH_EMAIL`/`CASH_SENHA` continuam aceitos como fallback. O dominio oficial e
`https://www.cashtrack.com.br`; o host antigo `os.numera.co` redireciona para ele.
Defina `NUMERA_URL` explicitamente no `.env`.

> As variaveis `CASH_FAST_MODE`, `CASH_FIELD_SELECT_*`,
> `CASH_AUTO_APRENDER_PENDENTES*` etc. pertencem ao fluxo **Selenium legado** e
> nao tem efeito no fluxo Numera. Detalhes em `docs/AMBIENTE_E_EXECUCAO.md`.

### Aprendizado de regras

No fluxo ativo, o aprendizado operacional e feito por
`scripts/aprender_da_conciliacao.py`: ele le lancamentos ja classificados no
Numera, propoe regras no schema atual e so grava com `--aplicar`.

O fluxo antigo (preencher na tela, Salvar e o RPA capturar os IDs via Livewire)
pertence ao Selenium legado e **nao e mais usado**. A insercao manual continua
valendo: edite `Regras/regras_auto.yaml` **antes do bloco `meta:`** e valide o
YAML.

### 4. Executar automacao

```bash
# SICOOB WAGNER: importa OFX + classifica + corrige texto
python rpa/playwright_cashtrack.py

# SICOOB NERO: so classifica o que ja chegou pelo OpenFinance
python rpa/playwright_cashtrack_nero.py

# Diagnostico sem escrita
python -m src.cashtrack.conciliar_ofx_numera --somente-diagnostico --mostrar-navegador

# Simulacao (previa + plano, sem gravar)
python -m src.cashtrack.conciliar_ofx_numera --dry-run
```

## Auditoria e logs

Cada execucao gera uma pasta `diagnostics/session_<data_hora>_ofx_numera/` com a trilha completa:

| Arquivo | Conteudo |
| --- | --- |
| `audit.jsonl` | **Trilha de auditoria** — decisoes de regra, linhas sem regra/invalidas, fim da execucao |
| `timeline.jsonl` | Linha do tempo tecnica dos eventos, paginas e tempos |
| `summary.json` | Resumo do lote (importacao, plano, linhas salvas, falhas, correcao) |
| `replay_cases.jsonl` | Casos para reproduzir falhas de matching/classificacao |
| `execucao.txt` | Espelho legivel do terminal, com timestamp |

O fluxo legado tambem gerava `artifacts/` (screenshots/HTML); o fluxo ativo **nao** cria essa pasta.

Os CSVs `aprendizado_ofx.csv`, `fila_sem_regra.csv` e `fila_manual_confirmado.csv`
em `aprendizado/` pertencem ao coletor **legado**. No fluxo ativo, a rastreabilidade
principal e `audit.jsonl` + `timeline.jsonl`.

Para auditar uma linha, procure o `id` em `audit.jsonl` e cruze com
`timeline.jsonl` e `replay_cases.jsonl`. Detalhes em `docs/DIAGNOSTICO_E_AUDITORIA.md`.

## Documentacao para agentes de IA

O ponto de entrada obrigatorio e **`docs/INDICE_PROJETO.md`**. Ele separa o que e
ativo do que e legado e aponta o documento certo por assunto.

| Documento | Conteudo |
| --- | --- |
| `docs/INDICE_PROJETO.md` | Mapa do projeto e hierarquia de verdade |
| `docs/ARQUITETURA.md` | Camadas, geracoes e dependencias |
| `docs/MODULOS.md` | Referencia de modulos e funcoes |
| `docs/FLUXOS.md` | Passo a passo dos fluxos |
| `docs/CONTRATOS_DADOS.md` | OFX, YAML, payloads e diagnosticos |
| `docs/AMBIENTE_E_EXECUCAO.md` | Variaveis, comandos e validacao |
| `docs/DIAGNOSTICO_E_AUDITORIA.md` | Logs e investigacao |
| `docs/ESTADO_ATUAL_E_RISCOS.md` | Pendencias e riscos conhecidos |
| `docs/GLOSSARIO.md` | Vocabulario do dominio |
| `tests/README.md` | Suite minima de testes e como rodar |
| `AGENTS.md` | Regras de trabalho (leitura antes de editar) |

`cashtrack_ai_operacional/` guarda a metodologia spec+skill da fase Livewire e
deve ser lida como **historico**, nao como descricao do fluxo atual.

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

- expandir a suite de testes (hoje cobre normalizacao, matching e tratador OFX);
- manter `Regras/regras_exemplo.yaml` com dados ficticios;
- separar a automacao em comandos CLI menores;
- gerar relatorio consolidado por lote;
- criar dashboard de metricas da conciliacao;
- documentar um fluxo de homologacao antes de rodar em producao;
- remover ou isolar o fluxo Selenium/Livewire legado;
- alinhar o dominio oficial (`NUMERA_URL`) e o `example.env`;
- definir politica de forma de pagamento sem fallback silencioso para PIX.

Pendencias detalhadas: `docs/ESTADO_ATUAL_E_RISCOS.md`.

## Autor

Projeto desenvolvido por um diretor financeiro com foco em automacoes, analises SQL, dashboards e integracoes para ganho operacional e financeiro.

## Aviso

Este projeto automatiza uma rotina operacional em sistema de terceiros. Use com credenciais, dados e regras apenas em ambientes autorizados. Antes de publicar, anonimize dados e remova qualquer evidencia sensivel.
