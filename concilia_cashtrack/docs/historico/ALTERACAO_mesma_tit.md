# Alteração — remoção do marcador "MESMA TIT"

Documento de contexto para **reverter**, se necessário.
Data: 2026-09-14.

## 1. Problema

Lançamentos PIX para o mesmo titular vêm no OFX com MEMO técnico:

```xml
<MEMO>PIX EMITIDO OUTRA IF - MESMA TIT.</MEMO>
<NAME>Pagamento Pix 30.752.324 0001-47 SUILLANA ADM 3108 a 0409</NAME>
```

O Cashtrack concatena MEMO + NAME e a descrição da linha ficava:

```text
MESMA TIT - SUILLANA ADM 3108 A 0409 - PIX
```

O marcador `MESMA TIT` (mesmo titular) não agrega nada e polui a descrição.
Observação: a regra **R305 (SUILLANA)** já casava mesmo com o ruído; o ajuste é de limpeza.

## 2. O que foi alterado

### 2.1. `engine_regras/tratador_ofx.py` — `limpar_memo_pix_marker`

Antes:

```python
    if re.fullmatch(r"PIX\s+EMITIDO\s+OUTRA\s+IF", bruto, flags=re.IGNORECASE):
        return ""
    if re.fullmatch(r"PAGAMENTO\s+PIX", bruto, flags=re.IGNORECASE):
        return ""
    return None
```

Depois (adicionado o bloco `MESMA TIT`):

```python
    if re.fullmatch(r"PIX\s+EMITIDO\s+OUTRA\s+IF", bruto, flags=re.IGNORECASE):
        return ""
    if re.fullmatch(r"PAGAMENTO\s+PIX", bruto, flags=re.IGNORECASE):
        return ""
    # Marcador "MESMA TIT(ULARIDADE)" (mesmo titular) nao agrega nada a descricao.
    if re.fullmatch(
        r"(?:PIX\s+EMITIDO\s+OUTRA\s+IF\s*-\s*)?MESMA\s+TIT(?:ULARIDADE)?\.?",
        bruto,
        flags=re.IGNORECASE,
    ):
        return ""
    return None
```

Resultado: o MEMO vira vazio e o Cashtrack passa a exibir apenas o NAME
("SUILLANA ADM 3108 a 0409").

### 2.2. `rpa/selenium_cashtrack_v5.py` — `limpar_descricao_movimentacao`

Adicionadas duas substituições (na ordem correta: prefixo PIX primeiro, depois MESMA TIT):

```python
    substitutions = [
        (r"^\s*-\s*", ""),
        (r"^\s*PIX\s+EMITIDO\s+OUTRA\s+IF\s*-\s*", ""),
        (r"^\s*MESMA\s+TIT(?:ULARIDADE)?\.?\s*-?\s*", ""),
        (r"^\s*PIX EMITIDO.*?PAGAMENTO PIX\s*", ""),
        # ... resto inalterado
    ]
```

Motivo: cobre o caso em que a descrição ainda chegue concatenada
("PIX EMITIDO OUTRA IF - MESMA TIT. - SUILLANA ...").

## 3. Como reverter

### 3.1. `tratador_ofx.py`
Remover o bloco if do `MESMA TIT` em `limpar_memo_pix_marker` (seção 2.1).

### 3.2. `selenium_cashtrack_v5.py`
Em `limpar_descricao_movimentacao`, remover as duas linhas adicionadas
(`PIX EMITIDO OUTRA IF` e `MESMA TIT`) da lista `substitutions` (seção 2.2).

### 3.3. Validação
```powershell
python -m py_compile engine_regras\tratador_ofx.py rpa\selenium_cashtrack_v5.py
```

## 4. Validação feita

- `py_compile` OK nos dois arquivos.
- `limpar_memo_pix_marker`:
  - `"PIX EMITIDO OUTRA IF - MESMA TIT."` -> `""`
  - `"MESMA TIT"`, `"MESMA TIT."`, `"MESMA TITULARIDADE"` -> `""`
  - `"PIX EMITIDO OUTRA IF"`, `"PAGAMENTO PIX"` -> `""`
  - `"OUTRO MEMO QUALQUER"` -> `None` (preservado)
- `limpar_descricao_movimentacao` + `match_rule`:
  - `"MESMA TIT - SUILLANA ADM 3108 A 0409 - PIX"` -> limpa `"SUILLANA ADM 3108 A 0409"` -> **R305**
  - `"PIX EMITIDO OUTRA IF - MESMA TIT. SUILLANA ADM 3108 A 0409 - PIX"` -> limpa `"SUILLANA ADM 3108 A 0409"` -> **R305**

## 5. Sobre a regra da SUILLANA

A regra já existia e está correta (não foi criada/alterada):

```yaml
- id: R305
  when_all: [SUILLANA]
  set: {tipo_id: '4', categoria_id: '128352', fornecedor_id: '12302', centro_id: '1627', forma_pagamento: '1'}
```
