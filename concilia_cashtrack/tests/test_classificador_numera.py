import unittest

from src.numera.classificador_numera import e_entrada_movidA, e_receita


class ClassificadorNumeraTests(unittest.TestCase):
    def test_entrada_movidA_e_bloqueada(self):
        row = {"desc": "RECEBIMENTO PIX MOVIDA", "v": 12500}
        self.assertTrue(e_receita(row))
        self.assertTrue(e_entrada_movidA(row))

    def test_despesa_movidA_nao_e_bloqueada(self):
        row = {"desc": "MULTA MOVIDA", "v": -12500}
        self.assertFalse(e_entrada_movidA(row))
