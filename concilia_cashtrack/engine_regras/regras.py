from dataclasses import dataclass
from pathlib import Path
import yaml
import re

@dataclass
class RegraMatch:
    fornecedor_id: str | None = None
    categoria_id: str | None = None
    centro_id: str | None = None
    forma_pagamento: str | None = None

class SimpleMatcher:
    def __init__(self, regras: list[dict]):
        self.regras = regras or []

    @classmethod
    def from_yaml(cls, path: str):
        path = Path(path)
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        # suporta seu formato: {version:1, rules:[{when_all:[], set:{...}}]}
        rules = data.get("rules", [])
        regras_convertidas = []
        for r in rules:
            when_all = r.get("when_all", []) or []
            regras_convertidas.append({
                "contains": when_all,
                "regex": r.get("regex"),
                "set": r.get("set", {}) or {},
            })

        # também suporta o formato antigo: {regras:[...]}
        if "regras" in data:
            regras_convertidas = data.get("regras", []) or []

        return cls(regras_convertidas)

    def match(self, texto: str) -> RegraMatch:
        t = (texto or "").upper()

        for r in self.regras:
            contains = [c.upper() for c in r.get("contains", [])]
            regex = r.get("regex")

            ok_contains = all(c in t for c in contains) if contains else True
            ok_regex = True
            if regex:
                ok_regex = re.search(regex, texto or "", flags=re.I) is not None

            if ok_contains and ok_regex:
                s = r.get("set", {}) or {}
                return RegraMatch(
                    fornecedor_id=str(s.get("fornecedor_id")) if s.get("fornecedor_id") is not None else None,
                    categoria_id=str(s.get("categoria_id")) if s.get("categoria_id") is not None else None,
                    centro_id=str(s.get("centro_id")) if s.get("centro_id") is not None else None,
                    forma_pagamento=str(s.get("forma_pagamento")) if s.get("forma_pagamento") is not None else None,
                )

        return RegraMatch()