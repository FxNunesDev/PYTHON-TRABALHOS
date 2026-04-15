# SKILL — Logs e Diagnósticos

## Objetivo
Transformar falhas intermitentes em erros rastreáveis.

## Padrão de log por linha
- número da linha
- txid se disponível
- detalhes resumidos
- valor
- regra encontrada
- campos preenchidos com sucesso
- tempo por etapa
- status final: salvo / pendente / pulado / erro

## Quando houver falha
Registrar:
- etapa
- seletor usado
- texto procurado
- texto encontrado
- tentativas realizadas
- exceção resumida
- caminhos de screenshot / html / json de diagnóstico
