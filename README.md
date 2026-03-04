🚀 Cashtrack Automation & ETL

Automação completa para importação, classificação e exportação de transações financeiras no Cashtrack, utilizando Python, Selenium e regras inteligentes em YAML.

O projeto automatiza tarefas que normalmente seriam manuais no sistema financeiro, como:

Importação de arquivos OFX

Classificação automática de gastos

Aplicação de regras inteligentes

Extração de dados financeiros para análise e BI

📊 Visão Geral

Este projeto foi criado para automatizar processos financeiros repetitivos, permitindo:

Reduzir trabalho manual

Padronizar classificações contábeis

Preparar dados para Power BI / dashboards

Integrar automação financeira com análise de dados

Principais componentes:

Componente	Função
Selenium	Automação do sistema Cashtrack
YAML Rules	Classificação automática de despesas
ETL Python	Extração de dados financeiros
OFX Import	Importação automática de extratos bancários
CSV Export	Preparação para análise
⚙️ Arquitetura do Projeto
cashtrack-automation
│
├── rpa
│   └── selenium_cashtrack.py
│
├── etl
│   └── etl_cashtrack.py
│
├── regras
│   └── regras_auto.yaml
│
├── 01_EntradaOFX
│   └── ofx
│
├── output
│
├── .env
└── README.md
🧠 Automação Selenium

O script Selenium automatiza:

1️⃣ Login no Cashtrack
2️⃣ Importação de OFX
3️⃣ Leitura das transações
4️⃣ Aplicação de regras YAML
5️⃣ Preenchimento automático dos campos
6️⃣ Salvamento da classificação

O fluxo automatizado inclui:

OFX -> Cashtrack -> Classificação automática -> Banco de dados

Arquivo principal:

selenium_cashtrack.py

Baseado no código:

selenium_cashtrack_patched2

📦 ETL de Dados

O módulo ETL extrai receitas e gastos diretamente da API do Cashtrack, gerando arquivos prontos para análise.

Funções principais:

Paginação automática da API

Download completo dos dados

Conversão para DataFrame

Exportação para CSV

Arquivos gerados:

cashtrack_receitas.csv
cashtrack_gastos.csv

Trecho do processo ETL:

etl_cashtrack

🧾 Regras Inteligentes (YAML)

O sistema permite classificação automática de despesas usando regras.

Exemplo:

rules:
  - id: R005
    when_all: ["STG", "PECAS"]
    set:
      tipo_id: "2"
      categoria_id: "130946"
      fornecedor_id: "12365"
      centro_id: "1624"
      forma_pagamento: "1"

Funcionamento:

Texto da transação -> Match de palavras -> Aplicação da regra

Isso permite automatizar centenas de lançamentos automaticamente.

🔑 Configuração (.env)

Exemplo de arquivo .env:

CASH_EMAIL=seuemail
CASH_SENHA=suasenha

EDGE_DRIVER_PATH=C:\drivers_edge\msedgedriver.exe

CASH_RULES_YAML=regras/regras_auto.yaml
CASH_USE_YAML_RULES=true

CASH_MAX_LINHAS=20

CASH_DO_IMPORT_OFX=true
CASH_BANCO=SICOOB WAGNER
📥 Instalação
1️⃣ Clonar o repositório
git clone https://github.com/seuusuario/cashtrack-automation.git
2️⃣ Criar ambiente virtual
python -m venv .venv
3️⃣ Ativar ambiente

Windows

.venv\Scripts\activate

Linux / Mac

source .venv/bin/activate
4️⃣ Instalar dependências
pip install selenium python-dotenv pandas pyyaml requests
▶️ Execução
Automação Selenium
python selenium_cashtrack.py

Fluxo executado:

Login → Import OFX → Classificação automática → Salvar lançamentos
ETL de Dados
python etl_cashtrack.py

Resultado:

output/
   cashtrack_receitas.csv
   cashtrack_gastos.csv
📊 Integração com BI

Os CSV gerados podem ser usados diretamente em:

Power BI

Excel

Python Analytics

Dashboards financeiros

🛠 Roadmap

Planejamento futuro do projeto:

 Interface Web para configuração de regras

 API para integração com ERP

 Machine Learning para classificação automática

 Deploy em servidor

 Dashboard financeiro automático

🤝 Contribuição

Contribuições são bem-vindas.

Processo:

Fork
Branch
Pull Request
📄 Licença

MIT License

👨‍💻 Autor

Felipe

Diretor Financeiro | Automação de processos | Data & AI

💡 Este projeto foi desenvolvido para automatizar rotinas financeiras e reduzir trabalho manual em processos contábeis.

⭐ Se esse projeto foi útil, considere dar uma estrela no repositório.
