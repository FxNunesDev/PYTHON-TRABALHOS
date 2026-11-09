# Ambiente e execução

## 1. Pré-requisitos

- Python 3.13 (o repositório foi usado com 3.13.2).
- Playwright + navegador Chromium instalado.
- Acesso à conta Numera/CashTrack e à conta bancária alvo.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install
```

> `requirements.txt` lista `playwright`, `python-dotenv`, `pyyaml`, `pandas`,
> `openpyxl` **sem versões fixas**. O fluxo legado Selenium não funcionará sem
> instalar `selenium` e o driver correspondente.

## 2. Configuração (`.env`)

O projeto lê `.env` na raiz e em `rpa/.env`, **sem sobrescrever** variáveis já
definidas (`load_dotenv(..., override=False)`). Nenhum `.env` é versionado.

### Variáveis do fluxo ativo

| Variável | Obrigatória | Papel |
| --- | --- | --- |
| `NUMERA_URL` | recomendada | URL base (default no código: `https://www.cashtrack.com.br`) |
| `CASHTRACK_USUARIO` | sim (ou fallback) | login |
| `CASHTRACK_SENHA` | sim (ou fallback) | senha |
| `CASHTRACK_PERFIL_PLAYWRIGHT` | recomendada | perfil persistente (default `.perfis_playwright/cashtrack`) |
| `NUMERA_HEADLESS` | não | `true` por padrão |
| `NUMERA_BANCO_ID` | alternativa | `bank_account_id` direto |
| `CASH_BANCO` | alternativa | nome da conta para resolver o ID |
| `CASH_BANCO_ID` | alternativa | fallback de ID |
| `CASH_RULES_YAML` | sim | base principal de regras |
| `CASH_RULES_APRENDIDAS_YAML` | sim | regras aprendidas |

Fallbacks de login aceitos: `CASH_EMAIL` e `CASH_SENHA`.
Fallbacks de URL: `CASHTRACK_URL`.
Fallbacks de usuário/senha: `NUMERA_USUARIO` / `NUMERA_SENHA`.

### Variáveis legadas (Selenium)

`CASH_DO_IMPORT_OFX`, `CASH_USE_YAML_RULES`, `CASH_MAX_LINHAS`,
`CASH_AUTO_SALVAR`, `CASH_KEEP_BROWSER_OPEN`,
`CASH_AUTO_APRENDER_PENDENTES`, `CASH_AUTO_APRENDER_PENDENTES_TIMEOUT`,
`CASH_FAST_MODE`, `CASH_FIELD_SELECT_TIMEOUT`, `CASH_FIELD_SELECT_RETRIES`,
`CASH_POST_SAVE_PAUSE`, `EDGE_DRIVER_PATH`.

Elas aparecem em `example.env`, mas **não são usadas pelo fluxo ativo**.

> **Domínio oficial:** `https://www.cashtrack.com.br`. O host antigo
> `os.numera.co` redireciona para o domínio atual; o código adota a origem
> canônica após o login. Ainda assim, defina `NUMERA_URL` explicitamente no
> `.env` para evitar dependência de redirect.

## 3. Comandos

### Fluxo real

```powershell
# SICOOB WAGNER: importa OFX + classifica + corrige texto
python rpa/playwright_cashtrack.py

# SICOOB NERO: só classifica o que já está no conciliador
python rpa/playwright_cashtrack_nero.py

# módulo direto (equivalente, sem defaults dos wrappers)
python -m src.cashtrack.conciliar_ofx_numera --aplicar
```

### Leitura e simulação

```powershell
# login + lista bancos/pendentes (não altera)
python -m src.cashtrack.conciliar_ofx_numera --somente-diagnostico --mostrar-navegador

# prévia do OFX + plano (não grava)
python -m src.cashtrack.conciliar_ofx_numera --dry-run

# importar sem classificar
python -m src.cashtrack.conciliar_ofx_numera --sem-classificar

# classificar o que já está pendente, sem importar
python -m src.cashtrack.conciliar_ofx_numera --pular-importacao --aplicar
```

