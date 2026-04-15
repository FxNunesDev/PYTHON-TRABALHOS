# Como encaixar no projeto concilia_cashtrack

Estrutura sugerida:

```text
concilia_cashtrack/
├── rpa/
│   └── selenium_cashtrack.py
├── engine_regras/
├── Regras/
└── ia_operacional/
    ├── specs/
    ├── skills/
    ├── prompts/
    └── scripts/
```

## Fluxo de uso
1. definir a tarefa
2. selecionar 1 ou 2 specs
3. selecionar 2 a 4 skills
4. gerar contexto
5. usar a IA para:
   - corrigir função
   - revisar comportamento
   - criar teste
   - refatorar logs
