# -*- coding: utf-8 -*-
"""Testes da normalizacao de textos e tokens."""

import unittest

from engine_regras.normalizacao import (
    e_token_especifico,
    extrair_descricao_usuario,
    limpar_descricao_para_exibicao,
    normalizar_texto,
    remover_documentos,
    stem_token,
    tokens_para_regra,
    tokens_texto,
)


class NormalizacaoTests(unittest.TestCase):
    def test_normalizar_maiusculas_sem_acento_e_espacos(self):
        self.assertEqual(normalizar_texto("  Ação   São  Paulo "), "ACAO SAO PAULO")

    def test_remover_documento_cpf(self):
        saida = remover_documentos("CPF 123.456.789-00 TESTE")
        self.assertNotIn("123.456.789-00", saida)
        self.assertIn("CPF", saida)
        self.assertIn("TESTE", saida)

    def test_tokens_texto_preserva_tokens_curtos(self):
        self.assertEqual(tokens_texto("GT PEÇAS 123"), {"GT", "PECAS", "123"})

    def test_stem_remove_plural(self):
        self.assertEqual(stem_token("DUCHAS"), "DUCHA")
        self.assertEqual(stem_token("GT"), "GT")

    def test_token_especifico_x_generico(self):
        self.assertTrue(e_token_especifico("GT"))
        self.assertTrue(e_token_especifico("AILTON"))
        self.assertFalse(e_token_especifico("PECAS"))

    def test_tokens_para_regra_remove_stopwords_e_numeros(self):
        self.assertEqual(
            tokens_para_regra("PAGAMENTO PIX JOAO SILVA 123 - PIX"),
            ["JOAO", "SILVA"],
        )

    def test_extrair_descricao_usuario(self):
        self.assertEqual(
            extrair_descricao_usuario("PAGAMENTO PIX JOAO SILVA - PIX"),
            "JOAO SILVA",
        )
        self.assertEqual(
            limpar_descricao_para_exibicao("PAGAMENTO PIX JOAO SILVA - PIX"),
            "JOAO SILVA",
        )


if __name__ == "__main__":
    unittest.main()
