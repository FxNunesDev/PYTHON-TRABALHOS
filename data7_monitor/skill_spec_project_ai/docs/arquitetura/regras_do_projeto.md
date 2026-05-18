# Regras do Projeto

## 1. Segurança
- Nunca embutir usuário, senha, host ou `DATABASE_URL` no código.
- Sempre usar `.env`.
- Nunca expor segredos em logs, prints, screenshots ou README.

## 2. Conexão
- Usar padrão do projeto com `db.py`.
- Priorizar `get_engine()` ou `conectar()` conforme a estrutura vigente.
- Não criar novas variações sem necessidade real.

## 3. Código
- Preferir funções pequenas e reutilizáveis.
- Usar nomes claros.
- Manter logs objetivos.
- Entregas devem estar prontas para copiar, colar e rodar.

## 4. Dados
- Diferenciar **visão financeira** de **visão operacional**.
- Validar datas antes de agrupar.
- Validar tipos monetários antes de somar.
- Tratar duplicidade de joins antes de divulgar KPI.

## 5. Dashboard
- Não publicar com datas futuras indevidas.
- Não publicar com valores inflados.
- Não publicar sem validar ranking de clientes e tickets.

## 6. Cashtrack
- Não salvar linha se centro de custo não estiver confirmado.
- Não tratar receita como gasto.
- Registrar falhas com causa.

## 7. Governança
- Toda demanda relevante deve virar **SPEC**.
- Toda rotina recorrente deve virar **SKILL**.
- Toda alteração relevante deve entrar no **CHANGELOG**.