### Correção de texto

```powershell
# mês atual
python -m src.cashtrack.conciliar_ofx_numera --pular-importacao --sem-classificar ^
    --corrigir-texto

# intervalo específico
python -m src.cashtrack.conciliar_ofx_numera --pular-importacao --sem-classificar ^
    --corrigir-texto --periodo "range:2026-09-16:2026-09-16"
```

### Mapa de IDs

```powershell
python -m src.cashtrack.conciliar_ofx_numera --construir-mapa --periodos 2026-09 2026-08
```

### Rotinas auxiliares

```powershell
python scripts\conciliar_a_pagar_numera.py --periodo 2026-09
python scripts\aprender_da_conciliacao.py
python scripts\auditar_salarios_numera.py
```

## 4. Flags do CLI principal

| Flag | Efeito |
| --- | --- |
| `--arquivo` | OFX específico |
| `--banco` / `--banco-id` | conta bancária |
| `--card` | card do conciliador (default `todos`) |
| `--regras` | lista de YAMLs |
| `--per-page` | paginação (default 200) |
| `--timeout` | timeout da importação |
| `--aplicar` | aplica classificação |
| `--sem-classificar` | importa sem classificar |
| `--pular-importacao` | não importa |
| `--sem-a-pagar` | não casa títulos |
| `--a-pagar-fechar-restante` | `close_remainder=true` |
| `--sem-retirada-socios` | não trata retirada |
| `--dia-lote` | âncora do fim de semana (`DD-MM-YYYY`) |
| `--somente-diagnostico` | só leitura |
| `--dry-run` | simulação |
| `--permitir-duplicados` | sobe mesmo com duplicados |
| `--trazer-tirados` | retoma “tirados de vez” |
| `--nao-tratar` | não limpa o OFX |
| `--corrigir-texto` | corrige descrição |
| `--periodo` | `YYYY-MM` ou `range:...` |
| `--mapa` | JSON do de/para |
| `--construir-mapa` | gera o de/para |
| `--periodos` | amostra do mapa |
| `--mapa-min-votos` | mínimo de votos |
| `--mostrar-navegador` | janela visível |
| `--silencioso` | reduz log por linha |
| `--rigoroso` | desliga match inteligente |

## 5. Validação mínima

```powershell
# 1) Sintaxe
python -m py_compile src\numera\sessao_numera.py src\numera\importar_ofx.py ^
    src\numera\classificador_numera.py src\numera\corrigir_texto.py ^
    src\cashtrack\conciliar_ofx_numera.py engine_regras\tratador_ofx.py ^
    engine_regras\matcher_regras.py engine_regras\normalizacao.py

# 2) YAML
python -c "import yaml; d=yaml.safe_load(open(r'Regras\regras_auto.yaml',encoding='utf-8')); print('OK', len(d.get('rules') or []), 'regras')"

# 3) Matching pontual (exemplo)
python -c "import sys; sys.path.insert(0,'.'); from engine_regras.matcher_regras import carregar_yaml_regras, match_regra; r=match_regra('TESTE', carregar_yaml_regras(r'Regras\regras_auto.yaml')); print(r and r.get('id'))"
```

`py_compile` só prova que compila. Não prova comportamento nem integração real.
Não existe suíte de testes configurada.

## 6. Segurança operacional

- Rodar `--somente-diagnostico`/`--dry-run` antes de `--aplicar`.
- `--aplicar` grava no sistema financeiro: exige autorização.
- Não logar credenciais, cookies ou conteúdo de `.env`.
- Não copiar `.perfis_playwright/`.
- Não versionar `*.ofx`, `*.csv`, `diagnostics/`, `03_Saidas/`.
- Em caso de classificação indevida, `POST /transactions/desfazer-conciliacao`
  devolve a linha para “A conciliar”.
