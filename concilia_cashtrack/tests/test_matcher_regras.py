# -*- coding: utf-8 -*-
"""Testes do motor de matching de regras YAML."""

import os
import tempfile
import unittest

from engine_regras.matcher_regras import (
    build_valores_por_regra,
    carregar_yaml_regras,
    match_regra,
)


YAML_TESTE = """
rules:
  - id: R1
    when_all: [JOAO, OFICINA]
    set:
      tipo_id: '1'
      categoria_id: '10'
      fornecedor_id: '20'
      centro_id: '30'
      forma_pagamento: '1'
    stats: {n: 5}
  - id: R2
    when_all: [PECAS]
    set: {categoria_id: '11'}
    stats: {n: 99}
  - id: R3
    when_all: [JOAO]
    set: {categoria_id: '12'}
  - id: R4
    when_all: [DUCHA]
    set: {categoria_id: '13'}
  - id: R5
    when_all: [SERV]
    set: {categoria_id: '14'}
  - id: R6
    when_all: [GT]
    set: {categoria_id: '15'}
  - id: R7
    when_all: []
    documentos: ['12.345.678/0001-90']
    set: {categoria_id: '16'}
"""


class MatcherRegrasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fd, cls.caminho = tempfile.mkstemp(suffix=".yaml", text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(YAML_TESTE)
        cls.regras = carregar_yaml_regras(cls.caminho)
        cls.por_id = {r["id"]: r for r in cls.regras}

    @classmethod
    def tearDownClass(cls):
        os.unlink(cls.caminho)

    def test_carrega_e_normaliza_set(self):
        self.assertEqual(len(self.regras), 7)
        self.assertEqual(self.por_id["R1"]["set"]["tipo_id"], "1")
        self.assertEqual(self.por_id["R1"]["when_all"], ["JOAO", "OFICINA"])

    def test_mais_tokens_vence(self):
        regra = match_regra("JOAO OFICINA", self.regras)
        self.assertIsNotNone(regra)
        self.assertEqual(regra["id"], "R1")

    def test_token_especifico_vence_generico(self):
        regra = match_regra("JOAO PECAS", self.regras)
        self.assertIsNotNone(regra)
        self.assertEqual(regra["id"], "R3")

    def test_regra_generica_sozinha_casa(self):
        regra = match_regra("PECAS LAVA JATO", self.regras)
        self.assertIsNotNone(regra)
        self.assertEqual(regra["id"], "R2")

    def test_plural(self):
        regra = match_regra("DUCHAS", self.regras)
        self.assertIsNotNone(regra)
        self.assertEqual(regra["id"], "R4")

    def test_prefixo_de_token_longo(self):
        regra = match_regra("SERVICO DE MANUTENCAO", self.regras)
        self.assertIsNotNone(regra)
        self.assertEqual(regra["id"], "R5")

    def test_token_curto_nao_casa_por_substring(self):
        self.assertIsNone(match_regra("STG ABASTECIMENTO", self.regras))

    def test_documento_vence(self):
        regra = match_regra("PAGAMENTO 12345678000190", self.regras)
        self.assertIsNotNone(regra)
        self.assertEqual(regra["id"], "R7")

    def test_sem_match(self):
        self.assertIsNone(match_regra("NADA A VER", self.regras))

    def test_build_valores_por_regra(self):
        valores = build_valores_por_regra("JOAO OFICINA", self.regras)
        self.assertEqual(valores["rule_id"], "R1")
        self.assertEqual(valores["categoria_id"], "10")
        self.assertEqual(valores["forma_pagamento"], "1")


if __name__ == "__main__":
    unittest.main()
