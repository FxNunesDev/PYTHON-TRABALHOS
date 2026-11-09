# -*- coding: utf-8 -*-
"""Testes da limpeza de descricoes OFX."""

import unittest

from engine_regras.tratador_ofx import (
    limpar_memo_pix_marker,
    padronizar_transferencia,
    substituir_tags_ofx,
    tratar_descricao_ofx,
)


class TratadorOfxTests(unittest.TestCase):
    def test_pagamento_pix_remove_documento(self):
        self.assertEqual(
            tratar_descricao_ofx("Pagamento Pix ***.326.561-** BREDE 1603 a 2003 CARTAO"),
            "BREDE 1603 a 2003 CARTAO",
        )

    def test_pix_emitido_simples(self):
        self.assertEqual(
            tratar_descricao_ofx("PIX EMITIDO OUTRA IF - JOAO SILVA"),
            "JOAO SILVA",
        )

    def test_deb_tit_compe(self):
        self.assertEqual(
            tratar_descricao_ofx("DEB. TIT.COMPE EFETIVADO CONTABILIDADE 1 PARC FEVEREIRO"),
            "CONTABILIDADE 1 PARC FEVEREIRO",
        )

    def test_transferencia_entre_contas(self):
        self.assertEqual(
            padronizar_transferencia(
                "DÉB.TRANSF.CONTAS MESMA TIT.INTERCREDIS - FAV.: X|@TRANSF UNIDAS PARA SICOOB"
            ),
            "TRANSF UNIDAS PARA SICOOB",
        )

    def test_recebimento_pix_preservado(self):
        entrada = "RECEBIMENTO PIX 10.861.044 0001-60 CASA DO PINTOR"
        self.assertEqual(tratar_descricao_ofx(entrada), entrada)

    def test_memo_mesma_tit_removido(self):
        self.assertEqual(limpar_memo_pix_marker("MESMA TIT."), "")
        self.assertEqual(limpar_memo_pix_marker("PIX EMITIDO OUTRA IF - MESMA TIT."), "")

    def test_memo_desconhecido_preservado(self):
        self.assertIsNone(limpar_memo_pix_marker("OUTRO MEMO QUALQUER"))

    def test_substituir_tags_preserva_estrutura(self):
        entrada = (
            "<NAME>Pagamento Pix ***.326.561-** JOAO</NAME>"
            "<MEMO>MESMA TIT.</MEMO>"
        )
        saida = substituir_tags_ofx(entrada)
        self.assertEqual(saida, "<NAME>JOAO</NAME><MEMO></MEMO>")


if __name__ == "__main__":
    unittest.main()
