# Cashtrack IA Operacional

> **Documentação histórica (fase Livewire/Selenium).**
> O fluxo ativo hoje é o **Numera OS** via API JSON, documentado em
> `../docs/INDICE_PROJETO.md`. As specs/skills desta pasta descrevem o
> comportamento da automação de tela antiga (dropdowns, Salvar, captura via
> Livewire) e não devem ser usadas como fonte de verdade do fluxo atual.
> Os arquivos Selenium citados aqui foram movidos para
> `../_backup/legado_20261109/`.
> Mantidas por histórico e por ainda explicarem o matching YAML e a política de
> regras.

Estrutura profissional para usar **spec-driven + skills** no projeto Cashtrack.

## Objetivo
Padronizar como a IA deve entender, corrigir e evoluir o projeto de conciliação OFX do Cashtrack.

## O que tem aqui
- `specs/`: definição do funcionamento esperado do projeto
- `skills/`: padrões reutilizáveis de execução
- `prompts/`: modelos de prompt para usar com IA
- `scripts/`: utilitários Python para carregar contexto
- `exemplos/`: exemplos práticos de uso

### Skills disponíveis
| Skill | Quando usar |
| --- | --- |
| `SKILL_yaml_classificacao_cashtrack.md` | Entender o matching por YAML |
| `SKILL_insercao_regra_cashtrack.md` | Inserir regra nova (automática ou manual) |
| `SKILL_validacao_pre_salvar.md` | Validar antes de salvar |
| `SKILL_debug_dropdown_cashtrack.md` | Depurar falhas de dropdown |
| `SKILL_logs_diagnosticos.md` | Padrão de logs e onde ficam as evidências |
| `SKILL_limpeza_detalhes_cashtrack.md` | Limpeza do campo Detalhes |

## Como usar na prática

### Modo 1 — Manual
1. Abra os arquivos `.md`
2. Copie a `SPEC` e as `SKILLS` relevantes
3. Cole na conversa com a IA
4. Faça a tarefa desejada

Exemplo:
- `specs/SPEC_cashtrack_fluxo_ofx.md`
- `skills/SKILL_debug_dropdown_cashtrack.md`
- `skills/SKILL_validacao_pre_salvar.md`

### Modo 2 — Semi-automático com Python
Use:
```python
from scripts.context_loader import montar_contexto

texto = montar_contexto(
    spec_names=["SPEC_cashtrack_fluxo_ofx.md"],
    skill_names=[
        "SKILL_debug_dropdown_cashtrack.md",
        "SKILL_validacao_pre_salvar.md"
    ],
    objetivo="Corrigir falha de seleção de centro de custo antes do salvar."
)

print(texto)
```

### Modo 3 — Integrado ao projeto
Copie a pasta `scripts/` para dentro do projeto `concilia_cashtrack` e passe a usar o contexto carregado antes de pedir:
- correção de código
- revisão de lógica
- geração de novas funções
- análise de falhas

## Onde encaixar no seu projeto
Sugestão:
```text
concilia_cashtrack/
├── rpa/
├── engine_regras/
├── Regras/
├── ia_operacional/
│   ├── specs/
│   ├── skills/
│   ├── prompts/
│   └── scripts/
```

## Fluxo recomendado
1. **Escolher a demanda**
   - exemplo: corrigir dropdown do centro de custo

2. **Escolher a SPEC**
   - comportamento esperado do sistema

3. **Escolher as SKILLS**
   - método de correção e validação

4. **Gerar o contexto**
   - manualmente ou via Python

5. **Pedir a tarefa para a IA**
   - com base nesse contexto

## Ganho esperado
- menos retrabalho
- menos respostas genéricas
- mais precisão na correção
- mais consistência entre conversas
- documentação do projeto viva

## Regra de ouro
A `SPEC` diz **o que é correto**.
A `SKILL` diz **como trabalhar**.
A IA usa as duas para gerar algo mais confiável.
