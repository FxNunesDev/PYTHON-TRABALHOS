# Índice do projeto — ponto de entrada para qualquer IA

> **Leia este arquivo primeiro.** Ele diz o que é verdade hoje, o que é legado e
> onde está a fonte de cada assunto. Em caso de conflito, vale o código em
> `src/numera/` + `src/cashtrack/conciliar_ofx_numera.py` e, depois, este índice.

## 1. O que é o projeto

Automação financeira em Python para **importar, limpar, classificar e conciliar
lançamentos OFX** no sistema financeiro usado pela operação (hoje **Numera OS**,
o antigo Cashtrack). O fluxo ativo fala com a **API JSON autenticada por sessão
Playwright**, não mais com a tela Livewire.

```text
OFX bruto
  → limpeza de descrições (engine_regras/tratador_ofx.py)
  → importação via API Numera (src/numera/importar_ofx.py)
  → leitura das linhas pendentes (src/numera/classificador_numera.py)
  → matching por regras YAML (engine_regras/matcher_regras.py)
  → classificação em lote (POST /conciliador/bulk-classify)
  → correção de texto, casamento "a pagar" e retirada de sócios
  → auditoria em diagnostics/session_*/
```

## 2. Regra de ouro: ativo x legado

| Camada | Situação | Onde está |
| --- | --- | --- |
| **Fluxo ativo** | Use, altere e evolua aqui | `src/numera/`, `src/cashtrack/conciliar_ofx_numera.py`, `engine_regras/` (motor), `scripts/` (rotinas auxiliares) |
| **Entradas ativas** | Pontos de execução | `rpa/playwright_cashtrack.py` (SICOOB WAGNER/OFX), `rpa/playwright_cashtrack_nero.py` (SICOOB NERO/OpenFinance) |
| **Legado** | Não usar para fluxo novo; existe por histórico | `_backup/legado_20261109/` (`rpa/selenium_cashtrack_v3/v4/v5.py`, `rpa/playwright_compat.py`, `engine_regras/coletor_aprendizado.py`, `engine_regras/regras.py`, `teste_coletor.py`) |
| **Vazio / morto** | Não referenciar | `_backup/legado_20261109/rpa/seletores.py`, `engine_regras/__init__.py`, `Regras/regras_manual.yaml` |
| **Docs antigos** | Descrevem Livewire/Selenium; use só como histórico | `cashtrack_ai_operacional/specs/`, `cashtrack_ai_operacional/skills/`, `docs/historico/ALTERACAO_*.md`, `docs/historico/concilia_cashtrack.md` |

> O `rpa/playwright_cashtrack.py` cita `selenium_cashtrack_v5` apenas no
> docstring; ele **importa** `src.cashtrack.conciliar_ofx_numera`. Não confunda
> menção textual com dependência.

## 3. Mapa da documentação

| Arquivo | Responde |
| --- | --- |
| `docs/ARQUITETURA.md` | Como o projeto está dividido, dependências e gerações |
| `docs/MODULOS.md` | Para que serve cada módulo e quais funções importam |
| `docs/FLUXOS.md` | Passo a passo de cada fluxo e a cadeia de chamadas |
| `docs/CONTRATOS_DADOS.md` | OFX, schema das regras YAML, de/para de IDs, CSVs e JSONL |
| `docs/AMBIENTE_E_EXECUCAO.md` | Variáveis de ambiente, comandos, validações e segurança |
| `docs/DIAGNOSTICO_E_AUDITORIA.md` | O que é gravado, onde e como investigar uma linha |
| `docs/ESTADO_ATUAL_E_RISCOS.md` | Pendências, inconsistências e riscos conhecidos |
| `docs/GLOSSARIO.md` | Vocabulário do domínio |
| `docs/HANDOFF_NUMERA_OFX.md` | Handoff técnico da migração para Numera |
| `docs/historico/concilia_cashtrack.md` | Dump histórico de uma sessão antiga (não usar como verdade) |
| `docs/historico/ALTERACAO_*.md` | Registros de alterações no Selenium legado (histórico) |
| `tests/README.md` | Suíte mínima (`unittest`) e como rodar |
| `_backup/legado_20261109/README.md` | Inventário do legado Selenium/Livewire |
| `Regras/politica_regras_yaml_cashtrack.md` | Política de criação de regras |
| `cashtrack_ai_operacional/` | Metodologia spec+skill da fase Livewire (histórico) |

