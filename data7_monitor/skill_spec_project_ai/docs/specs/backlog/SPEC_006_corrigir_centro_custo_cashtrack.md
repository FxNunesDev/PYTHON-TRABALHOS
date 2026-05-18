# SPEC 006 — Corrigir Seleção de Centro de Custo no Cashtrack

## Problema atual
A automação abre o dropdown de centro de custo, não seleciona corretamente e mesmo assim pode prosseguir.

## Impacto no negócio
Classificação errada e falsa sensação de sucesso.

## Escopo
### Entra
- revisar função de seleção
- confirmar item selecionado
- impedir salvar sem centro de custo válido
- gerar log detalhado

### Não entra
- reescrever automação inteira neste momento

## Fonte de dados
- interface do Cashtrack
- logs Selenium
- regras YAML

## Regra de negócio
Salvar só pode ocorrer após confirmação efetiva do centro de custo.

## Critério de pronto
- centro de custo selecionado e confirmado
- linha com falha registrada com causa
- sem falso positivo de sucesso

## Evidência de validação
- log por linha
- captura de tela
- execução assistida

## Arquivos impactados
- automação Selenium
- logs
- documentação da skill Cashtrack

## Riscos técnicos
- DOM dinâmico
- stale element
- dropdown teletransportado

## Status
backlog
