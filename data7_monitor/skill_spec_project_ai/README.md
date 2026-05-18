# Skill Spec Project AI

Camada de governanca tecnica do projeto `data7_monitor`.

## Para comecar rapido
Leia primeiro:
- `docs/guia_handoff_ai_projeto.md`
- `docs/guia_prompt_mestre_ai.md`

Esse arquivo resume:
- objetivo do projeto;
- fonte oficial de dados;
- regras fixas do dashboard;
- prioridades atuais;
- arquivos principais;
- passo a passo para continuar sem depender do historico da conversa.

Se quiser um resumo ainda mais curto para outra IA, use o `guia_prompt_mestre_ai.md`.

## O que esta nesta pasta
- arquitetura
- skills reutilizaveis
- specs de demanda
- templates
- bugs
- roadmap
- changelog
- logs de checkpoints

## Como usar
1. Toda demanda nova comeca em `docs/specs/backlog/`.
2. Quando a execucao iniciar, mover para `docs/specs/em_execucao/`.
3. Quando concluir e validar, mover para `docs/specs/concluidas/`.
4. Quando houver bloqueio ou pausa, mover para `docs/specs/pausadas/`.
5. Sempre atualizar `docs/changelog/CHANGELOG.md` ao final de entregas importantes.

## Regras centrais
- nao salvar credenciais em codigo;
- sempre usar `.env`;
- manter o padrao de conexao do projeto via `db.py`;
- nao publicar dashboard sem validacao de valores, datas e duplicidade;
- separar visao financeira da visao operacional.
