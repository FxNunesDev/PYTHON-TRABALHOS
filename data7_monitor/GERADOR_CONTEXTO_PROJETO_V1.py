from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Iterable


IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".idea",
    ".vscode",
    "node_modules",
    "dist",
    "build",
    "saida",
}

IGNORE_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".log",
    ".tmp",
    ".cache",
}

KEYWORD_GROUPS = {
    "banco_dados": ["db.py", "engine", "conectar", "get_engine", "sqlalchemy", "postgres"],
    "dashboard": ["streamlit", "app.py", "plotly", "kpi", "dashboard"],
    "cashtrack": ["cashtrack", "ofx", "yaml", "selenium", "playwright"],
    "relatorios": ["relatorio", "faturamento", "email", "html"],
    "sql": ["select ", "with ", "join ", "group by", "create view", "postgresql"],
}

TEXT_FILE_SUFFIXES = {
    ".py",
    ".sql",
    ".md",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".ini",
    ".cfg",
    ".html",
    ".css",
    ".js",
    ".ts",
}


@dataclass
class FileInfo:
    path: str
    size_kb: float
    modified_at: str
    extension: str


@dataclass
class ProjectContext:
    projeto: str
    raiz: str
    gerado_em: str
    total_arquivos: int
    total_pastas: int
    principais_pastas: list[str]
    arquivos_criticos: list[FileInfo]
    arquivos_recentes: list[FileInfo]
    specs_backlog: list[str]
    specs_em_execucao: list[str]
    specs_concluidas: list[str]
    skills: list[str]
    modulos_identificados: dict[str, list[str]]
    arquivos_suspeitos_duplicidade: list[str]
    observacoes: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera um resumo estruturado do projeto para facilitar diagnÃ³stico e continuidade."
    )
    parser.add_argument(
        "--root",
        default = Path(__file__).parent,
        help="Pasta raiz do projeto. Ex.: ./data7_monitor",
    )
    parser.add_argument(
        "--out",
        default="RESUMO_CONTEXTO_PROJETO.md",
        help="Nome do arquivo de saÃ­da em Markdown.",
    )
    parser.add_argument(
        "--json-out",
        default="RESUMO_CONTEXTO_PROJETO.json",
        help="Nome do arquivo de saÃ­da em JSON.",
    )
    parser.add_argument(
        "--max-recentes",
        type=int,
        default=15,
        help="Quantidade mÃ¡xima de arquivos recentes para listar.",
    )
    parser.add_argument(
        "--max-criticos",
        type=int,
        default=20,
        help="Quantidade mÃ¡xima de arquivos crÃ­ticos para listar.",
    )
    return parser.parse_args()


def should_ignore_dir(path: Path) -> bool:
    return path.name.lower() in {d.lower() for d in IGNORE_DIRS}


def should_ignore_file(path: Path) -> bool:
    return path.suffix.lower() in IGNORE_SUFFIXES


def iter_files(root: Path) -> Iterable[Path]:
    for current_root, dirs, files in os.walk(root):
        current_path = Path(current_root)
        dirs[:] = [d for d in dirs if not should_ignore_dir(current_path / d)]
        for file_name in files:
            file_path = current_path / file_name
            if should_ignore_file(file_path):
                continue
            yield file_path


def format_dt(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M:%S")


def to_file_info(path: Path, root: Path) -> FileInfo:
    stat = path.stat()
    return FileInfo(
        path=str(path.relative_to(root)).replace("\\", "/"),
        size_kb=round(stat.st_size / 1024, 2),
        modified_at=format_dt(stat.st_mtime),
        extension=path.suffix.lower() or "[sem extensÃ£o]",
    )


def score_critical_file(path: Path) -> int:
    name = path.name.lower()
    rel = str(path).lower()
    score = 0

    if name in {"app.py", "db.py", "readme.md", ".env.example", "requirements.txt"}:
        score += 10
    if "spec_" in name or "skill_" in name:
        score += 8
    if any(token in rel for token in ["dashboard", "cashtrack", "faturamento", "sql", "diagnostico"]):
        score += 5
    if path.suffix.lower() in {".py", ".sql", ".md", ".yaml", ".yml"}:
        score += 2

    return score


def safe_read_text(path: Path, max_chars: int = 8000) -> str:
    if path.suffix.lower() not in TEXT_FILE_SUFFIXES:
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]
    except Exception:
        return ""


