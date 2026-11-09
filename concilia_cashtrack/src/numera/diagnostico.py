# -*- coding: utf-8 -*-
"""Diagnostico simples do fluxo Numera.

Cada execucao cria uma pasta ``diagnostics/session_<data_hora>/`` com:
    timeline.jsonl  -> eventos tecnicos (uma linha JSON por evento)
    audit.jsonl     -> decisoes por linha e regras aplicadas/rejeitadas
    replay_cases.jsonl -> casos sem regra para reproduzir o matching
    execucao.txt    -> espelho legivel do terminal
    summary.json    -> resumo final do lote

O padrao segue o restante do projeto (ver AGENTS.md, secao 5).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIAGNOSTICS_DIR_PADRAO = PROJECT_ROOT / "diagnostics"


class Diagnostico:
    def __init__(self, nome: str = "numera", base_dir: Optional[Path] = None) -> None:
        self.nome = nome
        base = Path(base_dir) if base_dir else DIAGNOSTICS_DIR_PADRAO
        self.dir = base / f"session_{datetime.now():%Y%m%d_%H%M%S}_{nome}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.txt_path = self.dir / "execucao.txt"
        self.audit_path = self.dir / "audit.jsonl"
        self.replay_path = self.dir / "replay_cases.jsonl"

    def log(self, mensagem: str) -> None:
        """Escreve uma linha no arquivo textual da mesma forma que no terminal."""
        with open(self.txt_path, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {mensagem}\n")

    def auditoria(self, evento: str, **dados: Any) -> None:
        with open(self.audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.now().isoformat(timespec="seconds"),
                "evento": evento,
                "dados": dados,
            }, ensure_ascii=False, default=str) + "\n")

    def replay(self, dados: Dict[str, Any]) -> None:
        with open(self.replay_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(dados, ensure_ascii=False, default=str) + "\n")

    def evento(self, tipo: str, **dados: Any) -> None:
        linha = {
            "ts": datetime.now().isoformat(timespec="milliseconds"),
            "tipo": tipo,
            **dados,
        }
        try:
            with open(self.dir / "timeline.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(linha, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass

    def salvar_summary(self, dados: Dict[str, Any]) -> Path:
        caminho = self.dir / "summary.json"
        payload = {
            "nome": self.nome,
            "gerado_em": datetime.now().isoformat(timespec="seconds"),
            **dados,
        }
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
        return caminho

    def salvar_json(self, nome_arquivo: str, dados: Any) -> Path:
        caminho = self.dir / nome_arquivo
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2, default=str)
        return caminho
