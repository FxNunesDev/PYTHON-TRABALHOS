from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

from engine_regras.normalizacao import (
    extrair_descricao_usuario,
    extrair_nome_pix,
    limpar_descricao_para_exibicao,
    normalizar_texto,
    tokens_para_regra,
)


COLUNAS_PADRAO = [
    "data_processamento",
    "origem",
    "arquivo_ofx",
    "txid",
    "data_lancamento",
    "valor",
    "conta",
    "descricao_original",
    "descricao_limpa",
    "descricao_normalizada",
    "nome_pix_extraido",
    "tokens_sugeridos",
    "rule_id",
    "tipo_id",
    "categoria_id",
    "fornecedor_id",
    "centro_id",
    "forma_pagamento",
    "teve_match",
    "status",
    "acao_usuario",
    "observacao",
]


class ColetorAprendizado:
    """
    Responsável por registrar o histórico operacional da conciliação OFX.

    Saídas:
    - aprendizado_ofx.csv         -> histórico geral
    - fila_sem_regra.csv          -> itens sem regra
    - fila_manual_confirmado.csv  -> itens classificados manualmente e aprovados
    """

    def __init__(self, pasta_base: str | Path):
        self.pasta_base = Path(pasta_base)
        self.pasta_base.mkdir(parents=True, exist_ok=True)

        self.arquivo_historico = self.pasta_base / "aprendizado_ofx.csv"
        self.arquivo_sem_regra = self.pasta_base / "fila_sem_regra.csv"
        self.arquivo_manual = self.pasta_base / "fila_manual_confirmado.csv"

        self._garantir_csv(self.arquivo_historico)
        self._garantir_csv(self.arquivo_sem_regra)
        self._garantir_csv(self.arquivo_manual)

    def _garantir_csv(self, caminho: Path) -> None:
        if caminho.exists():
            return

        with caminho.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=COLUNAS_PADRAO, delimiter=";")
            writer.writeheader()

    def _agora(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _montar_linha(self, payload: Dict[str, Any]) -> Dict[str, str]:
        descricao_original = str(payload.get("descricao_original") or "").strip()
        descricao_limpa = str(payload.get("descricao_limpa") or "").strip()
        if not descricao_limpa:
            descricao_limpa = extrair_descricao_usuario(descricao_original) or limpar_descricao_para_exibicao(descricao_original)

        nome_pix = str(payload.get("nome_pix_extraido") or "").strip()
        if not nome_pix:
            nome_pix = extrair_nome_pix(descricao_original)

        tokens = payload.get("tokens_sugeridos")
        if isinstance(tokens, list):
            tokens_str = " | ".join(str(t).strip() for t in tokens if str(t).strip())
        else:
            tokens_auto = tokens_para_regra(descricao_limpa or descricao_original)
            tokens_str = " | ".join(tokens_auto)

        linha = {
            "data_processamento": str(payload.get("data_processamento") or self._agora()),
            "origem": str(payload.get("origem") or "cashtrack_ofx"),
            "arquivo_ofx": str(payload.get("arquivo_ofx") or "").strip(),
            "txid": str(payload.get("txid") or "").strip(),
            "data_lancamento": str(payload.get("data_lancamento") or "").strip(),
            "valor": str(payload.get("valor") or "").strip(),
            "conta": str(payload.get("conta") or "").strip(),
            "descricao_original": descricao_original,
            "descricao_limpa": descricao_limpa,
            "descricao_normalizada": normalizar_texto(descricao_limpa or descricao_original),
            "nome_pix_extraido": nome_pix,
            "tokens_sugeridos": tokens_str,
            "rule_id": str(payload.get("rule_id") or "").strip(),
            "tipo_id": str(payload.get("tipo_id") or "").strip(),
            "categoria_id": str(payload.get("categoria_id") or "").strip(),
            "fornecedor_id": str(payload.get("fornecedor_id") or "").strip(),
            "centro_id": str(payload.get("centro_id") or "").strip(),
            "forma_pagamento": str(payload.get("forma_pagamento") or "").strip(),
            "teve_match": str(payload.get("teve_match") or "").strip(),
            "status": str(payload.get("status") or "").strip(),
            "acao_usuario": str(payload.get("acao_usuario") or "").strip(),
            "observacao": str(payload.get("observacao") or "").strip(),
        }

        return linha

    def _append_csv(self, caminho: Path, linha: Dict[str, str]) -> None:
        with caminho.open("a", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=COLUNAS_PADRAO, delimiter=";")
            writer.writerow(linha)

    def registrar(self, payload: Dict[str, Any]) -> Dict[str, str]:
        """
        Registra no histórico geral e, conforme o status, também nas filas auxiliares.
        """
        linha = self._montar_linha(payload)

        self._append_csv(self.arquivo_historico, linha)

        status = (linha.get("status") or "").strip().lower()

        if status == "sem_regra":
            self._append_csv(self.arquivo_sem_regra, linha)

        if status == "manual_confirmado":
            self._append_csv(self.arquivo_manual, linha)

        return linha

    def registrar_match_ok(
        self,
        *,
        arquivo_ofx: str,
        txid: str | int,
        descricao_original: str,
        valor: str = "",
        data_lancamento: str = "",
        conta: str = "",
        rule_id: str = "",
        tipo_id: str = "",
        categoria_id: str = "",
        fornecedor_id: str = "",
        centro_id: str = "",
        forma_pagamento: str = "",
        observacao: str = "",
    ) -> Dict[str, str]:
        return self.registrar(
            {
                "arquivo_ofx": arquivo_ofx,
                "txid": txid,
                "descricao_original": descricao_original,
                "valor": valor,
                "data_lancamento": data_lancamento,
                "conta": conta,
                "rule_id": rule_id,
                "tipo_id": tipo_id,
                "categoria_id": categoria_id,
                "fornecedor_id": fornecedor_id,
                "centro_id": centro_id,
                "forma_pagamento": forma_pagamento,
                "teve_match": "sim",
                "status": "match_ok",
                "observacao": observacao,
            }
        )

    def registrar_sem_regra(
        self,
        *,
        arquivo_ofx: str,
        txid: str | int,
        descricao_original: str,
        valor: str = "",
        data_lancamento: str = "",
        conta: str = "",
        observacao: str = "",
    ) -> Dict[str, str]:
        return self.registrar(
            {
                "arquivo_ofx": arquivo_ofx,
                "txid": txid,
                "descricao_original": descricao_original,
                "valor": valor,
                "data_lancamento": data_lancamento,
                "conta": conta,
                "teve_match": "nao",
                "status": "sem_regra",
                "observacao": observacao,
            }
        )

    def registrar_manual_confirmado(
        self,
        *,
        arquivo_ofx: str,
        txid: str | int,
        descricao_original: str,
        valor: str = "",
        data_lancamento: str = "",
        conta: str = "",
        tipo_id: str = "",
        categoria_id: str = "",
        fornecedor_id: str = "",
        centro_id: str = "",
        forma_pagamento: str = "",
        acao_usuario: str = "classificado_manual",
        observacao: str = "",
    ) -> Dict[str, str]:
        return self.registrar(
            {
                "arquivo_ofx": arquivo_ofx,
                "txid": txid,
                "descricao_original": descricao_original,
                "valor": valor,
                "data_lancamento": data_lancamento,
                "conta": conta,
                "tipo_id": tipo_id,
                "categoria_id": categoria_id,
                "fornecedor_id": fornecedor_id,
                "centro_id": centro_id,
                "forma_pagamento": forma_pagamento,
                "teve_match": "nao",
                "status": "manual_confirmado",
                "acao_usuario": acao_usuario,
                "observacao": observacao,
            }
        )

    def registrar_receita_pulada(
        self,
        *,
        arquivo_ofx: str,
        txid: str | int,
        descricao_original: str,
        valor: str = "",
        data_lancamento: str = "",
        conta: str = "",
        observacao: str = "",
    ) -> Dict[str, str]:
        return self.registrar(
            {
                "arquivo_ofx": arquivo_ofx,
                "txid": txid,
                "descricao_original": descricao_original,
                "valor": valor,
                "data_lancamento": data_lancamento,
                "conta": conta,
                "teve_match": "",
                "status": "receita_pulada",
                "observacao": observacao,
            }
        )

    def registrar_erro(
        self,
        *,
        arquivo_ofx: str,
        txid: str | int,
        descricao_original: str,
        valor: str = "",
        data_lancamento: str = "",
        conta: str = "",
        observacao: str = "",
    ) -> Dict[str, str]:
        return self.registrar(
            {
                "arquivo_ofx": arquivo_ofx,
                "txid": txid,
                "descricao_original": descricao_original,
                "valor": valor,
                "data_lancamento": data_lancamento,
                "conta": conta,
                "teve_match": "",
                "status": "erro",
                "observacao": observacao,
            }
        )


def montar_payload_coleta(
    *,
    arquivo_ofx: str,
    txid: str | int,
    row_data: Dict[str, Any] | None,
    resultado_regra: Dict[str, Any] | None,
    status: str,
    observacao: str = "",
    acao_usuario: str = "",
) -> Dict[str, Any]:
    """
    Helper para facilitar integração com o Selenium.
    """
    row_data = row_data or {}
    resultado_regra = resultado_regra or {}

    return {
        "arquivo_ofx": arquivo_ofx,
        "txid": txid,
        "data_lancamento": row_data.get("data", ""),
        "valor": row_data.get("valor", ""),
        "conta": row_data.get("conta", ""),
        "descricao_original": row_data.get("descricao_raw", "") or row_data.get("descricao", ""),
        "descricao_limpa": row_data.get("descricao", ""),
        "rule_id": resultado_regra.get("rule_id", ""),
        "tipo_id": resultado_regra.get("tipo_id", ""),
        "categoria_id": resultado_regra.get("categoria_id", ""),
        "fornecedor_id": resultado_regra.get("fornecedor_id", ""),
        "centro_id": resultado_regra.get("centro_id", ""),
        "forma_pagamento": resultado_regra.get("forma_pagamento", ""),
        "teve_match": "sim" if resultado_regra.get("rule_id") else "nao",
        "status": status,
        "acao_usuario": acao_usuario,
        "observacao": observacao,
    }