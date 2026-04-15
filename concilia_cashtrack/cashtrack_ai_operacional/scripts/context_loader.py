from pathlib import Path
from typing import Iterable, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SPECS_DIR = BASE_DIR / "specs"
SKILLS_DIR = BASE_DIR / "skills"
PROMPTS_DIR = BASE_DIR / "prompts"


def _read_files(folder: Path, names: Iterable[str]) -> List[str]:
    textos = []
    for name in names:
        path = folder / name
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")
        textos.append(f"\n\n# ARQUIVO: {name}\n" + path.read_text(encoding="utf-8"))
    return textos


def montar_contexto(
    spec_names: Optional[Iterable[str]] = None,
    skill_names: Optional[Iterable[str]] = None,
    objetivo: str = "",
    instrucao_extra: str = ""
) -> str:
    partes = []

    if objetivo:
        partes.append(f"# OBJETIVO ATUAL\n{objetivo}")

    if spec_names:
        specs = _read_files(SPECS_DIR, spec_names)
        partes.append("# SPECS" + "".join(specs))

    if skill_names:
        skills = _read_files(SKILLS_DIR, skill_names)
        partes.append("# SKILLS" + "".join(skills))

    if instrucao_extra:
        partes.append(f"# INSTRUÇÕES EXTRAS\n{instrucao_extra}")

    partes.append(
        "# TAREFA PARA IA\n"
        "Use os documentos acima como fonte de verdade. "
        "Não assuma comportamento fora da SPEC. "
        "Sempre explique o que será alterado, por que será alterado e como validar."
    )

    return "\n\n".join(partes)


if __name__ == "__main__":
    texto = montar_contexto(
        spec_names=["SPEC_cashtrack_fluxo_ofx.md", "SPEC_cashtrack_dropdowns.md"],
        skill_names=[
            "SKILL_debug_dropdown_cashtrack.md",
            "SKILL_validacao_pre_salvar.md",
            "SKILL_logs_diagnosticos.md",
        ],
        objetivo="Corrigir seleção de centro de custo antes do salvar."
    )
    print(texto)
