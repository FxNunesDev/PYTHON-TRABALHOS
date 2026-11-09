# Diagnóstico e auditoria

## 1. Princípio

Toda execução deve permitir responder, sem depender da memória de quem rodou:

- qual arquivo OFX foi usado;
- quais regras foram carregadas;
- por que uma linha foi classificada, ficou sem regra ou foi rejeitada;
- o que foi efetivamente gravado no Numera;
- o que falhou e com qual evidência.

O log textual (`.txt`) é um **espelho legível** do terminal. Ele complementa,
mas não substitui, os arquivos estruturados (`timeline.jsonl`, `audit.jsonl`,
`replay_cases.jsonl`).

## 2. Onde fica

```text
diagnostics/
└── session_<YYYYMMDD_HHMMSS>_<nome>/
    ├── execucao.txt          # espelho do terminal
    ├── timeline.jsonl        # eventos técnicos
    ├── audit.jsonl           # decisões de negócio/regra
    ├── replay_cases.jsonl    # casos reproduzíveis
    ├── summary.json          # resumo final
    └── <nome>.json           # dumps avulsos de diag.salvar_json()
```

O nome do fluxo ativo é `ofx_numera`; o legado usava outras pastas e também
`artifacts/` (screenshots/HTML).

## 3. Quem grava o quê

| Origem | Arquivo | Conteúdo |
| --- | --- | --- |
| `Diagnostico.log` | `execucao.txt` | mensagem com timestamp |
| `Diagnostico.evento` | `timeline.jsonl` | `{ts, tipo, ...dados}` |
| `Diagnostico.auditoria` | `audit.jsonl` | `{ts, evento, dados}` |
| `Diagnostico.replay` | `replay_cases.jsonl` | caso para reproduzir |
| `Diagnostico.salvar_summary` | `summary.json` | resumo do lote |

## 4. Eventos principais (fluxo ativo)

Auditoria:
- `inicio_execucao` — comando, argumentos;
- `regras_carregadas` — total e arquivos;
- `regra_aplicada` — `rule_id`, `when_all`, campos, linhas, aliases/gatilhos;
- `linha_sem_regra` — linha, descrição, candidatas;
- `linha_invalida` — motivo (sem categoria, campo inexistente);
- `transferencia_pulada`;
- `bulk_classify_erro`;
- `fim_execucao` — resumo.

Timeline:
- `ofx_bruto`, `ofx_tratado` — caminhos;
- `sessao_aberta`;
- `ofx_preview`, `ofx_store`, `ofx_status`;
- `conciliador_pagina`, `conciliador_indisponivel`;
- `pendentes_via_transactions`;
- `a_pagar_propostas`;
- `bulk_classify`, `classificacao_plano`, `classificacao_aplicada`;
- `correcao_plano`, `correcao_aplicada`, `correcao_erro`;
- `retirada_socios_renomeada`;
- `erro`, `erro_inesperado`.

Replay:
- linhas sem regra com candidatas (`candidatos_para`);
- linhas inválidas com campos e motivo;
- erros de `bulk-classify`.

## 5. Como investigar uma linha

1. Procure o `id`/`txid` em `audit.jsonl` (`linha_sem_regra` ou
   `linha_invalida`).
2. Veja as candidatas: `tem [...]`, `falta [...]` — indica o token que impediu
   o match.
3. Confira em `timeline.jsonl` o `texto_match`, o alias e se a linha foi pulada
   como transferência/receita.
4. Em `replay_cases.jsonl`, reproduza o caso com `match_regra` ou
   `match_regra_inteligente`.
5. Se houve erro de gravação, veja `bulk_classify_erro` (payload e motivo).
6. Confira `summary.json` para o panorama do lote.

## 6. Como investigar “por que não classificou”

Ordem de suspeita:

1. **Texto**: a descrição limpa não contém o token da regra.
2. **Stopword/documento**: o token usado é removido pela limpeza.
3. **Regra depois de `meta:`**: YAML quebrado, 0 regras carregadas.
4. **ID inexistente**: `linha_invalida` com “campo X não existe no Numera”.
5. **Regra sem `category_id`**: `invalidas`.
6. **Transferência**: pulada por regra de negócio.
7. **Receita**: removida de `listar_pendentes`.
8. **Match inteligente**: se `--rigoroso`, só casa com todos os tokens.

## 7. Como investigar importação

1. `ofx_preview` mostra `new_count`, `duplicate_count`, `tirados_de_vez_count`,
   `bank_mismatch`, `period`.
2. Se `new_count == 0` e sem `--permitir-duplicados`, nada é enviado
   (`status=sem_novos`).
3. `ofx_store` traz o `batch_id`.
4. `ofx_status` acompanha `done|failed`; falha levanta `NumeraErro`.

## 8. Padrão de log no terminal

Manter emojis e a sequência etapa por etapa:

- `🧰 [1/5] PREPARAÇÃO`
- `🔐 [2/5] SESSÃO NUMERA`
- `📥 [3/5] IMPORTAÇÃO OFX`
- `🤝 [3.5/5] CASAMENTO 'A PAGAR'`
- `🗓️ [3.8/5] RETIRADA SOCIOS`
- `🧠 [4/5] CLASSIFICAÇÃO`
- `📋 [5/5] RESUMO`

Cada etapa deve informar início, andamento, sucesso/alerta/erro e caminho do
diagnóstico. Não substituir por uma única mensagem resumida.

## 9. Limites

- `diagnostics/` contém dados financeiros reais: não publicar.
- O log não prova que a gravação no Numera teve o efeito esperado; para isso,
  confirme via API (`/conciliador`, `/transactions`) ou tela.
- Não existe retenção automática; pastas antigas podem ser numerosas.
