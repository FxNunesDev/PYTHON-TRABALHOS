# Exemplo de uso na conversa com IA

## Caso 1 — corrigir dropdown
Cole para a IA:

```md
Use como fonte de verdade:

SPEC:
- SPEC_cashtrack_fluxo_ofx.md
- SPEC_cashtrack_dropdowns.md

SKILLS:
- SKILL_debug_dropdown_cashtrack.md
- SKILL_validacao_pre_salvar.md
- SKILL_logs_diagnosticos.md

Objetivo:
Corrigir a falha em que o dropdown de centro de custo abre, não seleciona nada e mesmo assim o código salva.

Quero:
- diagnóstico da causa
- nova função pronta
- logs
- explicação didática
```

## Caso 2 — revisar função já existente
```md
Analise esta função existente com base na SPEC e nas SKILLS.
Aponte:
1. riscos
2. falso sucesso possível
3. pontos que permitem salvar sem confirmação
4. versão corrigida
```

## Caso 3 — criar função nova
```md
Crie uma função robusta para selecionar uma opção em dropdown do Cashtrack.
A função deve:
- abrir
- buscar opção
- selecionar
- confirmar valor exibido
- retornar sucesso verdadeiro apenas se a UI refletir a seleção
```
