# SKILL — Logs e Diagnósticos

## Objetivo
Transformar falhas intermitentes em erros rastreáveis e manter uma trilha de auditoria
que responda, a qualquer momento, o que foi feito em cada execução.

## Padrão visual obrigatório

O padrão antigo de logs deve ser preservado em qualquer evolução do sistema:

- usar emojis para diferenciar início, sucesso, alerta, erro, diagnóstico e resumo;
- construir o fluxo de forma sequencial, etapa por etapa;
- exibir a mesma sequência no terminal e no arquivo TXT da execução;
- registrar cada etapa principal com início, resultado e contexto suficiente para
  entender o que ocorreu sem depender apenas dos arquivos JSONL;
- não trocar o log explicativo por uma mensagem única e resumida.

O arquivo TXT é um espelho legível do terminal. Ele complementa, mas não substitui,
`timeline.jsonl`, `audit.jsonl` e `replay_cases.jsonl`.

## Onde tudo fica

Cada execução cria `diagnostics/session_<data_hora>/`:

| Arquivo | Conteúdo |
| --- | --- |
| `audit.jsonl` | **Trilha de auditoria** — decisões e eventos de regras (recomendado para auditoria) |
| `timeline.jsonl` | Linha do tempo técnica (passos, tempos, retries) |
| `summary.json` | Resumo do lote (linhas salvas, status, tempos, regras que mais falharam) |
| `replay_cases.jsonl` | Casos para reproduzir falhas |
| `artifacts/` | Screenshots, HTML e JSON de diagnóstico |

Fora de `diagnostics/`, a pasta `aprendizado/` guarda os CSVs:
`aprendizado_ofx.csv`, `fila_sem_regra.csv`, `fila_manual_confirmado.csv`.

## Eventos de auditoria já registrados (`audit.jsonl`)

- `inicio_execucao` — arquivo OFX, total de linhas, total de regras carregadas;
- `linha_sem_regra` — txid, descrição e valor da linha que não bateu regra;
- `linha_skipped` — ENTER não recebido (SKIP ou timeout) em linha sem regra;
- `captura_classificacao_manual` — origem da captura (formulário aberto ou estado
  Livewire) e os IDs recuperados;
- `regra_aprendida_manual` — regra criada, tokens `when_all`, `set` e em quais
  arquivos foi persistida;
- `regra_manual_rejeitada` — motivo da rejeição da regra;
- `captura_incompleta` — IDs faltando na captura manual;
- `regra_invalida_sem_tipo` — regra com categoria sem tipo;
- `fim_execucao` — contadores finais do lote.

## Padrão de log por linha
- número da linha;
- txid quando disponível;
- detalhes resumidos;
- valor;
- regra encontrada;
- campos preenchidos com sucesso;
- tempo por etapa;
- status final: salvo / pendente / pulado / erro.

## Quando houver falha
Registrar (em `log` + `timeline.jsonl` + evidências):
- etapa;
- seletor usado;
- texto procurado;
- texto encontrado;
- tentativas realizadas;
- exceção resumida;
- caminhos de screenshot / html / json de diagnóstico.

## Como usar em auditoria
Para responder "por que a linha X não foi classificada?":
1. procurar `linha_sem_regra` com o txid em `audit.jsonl`;
2. seguir o `captura_classificacao_manual` e o `regra_aprendida_manual` (ou
   `regra_manual_rejeitada`);
3. conferir o CSV `fila_sem_regra.csv` / `fila_manual_confirmado.csv` em `aprendizado/`.

## Regra de ouro
Nenhuma correção é válida sem log objetivo. Toda mudança de comportamento deve
registrar o motivo e o resultado.
