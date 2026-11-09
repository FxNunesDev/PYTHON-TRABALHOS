# Estado atual, pendências e riscos

> Verificado por leitura de código em **09/11/2026**. Nada aqui foi executado
> contra o Numera real. Onde digo “não verificado”, não há prova de runtime.

## 1. Resumo executivo

O projeto funciona em duas gerações:

- **Ativa:** `src/numera` + `src/cashtrack` + `engine_regras` via API JSON.
- **Legada:** `_backup/legado_20261109/rpa/selenium_cashtrack_v3/v4/v5` via Selenium/Livewire.

O maior risco documental — README, `AGENTS.md` e `cashtrack_ai_operacional/`
descrevendo a geração Livewire — foi mitigado: o ponto de entrada agora é
`docs/INDICE_PROJETO.md`, que separa ativo e legado. Ainda há documentos
históricos que podem confundir se lidos fora de contexto.

## 2. Inconsistências documentais

| Documento | Problema | Correção aplicada/necessária |
| --- | --- | --- |
| `README.md` | descrevia Selenium/dropdowns como fluxo atual | atualizado para apontar Numera + índice |
| `AGENTS.md` | dizia que `selenium_cashtrack_v5.py` é “todo o fluxo” | atualizado com ativo x legado |
| `cashtrack_ai_operacional/specs|skills` | falam de Livewire, dropdown, Salvar | marcados como históricos no README da pasta |
| `docs/HANDOFF_NUMERA_OFX.md` | citava `os.numera.co` | **resolvido:** domínio oficial `www.cashtrack.com.br` |
| `docs/historico/ALTERACAO_*.md` | descrevem mudanças no Selenium legado | histórico, não regra atual |
| `concilia_cashtrack.md` | dump bruto de uma sessão antiga | **movido** para `docs/historico/` |
| `GITHUB_PORTFOLIO.md` | sugere renomear arquivos do fluxo Selenium | revisar antes de publicar |

## 3. Arquivos mortos, vazios ou legados

| Arquivo | Estado | Risco |
| --- | --- | --- |
| `_backup/legado_20261109/rpa/seletores.py` | 0 bytes | confusão; não referenciar |
| `Regras/regras_manual.yaml` | 0 bytes, não carregado | alguém pode inserir regra achando que vale |
| `engine_regras/__init__.py` | 0 bytes | normal para pacote |
| `_backup/legado_20261109/engine_regras/regras.py` | não importado por ninguém | matcher paralelo que pode confundir |
| `_backup/legado_20261109/engine_regras/coletor_aprendizado.py` | usado só pelo legado/teste | não faz parte do fluxo ativo |
| `_backup/legado_20261109/teste_coletor.py` | script legado | não é teste pytest |
| `_backup/legado_20261109/rpa/selenium_cashtrack_v5.py.bak_*` | backups | mantidos apenas por histórico |

## 4. Riscos técnicos confirmados por leitura

### 4.1 Caminhos absolutos no tratador OFX — **resolvido**
`engine_regras/tratador_ofx.py` agora deriva os defaults de `PROJECT_ROOT`:

```python
PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR_DEFAULT = PROJECT_ROOT / "01_EntradaOFX" / "ofx"
OUTPUT_DIR_DEFAULT = PROJECT_ROOT / "01_EntradaOFX" / "ofx_tratado"
```

Nenhum comportamento do CLI ativo muda: ele continua passando caminhos explícitos.

### 4.2 Domínio da API — **resolvido**
- Domínio oficial confirmado: `https://www.cashtrack.com.br`.
- `example.env`, `HANDOFF` e docs alinhados.
- `os.numera.co` redireciona para o domínio atual; o código adota a origem
  canônica após o login (`_adotar_origem_canonica`).
- Ainda assim, recomenda-se definir `NUMERA_URL` explicitamente no `.env`.

### 4.3 Forma de pagamento com fallback para PIX — **decisão: manter**
Em `classificador.planejar`, quando não há forma definida nem inferível, assume
PIX (10). **Decisão do responsável:** manter o comportamento atual; se houver
necessidade futura, revisar a política. Não é tratado como defeito agora.

### 4.4 Match inteligente — **padrão oficial mantido**
`match_regra_inteligente` casa quando:
- todos os tokens estão presentes **ou**
- o primeiro token está presente + pelo menos 2 tokens + 50% da regra.

- O CLI usa esse padrão por default; `--rigoroso` exige todos os tokens.
- **Decisão do responsável:** seguir o padrão já definido. O comportamento está
  documentado em `docs/CONTRATOS_DADOS.md` e `docs/FLUXOS.md`.

### 4.5 `--corrigir-texto` sempre ligado nos wrappers
`rpa/playwright_cashtrack.py` e `..._nero.py` adicionam a flag se ausente.
- Toda execução varre o mês atual e pode fazer `PUT` em descrições.
- **Risco:** escrita inesperada em execução que o operador achava ser só
  classificação.
- **Ação:** documentar (feito) e considerar opt-in explícito.

### 4.6 Seleção do OFX por `mtime`
`achar_ofx_mais_recente` usa `rglob` + maior `mtime`.
- Copiar/baixar arquivo antigo altera o `mtime` e pode elegê-lo.
- **Risco:** importar OFX errado.
- **Ação:** preferir data no nome ou exigir `--arquivo` em produção.

