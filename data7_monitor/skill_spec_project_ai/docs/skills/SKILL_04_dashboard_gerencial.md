# SKILL 04 - Dashboard Gerencial

## Objetivo
Montar dashboards gerenciais confiaveis para decisao, com leitura operacional em tempo real e foco em grupo, cliente e periodo.

## Entradas
- base tratada ou consulta direta ao PostgreSQL
- KPIs definidos por contexto
- grupo em foco com opcao `Todos os grupos`
- periodo livre informado em `dd/mm/aaaa`

## Saidas
- KPIs do grupo e do periodo
- graficos de faturamento, ticket, fechamento semanal e mensal
- risco operacional com OS abertas e inadimplencia
- tela executiva com leitura rapida

## Regras obrigatorias
- datas sempre no padrao brasileiro
- nao misturar visao operacional com faturamento fiscal de forma implicita
- trabalhar com PostgreSQL ao vivo quando a fonte estiver disponivel
- extrair placa da OS quando `placa_final` vier vazia
- mostrar ticket por placa apenas quando houver cobertura real suficiente
- deduplicar OS abertas antes de exibir totais e risco
- explicar risco total como `OS em aberto + inadimplencia vencida`

## Checklist
- grupo em foco altera os KPIs imediatamente
- dropdown de cliente e situacao estao claros para o usuario
- ticket por placa bate com a cobertura de placa da base
- fechamento semanal mostra intervalo brasileiro
- fechamento mensal separa servico e produto
- risco total e percentual estao visiveis e consistentes
