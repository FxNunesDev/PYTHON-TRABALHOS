from context_loader import montar_contexto

contexto = montar_contexto(
    spec_names=["SPEC_cashtrack_fluxo_ofx.md", "SPEC_cashtrack_dropdowns.md"],
    skill_names=[
        "SKILL_debug_dropdown_cashtrack.md",
        "SKILL_validacao_pre_salvar.md",
        "SKILL_logs_diagnosticos.md"
    ],
    objetivo="Corrigir o fluxo do centro de custo e impedir salvar sem seleção confirmada.",
    instrucao_extra="Quero a função pronta para colar no selenium_cashtrack.py."
)

print(contexto)