## 4. “Onde eu mexo?”

| Quero… | Vá para |
| --- | --- |
| limpar/transformar descrição do OFX | `engine_regras/tratador_ofx.py` |
| mudar como uma regra casa tokens | `engine_regras/matcher_regras.py` e `engine_regras/normalizacao.py` |
| mudar regra de negócio da classificação | `src/numera/classificador_numera.py` |
| importar OFX de outro jeito | `src/numera/importar_ofx.py` |
| mudar login/sessão/rotas da API | `src/numera/sessao_numera.py` |
| mudar o CLI ou a ordem das etapas | `src/cashtrack/conciliar_ofx_numera.py` |
| casamento de “a pagar” | `src/numera/a_pagar.py` |
| correção do campo descrição | `src/numera/corrigir_texto.py` |
| retirada de sócios / calendário | `src/numera/fim_de_semana.py`, `src/numera/calendario_financeiro.py` |
| migrar IDs legados → Numera | `src/numera/migrar_regras.py`, `Regras/mapa_numera.json` |
| inserir regra YAML | `Regras/regras_auto.yaml` / `regras_aprendidas_auto.yaml` **antes de `meta:`** |
| rotinas de salário/vale | `scripts/` |

## 5. Hierarquia de verdade

1. **Código ativo** (`src/`, `engine_regras/`, `scripts/`).
2. **Este índice e os docs de `docs/`**.
3. `README.md` e `AGENTS.md` (regras de trabalho).
4. `docs/HANDOFF_NUMERA_OFX.md` (contratos de API observados).
5. `cashtrack_ai_operacional/` e `ALTERACAO_*.md` (**histórico**, não verdade atual).

Se código e documentação divergirem, **o código vence**; registre a divergência em
`docs/ESTADO_ATUAL_E_RISCOS.md`.

## 6. Segurança e dados

- `.env` nunca é versionado; não imprima credenciais.
- `.perfis_playwright/` contém sessão autenticada: não versionar, não copiar.
- `01_EntradaOFX/`, `02_Processado/`, `03_Saidas/`, `aprendizado/` e `diagnostics/`
  contêm dados financeiros reais: não publicar, não colar em LLM externa.
- Regras reais (`regras_auto.yaml`, `regras_aprendidas_*.yaml`, `mapa_numera.json`)
  são ignoradas pelo Git e não devem ser expostas.
- **Não escreva no Numera/Cashtrack durante leitura ou auditoria.** Escrita real
  exige `--aplicar` e autorização explícita.

## 7. Comandos que provam algo

```powershell
# Sintaxe (não prova comportamento)
python -m py_compile src\numera\sessao_numera.py src\numera\classificador_numera.py src\cashtrack\conciliar_ofx_numera.py engine_regras\tratador_ofx.py

# Integridade do YAML (esperado: "OK <N> regras")
python -c "import yaml; d=yaml.safe_load(open(r'Regras\regras_auto.yaml',encoding='utf-8')); print('OK', len(d.get('rules') or []), 'regras')"

# Diagnóstico sem escrita
python -m src.cashtrack.conciliar_ofx_numera --somente-diagnostico --mostrar-navegador

# Simulação (prévia + plano, sem gravar)
python -m src.cashtrack.conciliar_ofx_numera --dry-run
```

A suíte mínima usa `unittest` (não exige `pytest`):

```powershell
python -m unittest discover -s tests -v
```

Ela cobre normalização, matching e tratamento OFX; **não** cobre o fluxo real
contra o Numera (ver `docs/ESTADO_ATUAL_E_RISCOS.md`).

## 8. Checklist obrigatório antes/depois de editar

**Antes**
1. Identifique se o arquivo é ativo ou legado (seção 2).
2. Leia `AGENTS.md`, este índice e o doc específico do assunto.
3. Declare: arquivos, causa provável, plano curto, validação.

**Depois**
1. Rode a validação mínima (compilação + YAML quando aplicável).
2. Registre o que foi alterado e o que **não** foi verificado.
3. Se mudou regra de negócio, atualize `docs/ESTADO_ATUAL_E_RISCOS.md` e a
   documentação do fluxo afetado.
