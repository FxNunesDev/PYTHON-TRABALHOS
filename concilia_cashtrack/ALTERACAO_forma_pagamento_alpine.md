# Alteração — seleção da Forma de Pagamento (Alpine)

Documento de contexto para **reverter**, se necessário.
Escopo: **somente** a função `select_forma_pagamento_alpine` em `rpa/selenium_cashtrack_v5.py`.
Data: 2026-09-14.

## 1. Problema

Na última execução (sessão `diagnostics/session_20260913_185359`), a regra YAML foi aplicada
corretamente, mas o campo **Forma de Pagamento** foi preenchido errado. Exemplo (ABEL):

```text
Regra YAML aplicada: id=R293 ... forma_pagamento: '1'
Selecionando FORMA PGTO: 1
Forma de pagamento (Alpine): 1
Forma de pagamento -> tag=button | value=- | text=Transferência   <-- ERRADO (deveria ser Pix)
```

Impacto: linhas eram salvas com forma de pagamento errada (Transferência, Dinheiro, Cheque,
Cartão, Boleto), obrigando correção manual no Cashtrack.

## 2. Causa raiz

O dropdown de Forma de Pagamento é um componente Alpine cujas opções **não têm `data-value`**:

```html
<li role="option" @click="selected = 'Pix'; open = false; $wire.set('formaPagamento', 1)">
  <span class="block truncate">Pix</span>
</li>
```

Com isso, o algoritmo antigo não casava por atributo e caía nos fallbacks:

- `forma_id == '1'` -> procura texto contendo `PIX`; se não achar;
- posição `int(forma_id) - 1` -> para id `1`, clica na **primeira opção visível**;
- fallback final -> clica na primeira opção.

Em vários estados da lista, a primeira opção visível era **"Transferência"**, gerando o valor errado
sem erro visível (a validação `assert_field_visible_selected` só checa "tem algum texto", não o valor).

## 3. O que foi alterado

Arquivo: `rpa/selenium_cashtrack_v5.py`
Função: `select_forma_pagamento_alpine`
Nenhuma outra função/comportamento foi tocada.

### 3.1. Adicionado (antes da função)

Mapa id -> texto esperado e helpers de comparação:

```python
_FORMA_ID_TEXTO_ESPERADO = {
    "1": "PIX",
    "2": "BOLETO",
    "3": "CARTAO",
    "4": "DINHEIRO",
    "5": "TRANSFERENCIA",
    "6": "CHEQUE",
    "7": "DEBITO",
}

def _texto_esperado_forma(forma_id: str) -> str: ...
def _forma_selecionada_ok(btn, esperado_norm: str) -> bool: ...
def expected_text_matches(texto_norm: str, esperado_norm: str) -> bool: ...
```

### 3.2. Código ANTES (para reverter)

```python
def select_forma_pagamento_alpine(driver, forma_id: str, timeout: int = TIMEOUT) -> None:
    '''
    Seleciona Forma de pagamento no componente Alpine (botão id=selectFormaPagamento).
    Estratégia:
      1) Clica no botão.
      2) Procura lista visível (role=listbox) e opções (role=option).
      3) Tenta casar por data-value/data-id == forma_id.
      4) Se não existir data-*, usa heurística:
         - forma_id == '1' -> tenta opção contendo 'PIX' (senão 1ª opção visível)
         - forma_id numérico -> tenta posição (int-1) se existir
    '''
    forma_id = str(forma_id).strip()
    if not forma_id:
        return

    btn = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "selectFormaPagamento"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
    time.sleep(0.15)
    try:
        btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", btn)

    def _visible_options(d):
        opts = d.find_elements(By.XPATH, "//*[@role='option']")
        opts = [o for o in opts if o.is_displayed()]
        return opts if opts else False

    opts = WebDriverWait(driver, timeout).until(_visible_options)

    for attr in ("data-value", "data-id", "data-key"):
        cand = [o for o in opts if (o.get_attribute(attr) or "").strip() == forma_id]
        if cand:
            driver.execute_script("arguments[0].click();", cand[0])
            time.sleep(0.25)
            return

    texts = [(o.text or "").strip().upper() for o in opts]
    if forma_id == "1":
        for i, t in enumerate(texts):
            if "PIX" in t:
                driver.execute_script("arguments[0].click();", opts[i])
                time.sleep(0.25)
                return

    if forma_id.isdigit():
        idx = int(forma_id) - 1
        if 0 <= idx < len(opts):
            driver.execute_script("arguments[0].click();", opts[idx])
            time.sleep(0.25)
            return

    if opts:
        driver.execute_script("arguments[0].click();", opts[0])
        time.sleep(0.25)
        return

    raise TimeoutException(f"Forma de pagamento: não encontrei opções visíveis (forma_id={forma_id}).")
```

### 3.3. Código DEPOIS (atual)

