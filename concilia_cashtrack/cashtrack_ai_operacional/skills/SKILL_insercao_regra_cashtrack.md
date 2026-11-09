# SKILL — Inserção de Regra no Cashtrack

## Objetivo
Inserir uma regra nova de classificação YAML de forma confiável, para que ela passe a
classificar lançamentos no Cashtrack sem quebrar a base de regras existente.

## 1. O que o sistema realmente carrega

O RPA carrega **apenas 2 arquivos** de regras (definidos no `.env`):

| Variável | Arquivo | Papel |
| --- | --- | --- |
| `CASH_RULES_YAML` | `Regras/regras_auto.yaml` | Base principal de regras |
| `CASH_RULES_APRENDIDAS_YAML` | `Regras/regras_aprendidas_auto.yaml` | Regras aprendidas |

> **Importante:** `Regras/regras_manual.yaml` **não é lido em lugar nenhum** do código.
> Inserir regras novas nesse arquivo não produz nenhum efeito.

Ordem de carregamento no código: `aprendidas + auto`
(`selenium_cashtrack_v5.py`, função `processar_conciliacao_ofx`).

## 2. Jeito recomendado — aprendizado automático (preencher → Salvar)

Fluxo, linha por linha, quando a linha fica sem regra:

```text
Linha sem regra
   │
   ▼
Preenche na tela: Tipo → Categoria → Fornecedor → Forma → Centro
   │
   ▼
Clica em Salvar no Cashtrack  (o formulário fecha)
   │
   ▼
O RPA DETECTA sozinho (sem ENTER): monitora o estado Livewire e percebe
que a linha foi salva quando o formulário fecha
   │
   ▼
Captura dos IDs: tenta o formulário aberto (DOM) e, se faltar campo,
usa o estado Livewire persistido depois do Salvar
   │
   ▼
Valida: os 5 campos obrigatórios + tokens úteis no texto
   │
   ▼
Gera a regra (id AUTO_LEARN_*), grava em regras_aprendidas_auto.yaml
e regras_auto.yaml, e já fica ativa em memória na mesma execução
```

### Como os tokens da regra aprendida são escolhidos

O `when_all` da regra nova é ancorado no **nome do fornecedor** selecionado na tela
(o rótulo capturado em `fornecedor_texto`), e não em palavras genéricas do processo:

- fornecedor `GT PEÇAS` → `when_all: [GT, PECAS]`;
- fornecedor `CENTRO OESTE PEÇAS` → `when_all: [CENTRO, OESTE, PECAS]`;
- fornecedor `AILTON PRODUTOS` → `when_all: [AILTON, PRODUTOS]`;
- fornecedor `CIGANO` → `when_all: [CIGANO]`.

Se o rótulo do fornecedor não aparecer na descrição, a regra **não é salva** (evita
criar regras genéricas do tipo `[PECAS]`). Sem rótulo disponível, o fallback usa os
tokens mais específicos da descrição e recusa token genérico isolado.

> Padrão de peças: `[NOME, PECAS]` (ex.: `GT` + `PECAS`). Nunca salvar `[PECAS]` sozinho.


### De onde vêm os IDs (importante)

O id da seleção **não aparece na tela normal** (o VSComp mostra só o texto).
Ele vive no estado Livewire do componente `ofx-review` enquanto o formulário
está aberto, em campos como:

- `snapshot_data.tipogasto` / `bulkTipogasto`
- `snapshot_data.categoriaGasto`
- `snapshot_data.fornecedor` / `bulkFornecedor`
- `snapshot_data.centro` / `bulkCentro`
- `snapshot_data.formaPagamento`

> **Cuidado com timing:** quando você clica em **Salvar**, o Cashtrack **reseta
> esses campos para `null`**. Por isso o RPA captura o estado Livewire **antes**
> do Salvar (enquanto o formulário está aberto), a cada poll. Como fallback
> pós-salvar, ele também lê `readyTransactions` (a transação salva aparece lá
> com `tipogasto`, `formapagamento`, `fornecedor_id`, `centro_id`).

