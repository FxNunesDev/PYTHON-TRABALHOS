# SKILL 01 — Conexão Segura com Data7

## Objetivo
Conectar ao PostgreSQL do Data7 usando o padrão oficial do projeto.

## Entradas
- `.env`
- `db.py`
- função `get_engine()` ou `conectar()`

## Saídas
- engine SQLAlchemy pronta
- conexão reutilizável

## Regras obrigatórias
- sem credenciais hardcoded
- usar `.env`
- logs sem vazamento de senha

## Erros comuns
- criar conexão diferente em cada script
- trocar nomes de variáveis do `.env`
- logar a URL completa do banco

## Checklist
- conexão funcionando
- sem exposição de segredos
- padrão central respeitado