```python
def select_forma_pagamento_alpine(driver, forma_id: str, timeout: int = TIMEOUT) -> None:
    """
    Seleciona Forma de pagamento no componente Alpine (botão id=selectFormaPagamento).

    As opções são <li role="option" @click="...$wire.set('formaPagamento', N)">, SEM data-value.
    Estratégia (nunca escolhe opção errada por posição):
      1) data-value/data-id/data-key == forma_id;
      2) marcação Alpine "$wire.set('formaPagamento', N)" no @click/outerHTML;
      3) texto da opção (PIX/BOLETO/CARTAO/DINHEIRO/TRANSFERENCIA/CHEQUE/DEBITO);
      4) confirma que o botão passou a exibir o texto esperado; senão tenta 1 vez e aborta.
    """
    forma_id = str(forma_id).strip()
    if not forma_id:
        return

    esperado = _texto_esperado_forma(forma_id)
    esperado_norm = normalize_text(esperado).replace(" ", "")

    btn = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "selectFormaPagamento"))
    )

    marcador_c = f"formaPagamento', {forma_id})"
    marcador_d = f'formaPagamento", {forma_id})'

    def _abrir_lista():
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.15)
        try:
            btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn)

        def _visible_options(d):
            # 1) prioriza as opções do próprio listbox da forma de pagamento
            escopo = d.find_elements(
                By.XPATH,
                "//*[@id='selectFormaPagamento']/following::ul[@role='listbox'][1]//*[@role='option']",
            )
            escopo = [o for o in escopo if o.is_displayed()]
            if escopo:
                return escopo
            # 2) fallback: qualquer opção visível
            opts = d.find_elements(By.XPATH, "//*[@role='option']")
            opts = [o for o in opts if o.is_displayed()]
            return opts if opts else False

        return WebDriverWait(driver, timeout).until(_visible_options)

    def _clicar(el) -> None:
        try:
            driver.execute_script("arguments[0].click();", el)
        except Exception:
            el.click()
        time.sleep(0.3)

    def _escolher(opts) -> bool:
        # 1) data-*
        for attr in ("data-value", "data-id", "data-key"):
            cand = [o for o in opts if (o.get_attribute(attr) or "").strip() == forma_id]
            if cand:
                _clicar(cand[0])
                return True

        # 2) marcação Alpine ($wire.set('formaPagamento', N))
        for o in opts:
            try:
                outer = driver.execute_script("return arguments[0].outerHTML;", o) or ""
            except Exception:
                outer = ""
            click_attr = ""
            try:
                click_attr = o.get_attribute("@click") or ""
            except Exception:
                click_attr = ""
            bruto = f"{outer} {click_attr}"
            if marcador_c in bruto or marcador_d in bruto:
                _clicar(o)
                return True

        # 3) texto da opção
        if esperado_norm:
            for o in opts:
                texto_norm = normalize_text((o.text or "")).replace(" ", "")
                if texto_norm and expected_text_matches(texto_norm, esperado_norm):
                    _clicar(o)
                    return True

        return False

    for tentativa in (1, 2):
        opts = _abrir_lista()
        if not _escolher(opts):
            try:
                driver.execute_script("document.body.click();")
            except Exception:
                pass
            if tentativa == 2:
                raise TimeoutException(
                    f"Forma de pagamento: nenhuma opção corresponde a id={forma_id} "
                    f"({esperado or 'sem texto esperado'})."
                )
            time.sleep(0.3)
            continue

        deadline = time.time() + 2.0
        while time.time() < deadline:
            if _forma_selecionada_ok(btn, esperado_norm):
                return
            time.sleep(0.2)

        if tentativa == 2:
            raise TimeoutException(
                f"Forma de pagamento: opção id={forma_id} ({esperado}) clicada, "
                f"mas o campo exibe '{getattr(btn, 'text', '')}'. Não prosseguindo."
            )
```

## 4. Como reverter

### Opção A — reverter apenas esta função (recomendado)
1. Abrir `rpa/selenium_cashtrack_v5.py`.
2. Substituir o bloco atual de `select_forma_pagamento_alpine` pelo código da seção **3.2**.
3. Remover também os helpers `_FORMA_ID_TEXTO_ESPERADO`, `_texto_esperado_forma`,
   `_forma_selecionada_ok` e `expected_text_matches` (seção 3.1), que só eram usados por ela.
4. Validar: `python -m py_compile rpa\selenium_cashtrack_v5.py`

### Opção B — usar git (se esta versão já estiver em algum commit)
```powershell
git log --oneline -- rpa/selenium_cashtrack_v5.py
git checkout <commit_anterior> -- rpa/selenium_cashtrack_v5.py
```
Observação: o arquivo já tinha muitas alterações não commitadas antes desta mudança; o
`git checkout` acima **pode descartar outras alterações**. Na dúvida, usar a Opção A.

## 5. Validação feita nesta alteração

- `python -m py_compile rpa\selenium_cashtrack_v5.py` -> OK
- Teste lógico com o HTML real das opções:
  - id `1` casa com a opção `Pix` (marcador `$wire.set('formaPagamento', 1)`);
  - id `2` casa com `Boleto`; id `5` casa com `Transferência`;
  - comparação de texto: `"Transferência"` casa com `TRANSFERENCIA` e **não** casa com `PIX`.
- Não executado no navegador (sem acesso ao Cashtrack neste ambiente).

## 6. Risco / comportamento em falha

- Se nada casar, a função **levanta `TimeoutException`** (não escolhe opção errada em silêncio).
  Isso pode gerar `erro_preenchimento` na linha, que é o comportamento seguro (linha não é salva
  com valor errado).
- Não altera tipo, categoria, fornecedor, centro, match de regra, salvamento ou auditoria.

## 7. Histórico de correções

- 2026-09-14 (1): versão inicial da função reescrita.
- 2026-09-14 (2): corrigido erro de digitação que quebrava a função —
  `normalize_text(esperado).replace(" ")` (1 argumento) para
  `normalize_text(esperado).replace(" ", "")`. Sintoma: `TypeError | replace() takes at least 2
  positional arguments (1 given)` em toda linha, em `session_20260914_202734` (txid 3491815).
- 2026-09-14 (3): `_visible_options` passou a priorizar as opções do listbox da própria forma de
  pagamento (`//*[@id='selectFormaPagamento']/following::ul[@role='listbox'][1]//*[@role='option']`),
  com fallback para qualquer `role=option` visível, para não depender de outras listas abertas.