Por que essa ordem importa:
- **Não é preciso ENTER no terminal.** Enquanto você preenche e clica em Salvar no
  navegador, o terminal perde o foco — o ENTER não chegaria no `input()`. Por isso o
  RPA monitora o navegador e detecta o Salvar sozinho.
- Se o formulário ainda estiver aberto, os IDs são lidos direto da tela.
- Se você já **Salvou** (formulário fechado), o código lê os IDs do estado Livewire
  persistido no navegador — não perde a informação.
- Se digitar `SKIP` no terminal, a linha é pulada (fica pendente).

## 3. Jeito manual — editar `Regras/regras_auto.yaml`

> **ATENÇÃO — erro que quebra tudo:** o arquivo `regras_auto.yaml` termina com um bloco
> `meta:`. **Nunca** insira uma regra nova **depois** do bloco `meta:`. Isso quebra o
> `yaml.safe_load` e a automação para de funcionar **com todas as regras em silêncio**
> (o erro é engolido e o sistema trata como "0 regras").

### Checklist da regra manual

1. Inserir **antes do bloco `meta:`**, no nível de coluna 0, junto das outras regras.
2. `id` único, não usado em outra regra.
3. `when_all` com tokens:
   - maiúsculos e sem acento;
   - com 3 ou mais letras;
   - presentes na **descrição limpa** da movimentação;
   - **não** use stopwords (`PIX`, `PAGTO`, `ADIANTAMENTO`, `SEMANAL`, `PARC`, CNPJ...),
     elas são removidas na limpeza e o token nunca vai bater.
4. `set` com os **5 campos obrigatórios**:
   - `tipo_id` (1 = Estrutura, 2 = Venda, 3 = Impostos, 4 = Pessoal)
   - `categoria_id`
   - `fornecedor_id`
   - `centro_id`
   - `forma_pagamento` (1 = PIX, 2 = Boleto, 3 = Cartão, ...)
5. Não criar regra duplicada: se os mesmos tokens já existem, a regra com `stats.n`
   maior vence no matching.
6. Após editar, validar o YAML (comando abaixo).

### Exemplo

```yaml
rules:
  - id: R324
    when_all:
      - FORNECEDOR_X
      - MANUTENCAO
    set:
      tipo_id: '1'
      categoria_id: '130950'
      fornecedor_id: '15338'
      centro_id: '1626'
      forma_pagamento: '1'
    stats:
      n: 1
    exemplo_detalhes: FORNECEDOR X MANUTENCAO - PIX
meta:
  ...
```

## 4. Validação após inserir

```bash
# 1. O arquivo está íntegro? (esperado: "OK <N> regras")
python -c "import yaml; d=yaml.safe_load(open(r'Regras\regras_auto.yaml',encoding='utf-8')); print('OK', len(d.get('rules') or []), 'regras')"

# 2. A regra bate com uma descrição? (esperado: print da regra escolhida)
python -c "import sys; sys.path.insert(0,'.'); from engine_regras.matcher_regras import carregar_yaml_regras, match_regra; r=match_regra('FORNECEDOR X MANUTENCAO - PIX', carregar_yaml_regras(r'Regras\regras_auto.yaml')); print(r and r.get('id'))"
```

Se o primeiro comando der `ParserError`, há regra fora de lugar (provável: depois de `meta:`).

## 5. Erros comuns ao inserir regra nova

| Sintoma | Causa provável |
| --- | --- |
| "Nenhuma regra bateu" | Token não existe na descrição limpa, é stopword, tem <3 letras ou acento |
| Todas as regras pararam de funcionar | Regra inserida depois do bloco `meta:` (YAML quebrou) |
| Regra criada mas nunca usada | Inserida em `regras_manual.yaml` (não é carregado) |
| Linha preenchida e salva, mas nada acontece | Versão antiga exigia ENTER que não chegava; **corrigido** com detecção automática via Livewire |
| "regra_invalida_sem_tipo" | `set` com `categoria_id` sem `tipo_id` |
