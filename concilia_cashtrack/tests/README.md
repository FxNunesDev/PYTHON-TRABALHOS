# Testes

Suíte mínima, sem dependência externa de runner: usa `unittest` da biblioteca
padrão. Cobre o motor de regras e o tratamento OFX, que são a base do fluxo.

## Como rodar

Na raiz de `concilia_cashtrack`:

```powershell
python -m unittest discover -s tests -v
```

Ou:

```powershell
python -m unittest discover -v
```

## Escopo

| Arquivo | Cobre |
| --- | --- |
| `test_normalizacao.py` | normalização, tokens, stems e stopwords |
| `test_matcher_regras.py` | carga de YAML, prioridade de tokens, documento, plural/prefixo |
| `test_tratador_ofx.py` | limpeza de `NAME`/`MEMO`, PIX, transferência, recebimento |

Estes testes **não** acessam o Numera, não leem `.env` e não gravam nada.
