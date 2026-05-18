# SPEC 008 - Unificar leitura operacional, risco e AR

## Problema atual
O dashboard principal ja saiu do modelo baseado em CSV e precisa ficar totalmente consistente com a fonte viva do PostgreSQL.
Ainda havia risco de:
- usar placa incompleta;
- contar OS em aberto por linha repetida;
- mostrar ticket por placa sem cobertura real;
- misturar visao de grupo, cliente e periodo sem clareza;
- deixar filtros e legendas pouco intuitivos para o usuario.

## Impacto no negocio
- leitura gerencial fica incoerente;
- indicadores de grupo podem ser interpretados errado;
- risco operacional perde credibilidade;
- ticket por placa fica inflado ou vazio sem justificativa;
- o painel deixa de ser util como apoio de decisao diaria.

## Escopo
### Entra
- usar PostgreSQL ao vivo como fonte principal do dashboard;
- filtrar por periodo livre em `dd/mm/aaaa`;
- permitir `Todos os grupos` no dropdown de grupo em foco;
- tratar cliente, situacao da OS e cobertura de placa com nomes claros;
- extrair placa de `placa_os` e, quando faltar, de `informacoescomplementares`;
- deduplicar OS abertas por `codordemservico` antes de somar;
- calcular ticket por placa com base em OS que realmente possuem placa valida;
- exibir risco total como `OS em aberto + inadimplencia vencida`;
- mostrar risco percentual sobre o faturamento do periodo;
- manter graficos de diario, semanal e mensal com rotulos em portugues.

### Nao entra
- troca de credenciais ou estrutura de conexao fora do `db.py`;
- retorno ao uso de CSV como fonte principal;
- redesign completo fora do painel gerencial;
- misturar faturamento fiscal como KPI principal do dashboard operacional.

## Fonte de dados
- `dbo.vw_dashboard_faturamento_os`
- `dbo.ordemservico`
- `dbo.contareceber`
- `db.py`
- `queries_data7.py`

## Regra de negocio
1. O dashboard operacional deve refletir a base viva do PostgreSQL.
2. OS em aberto devem ser contadas por ordem unica, nao por linha repetida.
3. Ticket por placa so deve aparecer quando houver OS validas com placa.
4. `Todos os grupos` deve funcionar como visao consolidada.
5. Periodo deve ser escolhido manualmente pelo usuario em formato brasileiro.
6. Risco total deve ser explicado como atalho de atencao, nao como faturamento.

## Criterio de pronto
- o dashboard abre no periodo escolhido sem depender de CSV;
- o grupo em foco altera os KPIs centrais corretamente;
- ticket por placa deixa de retornar `N/D` quando ha cobertura valida;
- OS abertas e valor em aberto nao ficam inflados por duplicidade;
- o risco total e o percentual sobre faturamento ficam visiveis e coerentes;
- os graficos ficam legiveis em portugues e com tooltips completos.

## Evidencia de validacao
- teste do Streamlit abrindo sem erro;
- validacao de sintaxe do arquivo;
- conferencia manual do periodo e do grupo em foco;
- comparacao de OS em aberto por ordem unica.

## Arquivos impactados
- `dashboard_os/app_dashboard_os_v5_estavel.py`
- `dashboard_os/app_dashboard_os_v5_240326.py`
- `dashboard_os/app_dashboard_os_v5_ajustado_auto_csv.py`
- `db.py`
- `queries_data7.py`
- `analise_os_sem_placa.py`
- `export_base_faturamento.py`

## Riscos tecnicos
- placa vir vazia em parte das OS e precisar de extracao do texto;
- duplicidade de OS abertas inflar total se a deduplicacao falhar;
- filtros com nomes pouco claros confundirem o usuario;
- graficos muito carregados prejudicarem a leitura executiva;
- cobertura de placa variar conforme o periodo selecionado.

## Status
em_execucao
