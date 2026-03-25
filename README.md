# 🚀 Automação e ETL do Cashtrack

Automação completa para importação, classificação e exportação de transações financeiras no Cashtrack, utilizando **Python, Selenium e regras inteligentes em YAML**.

Este projeto automatiza tarefas que normalmente seriam manuais, como:

- Importação de arquivos OFX  
- Classificação automática de gastos  
- Aplicação de regras inteligentes  
- Extração de dados para análise e BI  

---

# 📊 Visão Geral

Este projeto foi criado para **automatizar processos financeiros repetitivos**, permitindo:

- Redução do trabalho manual  
- Padronização das classificações contábeis  
- Preparação de dados para **Power BI e dashboards**  
- Integração entre automação financeira e análise de dados  

---

# ⚙️ Componentes do Sistema

| Componente | Função |
|----------|--------|
| Selenium | Automação do sistema Cashtrack |
| YAML | Regras de classificação automática |
| ETL Python | Extração e tratamento de dados |
| OFX Import | Importação de extratos bancários |
| CSV Export | Preparação de dados para análise |

---

# 🏗️ Arquitetura do Projeto

```bash
cashtrack-automation/
│
├── rpa/
│   └── selenium_cashtrack.py
│
├── etl/
│   └── etl_cashtrack.py
│
├── regras/
│   └── regras_auto.yaml
│
├── 01_EntradaOFX/
│   └── ofx/
│
├── output/
│
├── .env
└── README.md