def identify_modules(files: list[Path], root: Path) -> dict[str, list[str]]:
    modules: dict[str, list[str]] = {key: [] for key in KEYWORD_GROUPS}

    for path in files:
        rel = str(path.relative_to(root)).replace("\\", "/")
        text = f"{rel.lower()}\n{safe_read_text(path).lower()}"
        for group, keywords in KEYWORD_GROUPS.items():
            if any(keyword.lower() in text for keyword in keywords):
                modules[group].append(rel)

    return {k: sorted(set(v))[:20] for k, v in modules.items() if v}


def list_specs_and_skills(root: Path) -> tuple[list[str], list[str], list[str], list[str]]:
    docs_root = root / "skill_spec_project_ai" / "docs"

    def collect(relative_parts: list[str]) -> list[str]:
        folder = docs_root
        for part in relative_parts:
            folder = folder / part
        if not folder.exists():
            return []
        return sorted(
            str(p.relative_to(root)).replace("\\", "/")
            for p in folder.glob("*.md")
            if p.is_file()
        )

    skills = collect(["skills"])
    backlog = collect(["specs", "backlog"])
    em_execucao = collect(["specs", "em_execucao"])
    concluidas = collect(["specs", "concluidas"])
    return skills, backlog, em_execucao, concluidas


def find_duplicate_suspects(files: list[Path], root: Path) -> list[str]:
    groups: dict[str, list[str]] = {}
    for path in files:
        stem = path.stem.lower()
        if len(stem) < 5:
            continue
        rel = str(path.relative_to(root)).replace("\\", "/")
        groups.setdefault(stem, []).append(rel)

    suspects = []
    for stem, paths in groups.items():
        if len(paths) > 1:
            interesting = [
                p for p in paths
                if any(token in p.lower() for token in [
                    "dashboard", "faturamento", "cashtrack", "app",
                    "debug", "corrigido", "v2", "v3", "v4", "v5"
                ])
            ]
            if len(interesting) > 1:
                suspects.append(" | ".join(sorted(interesting[:5])))

    return sorted(suspects)[:20]


def build_observations(context: ProjectContext) -> list[str]:
    obs: list[str] = []

    if not context.specs_backlog and not context.specs_em_execucao:
        obs.append("NÃ£o foram encontradas specs ativas em skill_spec_project_ai/docs/specs.")
    if not context.skills:
        obs.append("NÃ£o foram encontradas skills documentadas em skill_spec_project_ai/docs/skills.")
    if "banco_dados" not in context.modulos_identificados:
        obs.append("Nenhum mÃ³dulo claro de banco de dados foi identificado pelos padrÃµes de busca.")
    if context.arquivos_suspeitos_duplicidade:
        obs.append("HÃ¡ possÃ­veis arquivos duplicados ou versÃµes paralelas que merecem revisÃ£o.")
    if context.total_arquivos > 500:
        obs.append("Projeto com volume alto de arquivos; vale manter pastas de saÃ­da e legado bem separadas.")
    if not obs:
        obs.append("Estrutura lida sem alertas crÃ­ticos pelos critÃ©rios automÃ¡ticos deste gerador.")

    return obs


def build_context(root: Path, max_recentes: int, max_criticos: int) -> ProjectContext:
    all_files = list(iter_files(root))

    total_pastas = 0
    principais_pastas: list[str] = []
    for item in sorted(root.iterdir()):
        if item.is_dir() and not should_ignore_dir(item):
            total_pastas += 1
            principais_pastas.append(item.name)

    recentes = sorted(all_files, key=lambda p: p.stat().st_mtime, reverse=True)
    criticos = sorted(all_files, key=score_critical_file, reverse=True)

    skills, backlog, em_execucao, concluidas = list_specs_and_skills(root)

    context = ProjectContext(
        projeto=root.name,
        raiz=str(root.resolve()),
        gerado_em=datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        total_arquivos=len(all_files),
        total_pastas=total_pastas,
        principais_pastas=principais_pastas,
        arquivos_criticos=[to_file_info(p, root) for p in criticos[:max_criticos]],
        arquivos_recentes=[to_file_info(p, root) for p in recentes[:max_recentes]],
        specs_backlog=backlog,
        specs_em_execucao=em_execucao,
        specs_concluidas=concluidas,
        skills=skills,
        modulos_identificados=identify_modules(all_files, root),
        arquivos_suspeitos_duplicidade=find_duplicate_suspects(all_files, root),
        observacoes=[],
    )
    context.observacoes = build_observations(context)
    return context