### 4.7 Validação de IDs depende do catálogo
`validar_campos` só bloqueia quando a lista do catálogo veio preenchida.
- Se `catalogo` vier vazio, IDs legados passam e podem gerar 422.
- **Ação:** falhar explicitamente quando o catálogo estiver vazio em modo
  `--aplicar`.

### 4.8 Mapa de IDs ausente usa ID legado
`resolver_set` devolve `int(texto)` quando não há mapa nem catálogo.
- Pode enviar ID inexistente.
- **Ação:** exigir `--construir-mapa`/mapa válido antes de aplicar em lote novo.

### 4.9 `dre_group_id` x `entry_type`
O `bulk-classify` não envia `entry_type` (“Gasto” x “Especial”).
- Transferências dependem de `permite_transferencia` e de tratamento próprio.
- **Pendência** registrada no HANDOFF.

### 4.10 Mojibake em literal
`classificador_numera.e_receita` contém `"crǸdito"` (provável `"crédito"` com
encoding corrompido). Funciona como string literal, mas é sinal de arquivo que
passou por encoding inconsistente.
- **Ação:** corrigir para `"crédito"` (baixo risco) e varrer outros mojibakes.

## 5. Duplicação e acoplamento

- Matching: `engine_regras.matcher_regras.match_regra` (estrito) +
  `classificador_numera.match_regra_inteligente` (flexível) +
  `match_regra_por_documento`. Três políticas no mesmo caminho — documentar
  qual vence.
- `scripts/conciliar_a_pagar_numera.py` reimplementa a orquestração do card
  `a_pagar`, mas usa o módulo `a_pagar` como fonte da decisão. Aceitável, porém
  duplica relatório/CLI.
- `_periodos_a_pagar`, `_periodos_amostra` e `_dia_do_lote` concentram regra de
  data no CLI; qualquer mudança afeta três etapas.

## 6. Testes e qualidade

| Item | Estado |
| --- | --- |
| `pytest` configurado | **não** (a suíte usa `unittest`) |
| `pytest.ini`/`pyproject` | **não** |
| Testes unitários do matcher/normalização | **sim** (`tests/test_matcher_regras.py`, `tests/test_normalizacao.py`) |
| Testes do tratador OFX | **sim** (`tests/test_tratador_ofx.py`) |
| Comando da suíte | `python -m unittest discover -s tests -v` — **25 testes OK** |
| Lint (`ruff`) | **não instalado** |
| Tipos (`mypy`) | **não instalado** |
| `pip-audit` | **não instalado** |
| `requirements.txt` pinado | **não** (só nomes) |
| CI | **não** |

O `quality.md` do repositório pai (`PYTHON TRABALHOS`) afirma que “requirements.txt é pinado”; isso **não**
vale para este projeto.

## 7. Git e dados sensíveis

- `concilia_cashtrack` **não é um repositório Git próprio**: está dentro do
  repositório maior `PYTHON TRABALHOS`. Confirme o escopo antes de commitar.
- `git status` mostra muitos arquivos modificados/untracked fora deste projeto.
  **Não commitar o repositório inteiro por causa deste projeto.**
- Pastas com dados reais: `01_EntradaOFX/`, `02_Processado/`, `03_Saidas/`,
  `aprendizado/`, `diagnostics/`, `Regras/_backup_*`, `Regras/_arquivadas/`.
- `Regras/regras_auto.yaml` e `regras_aprendidas_*.yaml` contêm nomes/IDs reais e
  são ignorados pelo Git. Não colar em serviço externo.

## 8. Pendências recomendadas (ordem)

### Concluído em 09/11/2026

1. Domínio confirmado e alinhado (`https://www.cashtrack.com.br`).
2. Política de forma de pagamento: **manter** o fallback para PIX por decisão do responsável.
3. Match inteligente: **manter o padrão definido**, documentado em `docs/CONTRATOS_DADOS.md` e `docs/FLUXOS.md`.
4. Suíte mínima de testes criada em `tests/` (ver seção 6).
5. Legado movido para `_backup/legado_20261109/`.
6. Caminhos absolutos do tratador substituídos por `PROJECT_ROOT`.
7. `example.env` reescrito apenas com variáveis ativas.
8. `concilia_cashtrack.md` movido para `docs/historico/`.

### Continua pendente

1. Definir retenção/limpeza de `diagnostics/`.
2. Revisar `GITHUB_PORTFOLIO.md` para a arquitetura Numera.
3. Configurar lint/tipos/auditoria de dependências (não instalados).
4. Pinar versões em `requirements.txt`.
5. Expandir a suíte de testes para o classificador e o fluxo de importação.
6. Revisar `dre_group_id` x `entry_type` para transferências.

## 9. O que foi verificado e o que não foi

**Verificado por leitura:** arquitetura, imports, rotas, payloads, schema YAML,
contagens de regras (327 / 28 / 20), arquivos vazios, docs divergentes.

**Não verificado:** execução real contra o Numera, login, importação, taxa de
acerto das regras, comportamento do servidor a payloads nulos, estabilidade dos
seletores (não há seletores no fluxo ativo), desempenho.
