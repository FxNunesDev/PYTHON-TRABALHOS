# Guia de Publicacao no GitHub

## Nome recomendado do repositorio

Opcao principal:

```text
cashtrack-finance-automation
```

Outras boas alternativas:

```text
cashtrack-ofx-automation
finance-reconciliation-automation
ofx-cashtrack-reconciliation
financial-ops-automation
```

Eu evitaria `concilia_cashtrack` como nome publico porque soa mais interno/local. `cashtrack-finance-automation` comunica melhor valor de negocio e tecnologia.

## Descricao curta

```text
Automacao financeira em Python para importar, limpar e classificar transacoes OFX no Cashtrack com regras YAML, RPA e validacao pre-salvar.
```

Versao mais orientada a negocio:

```text
Automacao de conciliacao financeira que reduz trabalho manual e erros de classificacao em lancamentos OFX no Cashtrack.
```

## Topics sugeridos

```text
python
finance-automation
rpa
playwright
selenium
ofx
cashflow
financial-operations
reconciliation
yaml
backoffice
process-automation
finops
data-automation
accounts-payable
```

## O que deixar publico

- `README.md`
- `requirements.txt`
- `engine_regras/`, apos revisar caminhos absolutos e dados reais
- `rpa/`, sem `.env` e sem credenciais
- `cashtrack_ai_operacional/`, se quiser mostrar metodologia de trabalho com IA
- `Regras/politica_regras_yaml_cashtrack.md`
- um arquivo `Regras/regras_exemplo.yaml` com dados 100% ficticios
- prints anonimizados em `docs/prints/`
- testes unitarios futuros para normalizacao, matching e tratamento OFX

## O que ocultar ou remover antes de publicar

- `01_EntradaOFX/`
- `02_Processado/`
- `03_Saidas/`
- `aprendizado/`
- `diagnostics/`
- `rpa/.env`
- qualquer `*.ofx`, `*.csv`, `*.xlsx`, `*.html`, `*.png` gerado por diagnostico
- `__pycache__/` e `*.pyc`
- regras reais com nomes de pessoas, fornecedores, IDs internos, centros de custo ou categorias reais
- screenshots do Cashtrack com dados financeiros ou operacionais

Observacao importante: alguns arquivos OFX aparecem como rastreados pelo Git. O `.gitignore` impede novos arquivos, mas nao remove arquivos que ja estao no historico. Antes de publicar, crie um repositorio limpo ou remova esses arquivos do indice com cuidado.

## Sugestoes de renomeacao de pastas e arquivos

Sugestao para uma versao mais profissional:

```text
01_EntradaOFX/              -> data/input_ofx/        (privado/ignorado)
02_Processado/              -> data/processed/        (privado/ignorado)
03_Saidas/                  -> data/output/           (privado/ignorado)
Regras/                     -> rules/
engine_regras/              -> src/rules_engine/
rpa/                        -> src/automation/
cashtrack_ai_operacional/   -> docs/ai-ops/
teste_coletor.py            -> tests/test_coletor_aprendizado.py
selenium_cashtrack_v5.py    -> cashtrack_reconciliation.py
playwright_cashtrack.py     -> run_cashtrack_automation.py
```

Como ha imports e caminhos absolutos no codigo, eu recomendo fazer essa renomeacao em uma segunda etapa, com testes, para nao quebrar o fluxo operacional.

## Texto para perfil principal do GitHub

```markdown
# Ola, eu sou [Seu Nome]

Sou diretor financeiro e construo automacoes para transformar rotinas operacionais em processos mais rapidos, confiaveis e mensuraveis.

Minha atuacao combina financas, dados e tecnologia: automacoes em Python, consultas SQL, dashboards, integracoes entre sistemas e melhoria de processos de backoffice.

Tenho foco em solucoes que geram impacto pratico:

- reducao de trabalho manual;
- padronizacao de processos financeiros;
- menor risco de erro operacional;
- mais velocidade para fechamento, analise e tomada de decisao;
- automacoes que conectam dados, sistemas e rotina real da empresa.

Aqui no GitHub publico projetos ligados a automacao financeira, analise de dados, RPA, conciliacao, dashboards e inteligencia operacional.
```

## Proxima melhoria recomendada

Criar uma branch ou copia limpa somente para portfolio, com:

- dados ficticios;
- regras anonimizadas;
- prints mascarados;
- testes basicos;
- README atual;
- historico Git sem arquivos bancarios reais.