def render_file_table(items: list[FileInfo]) -> str:
    if not items:
        return "Nenhum arquivo encontrado.\n"

    lines = [
        "| Arquivo | ExtensÃ£o | Tamanho KB | Modificado em |",
        "|---|---:|---:|---|",
    ]
    for item in items:
        lines.append(
            f"| `{item.path}` | `{item.extension}` | {item.size_kb} | {item.modified_at} |"
        )
    return "\n".join(lines) + "\n"


def render_simple_list(items: list[str]) -> str:
    if not items:
        return "Nenhum item encontrado.\n"
    return "\n".join(f"- `{item}`" for item in items) + "\n"


def render_modules(modules: dict[str, list[str]]) -> str:
    if not modules:
        return "Nenhum mÃ³dulo identificado automaticamente.\n"

    chunks: list[str] = []
    for group, paths in modules.items():
        chunks.append(f"### {group.replace('_', ' ').title()}\n")
        chunks.append(render_simple_list(paths))
    return "\n".join(chunks)


def to_markdown(context: ProjectContext) -> str:
    return f"""# RESUMO DE CONTEXTO DO PROJETO

## 1. IdentificaÃ§Ã£o
- **Projeto:** {context.projeto}
- **Raiz:** `{context.raiz}`
- **Gerado em:** {context.gerado_em}

## 2. VisÃ£o geral
- **Total de arquivos lidos:** {context.total_arquivos}
- **Total de pastas principais:** {context.total_pastas}
- **Pastas principais:** {', '.join(f'`{p}`' for p in context.principais_pastas) if context.principais_pastas else 'Nenhuma'}

## 3. Arquivos crÃ­ticos
{render_file_table(context.arquivos_criticos)}

## 4. Arquivos recentes
{render_file_table(context.arquivos_recentes)}

## 5. Skills documentadas
{render_simple_list(context.skills)}

## 6. Specs em backlog
{render_simple_list(context.specs_backlog)}

## 7. Specs em execuÃ§Ã£o
{render_simple_list(context.specs_em_execucao)}

## 8. Specs concluÃ­das
{render_simple_list(context.specs_concluidas)}

## 9. MÃ³dulos identificados automaticamente
{render_modules(context.modulos_identificados)}

## 10. PossÃ­veis duplicidades ou versÃµes paralelas
{render_simple_list(context.arquivos_suspeitos_duplicidade)}

## 11. ObservaÃ§Ãµes automÃ¡ticas
{render_simple_list(context.observacoes)}

## 12. PrÃ³ximo uso prÃ¡tico
Use este arquivo para:
1. abrir nova conversa tÃ©cnica com contexto do projeto
2. revisar o que mudou recentemente
3. localizar arquivos crÃ­ticos
4. acompanhar backlog e execuÃ§Ã£o
5. reduzir retrabalho de explicaÃ§Ã£o
"""


def save_outputs(context: ProjectContext, root: Path, md_name: str, json_name: str) -> tuple[Path, Path]:
    md_path = root / md_name
    json_path = root / json_name

    md_path.write_text(to_markdown(context), encoding="utf-8")
    json_path.write_text(
        json.dumps(asdict(context), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return md_path, json_path


def main() -> None:
    args = parse_args()
    root = Path(args.root).resolve()

    if not root.exists() or not root.is_dir():
        raise SystemExit(f"Pasta invÃ¡lida: {root}")

    context = build_context(
        root=root,
        max_recentes=args.max_recentes,
        max_criticos=args.max_criticos,
    )
    md_path, json_path = save_outputs(context, root, args.out, args.json_out)

    print("=" * 90)
    print("GERADOR DE CONTEXTO DO PROJETO")
    print("=" * 90)
    print(f"Projeto analisado : {context.projeto}")
    print(f"Raiz             : {context.raiz}")
    print(f"Arquivos lidos   : {context.total_arquivos}")
    print(f"Pastas principais: {context.total_pastas}")
    print(f"Markdown gerado  : {md_path}")
    print(f"JSON gerado      : {json_path}")
    print("=" * 90)


if __name__ == "__main__":
    main()
