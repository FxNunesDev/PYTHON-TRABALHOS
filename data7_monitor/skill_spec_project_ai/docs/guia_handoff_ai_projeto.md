# Guia de Handoff da IA - data7_monitor

Este documento resume o estado atual do projeto e serve como passo a passo para qualquer IA continuar o trabalho sem depender do historico da conversa.

## 1. Objetivo do projeto
O projeto `data7_monitor` existe para consolidar:
- leitura operacional de OS;
- leitura financeira por nota quando necessario;
- analise de inadimplencia e OS em aberto;
- dashboards gerenciais em tempo real;
- validacao de qualidade dos dados.

## 2. Fonte oficial e regra principal
- A fonte principal do dashboard agora e o PostgreSQL.
- CSV nao deve ser a fonte principal do painel operacional.
- O dashboard principal deve trabalhar com dados ao vivo sempre que possivel.
- Faturamento operacional nao deve ser tratado como faturamento fiscal sem deixar isso explcito.

## 3. Estado atual do dashboard OS
Arquivo principal:
- `dashboard_os/app_dashboard_os_v5_estavel.py`

Estado atual:
- usa PostgreSQL ao vivo;
- filtra por periodo livre em `dd/mm/aaaa`;
- abre com `Todos os grupos` disponivel;
- possui `Grupo em foco` e `Cliente em foco`;
- extrai placa de `placa_os` e de `informacoescomplementares`;
- deduplica OS abertas por `codordemservico`;
- calcula ticket por placa com base em OS validas com placa;
- mostra risco total como `OS em aberto + inadimplencia vencida`;
- usa graficos de diario, semanal e mensal em portugues;
- nao depende mais de CSV no fluxo principal.

## 4. Regras fixas do dashboard
1. Periodo deve ser informado em formato brasileiro.
2. Grupo em foco deve aceitar `Todos os grupos`.
3. Ticket por placa so aparece quando houver cobertura real.
4. OS em aberto devem ser contadas por ordem unica.
5. Risco total deve ser explicado como atencao operacional, nao como faturamento.
6. Filtros precisam ser claros para usuario leigo.
7. Graficos devem mostrar tooltip completo e rotulos em portugues.

## 5. Significado dos indicadores atuais
### Faturamento do grupo
Soma operacional da base do periodo para o grupo em foco.

### Ticket medio por OS
Faturamento dividido pela quantidade de OS do grupo no periodo.

### Ticket medio por placa
Faturamento dividido pela quantidade de OS validas com placa no periodo.

### OS em aberto
Quantidade de OS unicas que ainda nao foram encerradas/faturadas ou estao sem valor faturado valido.

### Valor em aberto
Soma do valor das OS em aberto, deduplicada por ordem.

### Inadimplencia
Soma dos titulos vencidos em aberto na base de contas a receber.

### Risco total
`valor_os_abertas + valor_inadimplencia`

### Risco percentual
`risco_total / faturamento_total * 100`

## 6. Como a placa e calculada
Regra atual:
- usar `placa_os` quando houver valor valido;
- se `placa_os` vier vazia, extrair a placa de `informacoescomplementares`;
- ignorar `000000`, vazio, `SEM_PLACA`, `NÃO INFORMADO`.

## 7. Como a OS em aberto deve ser tratada
- uma OS pode aparecer em varias linhas;
- para somar OS em aberto, deduplicar por `codordemservico`;
- o valor em aberto deve seguir a mesma deduplicacao;
- o numero exibido nao deve ser a contagem de linhas brutas.

## 8. Como os graficos funcionam
### Grafico diario
- barra para faturamento do dia;
- linha para ticket medio;
- tooltip mostra data, faturamento, quantidade de OS e cobertura de placa.

### Fechamento semanal
- intervalo no formato brasileiro, por exemplo `13/04 a 19/04`;
- barra de faturamento;
- linha de ticket medio.

### Fechamento mensal
- barras separadas para `Servico` e `Produto`;
- total do mes deve ficar visivel na leitura do grafico.

## 9. Filtros da tela
Ordem atual:
1. data inicial
2. data final
3. grupo em foco
4. cliente em foco
5. situacao da OS
6. cobertura de placa
7. base do ticket

Observacao:
- `Situacao da OS` representa a situacao operacional da ordem.
- `Cobertura de placa` representa se existe ou nao placa valida na OS.

## 10. Arquivos principais relacionados
- `dashboard_os/app_dashboard_os_v5_estavel.py`
- `db.py`
- `queries_data7.py`
- `analise_os_sem_placa.py`
- `export_base_faturamento.py`
- `export_faturamento_notas.py`

## 11. Documentacao de governanca
Arquivos relevantes:
- `docs/skills/SKILL_04_dashboard_gerencial.md`
- `docs/specs/backlog/SPEC_008_unificar_leitura_operacional_risco_e_ar.md`
- `docs/roadmap/prioridades_atuais.md`
- `docs/changelog/CHANGELOG.md`

## 12. Prioridades atuais
### Alta prioridade
- SPEC 001 - Corrigir faturamento inflado
- SPEC 002 - Corrigir datas incorretas
- SPEC 008 - Unificar leitura operacional, risco e AR

### Media prioridade
- SPEC 003 - Validar ranking de clientes
- SPEC 004 - Separar financeiro vs operacional
- SPEC 005 - Validador Data7 vs realidade

### Evolucao
- SPEC 006 - Corrigir centro de custo Cashtrack
- SPEC 007 - Evolucao controlada do YAML

## 13. Passo a passo para continuar o projeto
1. Ler este guia e confirmar o objetivo da proxima entrega.
2. Ajustar apenas o arquivo alvo da demanda.
3. Manter PostgreSQL como fonte principal.
4. Validar data e deduplicacao antes de qualquer KPI.
5. Rodar `python -m py_compile` no arquivo alterado.
6. Abrir a dashboard em modo teste para validar visual.
7. Registrar a mudanca no changelog.

## 14. O que nao fazer
- nao voltar o dashboard para CSV como fonte principal;
- nao misturar faturamento fiscal com operacional sem explicitar;
- nao mostrar ticket por placa sem cobertura valida;
- nao contar OS abertas por linha bruta;
- nao deixar filtros com nomes confusos.

## 15. Como passar o projeto para outra IA
Use este roteiro curto:

```text
Leia o guia de handoff do data7_monitor.
Objetivo atual: manter o dashboard OS com PostgreSQL ao vivo, filtro de periodo em dd/mm/aaaa, grupo em foco, placa extraida da OS, OS abertas deduplicadas e risco operacional claro.
Nao use CSV como fonte principal.
Antes de editar, confirme o arquivo alvo e depois valide com py_compile.
```

## 16. Estado resumido
O projeto esta pronto para evoluir a partir do dashboard atual, sem perder as regras ja consolidada para:
- periodo brasileiro;
- placa real da OS;
- grupo em foco com `Todos os grupos`;
- risco operacional interpretavel;
- leitura executiva por grupo.
