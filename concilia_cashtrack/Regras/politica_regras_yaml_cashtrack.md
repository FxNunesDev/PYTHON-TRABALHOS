# Política de criação de regras YAML - Cashtrack

## 1. Regra padrão
Use o menor número de termos possível para identificar o lançamento com segurança.

## 2. Nível 1 — usar só o nome
Use apenas o nome quando:
- o nome aparece em `detalhes`
- a pessoa é única no financeiro
- o cadastro sempre aponta para o mesmo fornecedor, categoria e centro

Exemplo:
```yaml
when_all:
  - REMILSON
```

## 3. Nível 2 — nome + contexto
Use quando o nome sozinho puder gerar conflito.

Exemplo:
```yaml
when_all:
  - JOAO
  - OFICINA
```

## 4. Nível 3 — serviço + contexto
Use quando o nome não é lançado de forma consistente.

Exemplo:
```yaml
when_all:
  - PISCINEIRO
  - CASA
```

## 5. Regras para sua operação
- folha, semanal, adiantamento e pagamentos recorrentes: preferir **nome**
- despesas residenciais/serviços sem padrão de nome: usar **serviço + contexto**
- evitar depender de palavras variáveis como `ADIANTAMENTO`, `PIX`, datas e períodos

## 6. Ordem recomendada
- regras específicas primeiro
- regras simples depois
- exceções por último

## 7. Simplificações aplicadas neste teste
- WERLEY: simplificado nas regras de adiantamento
- WALAS: simplificado nas regras de adiantamento
- JUAN: simplificado para só o nome
- DEIVID: já estava simplificado
- REMILSON: já estava simplificado
- PISCINEIRO: mantido como `PISCINEIRO + CASA`
