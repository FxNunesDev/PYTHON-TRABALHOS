# Prompt Mestre - data7_monitor

Use este texto quando quiser passar o projeto para outra IA de forma rapida.

```text
Voce esta no projeto data7_monitor.

Objetivo atual:
- manter o dashboard OS com PostgreSQL ao vivo;
- filtrar por periodo livre em dd/mm/aaaa;
- trabalhar com grupo em foco e opcao Todos os grupos;
- extrair placa da OS ou do texto complementar;
- deduplicar OS abertas por codordemservico;
- mostrar ticket por placa apenas quando houver cobertura valida;
- calcular risco total como OS em aberto + inadimplencia vencida;
- manter graficos e textos em portugues.

Regras fixas:
- nao usar CSV como fonte principal do dashboard;
- nao misturar faturamento operacional com fiscal sem explicitar;
- nao contar linha repetida como OS aberta;
- nao deixar ticket por placa sem cobertura real;
- sempre validar sintaxe e abrir o Streamlit em teste quando alterar a tela.

Arquivo principal:
- dashboard_os/app_dashboard_os_v5_estavel.py

Antes de editar:
- leia o guia de handoff;
- confirme o arquivo alvo;
- mantenha o padrao do projeto em db.py e .env.
```

## Quando usar
- Para resumir o contexto em outra IA.
- Para recomeçar a conversa sem perder as regras principais.
- Para pedir ajustes pequenos no dashboard sem explicar tudo de novo.
